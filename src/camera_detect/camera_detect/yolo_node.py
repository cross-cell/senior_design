#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo
from geometry_msgs.msg import PointStamped
from cv_bridge import CvBridge
import cv2
import numpy as np
from ultralytics import YOLO
import tf2_ros
import tf2_geometry_msgs
from tf2_ros import Buffer, TransformListener
import os

class YoloDetector(Node):
    def __init__(self):
        super().__init__('yolo_detector')


        self.rgb_topic = '/kinect/image_raw_fixed'
        self.depth_topic = '/kinect/depth/image_raw'
        self.camera_info_topic = '/kinect/depth/camera_info'

        # 坐标系名称
        self.camera_frame = 'kinect_depth'   
        self.robot_frame = 'base_link'      
        self.world_frame = 'odom'            
    
        model_path = '/home/nuc10/milk_dragon_ws/src/camera_detect/camera_detect/weights/best.pt'
        
        self.get_logger().info(f'正在加载模型: {model_path}')
        try:
            self.model = YOLO(model_path)
        except Exception as e:
            self.get_logger().error(f'模型加载失败! 请检查路径。错误: {e}')
            return

        # 初始化工具
        self.bridge = CvBridge()
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        # 订阅话题
        self.create_subscription(CameraInfo, self.camera_info_topic, self.info_cb, 1)
        self.create_subscription(Image, self.rgb_topic, self.rgb_cb, 10)
        self.create_subscription(Image, self.depth_topic, self.depth_cb, 10)

        # 变量缓存
        self.cam_k = None  # 相机内参
        self.latest_depth = None

    def info_cb(self, msg):
        # 获取相机内参 (只需一次)
        if self.cam_k is None:
            self.cam_k = np.array(msg.k).reshape(3, 3)
            self.fx = self.cam_k[0, 0]
            self.fy = self.cam_k[1, 1]
            self.cx = self.cam_k[0, 2]
            self.cy = self.cam_k[1, 2]
            self.get_logger().info(f'相机内参已加载: fx={self.fx}')

    def depth_cb(self, msg):
        try:
            # 深度图转为 OpenCV 格式 (注意: 可能是 16UC1 毫米单位)
            self.latest_depth = self.bridge.imgmsg_to_cv2(msg, desired_encoding='passthrough')
        except Exception as e:
            pass

    def rgb_cb(self, msg):
        if self.cam_k is None or self.latest_depth is None:
            return

        # RGB 转 OpenCV
        cv_img = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        
        # YOLO 推理
        results = self.model(cv_img, verbose=False)

        for r in results:
            for box in r.boxes:
                # 1. 获取像素坐标 (u, v)
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                u = int((x1 + x2) / 2)
                v = int((y1 + y2) / 2)
                conf = float(box.conf)
                cls_name = r.names[int(box.cls)]

                if conf < 0.5: continue

                # 2) 获取深度 Z：bbox 下半部 ROI + 更稳健统计（避免单像素噪声）
                H, W = self.latest_depth.shape[:2]
                x1i = max(0, min(W - 1, int(x1)))
                x2i = max(0, min(W - 1, int(x2)))
                y1i = max(0, min(H - 1, int(y1)))
                y2i = max(0, min(H - 1, int(y2)))
                if x2i <= x1i or y2i <= y1i:
                    continue

                # bbox 下半部分更接近物体接地处，背景占比更少
                y_mid = (y1i + y2i) // 2
                roi = self.latest_depth[y_mid:y2i + 1, x1i:x2i + 1].astype(np.float32)

                # uint16(mm) -> meters
                if self.latest_depth.dtype == np.uint16:
                    roi = roi / 1000.0

                # 过滤无效值和离谱近距离（Kinect 常见假近点）
                roi = roi[np.isfinite(roi)]
                roi = roi[(roi > 0.2) & (roi < 10.0)]
                if roi.size < 50:
                    continue

                # 用 20% 分位数或中位数更稳（不要用最小值/5%）
                z_c = float(np.percentile(roi, 20))

                # 3. 计算 [A] 相机坐标系 (Camera Frame)
                x_c = (u - self.cx) * z_c / self.fx
                y_c = (v - self.cy) * z_c / self.fy

                # 构造 PointStamped 用于 TF 变换
                pt_cam = PointStamped()
                pt_cam.header.stamp = msg.header.stamp
                pt_cam.header.frame_id = self.camera_frame
                # 把相机光学坐标(x右,y下,z前)转换成 base_link 语义(x前,y左,z上)
                pt_cam.point.x = float(z_c)     # forward
                pt_cam.point.y = float(-x_c)    # left
                pt_cam.point.z = float(-y_c)    # up

                # 4. 计算 [B] 机器人坐标系 (Robot/Base Frame)
                pt_robot = self.transform_point(pt_cam, self.robot_frame)

                # 5. 计算 [C] 世界坐标系 (Map/World Frame)
                pt_world = self.transform_point(pt_cam, self.world_frame)

                # --- 打印结果 ---
                print(f"检测: {cls_name} ({conf:.2f})")
                print(f"  [相机坐标] X: {x_c:.2f}, Y: {y_c:.2f}, Z: {z_c:.2f}")
                
                if pt_robot:
                    print(f"  [机器人坐标] X: {pt_robot.point.x:.2f}, Y: {pt_robot.point.y:.2f}, Z: {pt_robot.point.z:.2f}")
                    dx = pt_robot.point.x
                    dy = pt_robot.point.y
                    d_xy = (dx*dx + dy*dy) ** 0.5
                    print(f"  [地面距离] d_xy: {d_xy:.2f} m ({d_xy/0.0254:.1f} in)")
                else:
                    print(f"  [机器人坐标] 变换失败 (缺少 camera->base_link)")

                if pt_world:
                    print(f"  [世界坐标] X: {pt_world.point.x:.2f}, Y: {pt_world.point.y:.2f}, Z: {pt_world.point.z:.2f}")
                else:
                    print(f"  [世界坐标] 变换失败 (缺少 map->base_link)")
                print("-" * 30)
                

                # 画框
                cv2.rectangle(cv_img, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)

        cv2.imshow("YOLO View", cv_img)
        cv2.waitKey(1)

    def transform_point(self, point_stamped, target_frame):
        try:
            transform = self.tf_buffer.lookup_transform(
                target_frame,
                point_stamped.header.frame_id,
                point_stamped.header.stamp,
                rclpy.duration.Duration(seconds=0.2)
            )
            return tf2_geometry_msgs.do_transform_point(point_stamped, transform)
        except Exception:
            return None

def main(args=None):
    rclpy.init(args=args)
    node = YoloDetector()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()

if __name__ == '__main__':
    main()