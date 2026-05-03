#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo, PointCloud2
from sensor_msgs_py import point_cloud2
from std_msgs.msg import Header
from cv_bridge import CvBridge
import cv2
import numpy as np
from ultralytics import YOLO
from tf2_ros import Buffer, TransformListener
import os

class YoloDetector(Node):
    def __init__(self):
        super().__init__('yolo_detector')

        # ================= 配置区域 =================
        self.rgb_topic = '/camera/image_raw'
        self.depth_topic = '/camera/depth/image_raw'
        self.camera_info_topic = '/camera/camera_info'
        self.obstacle_topic = '/camera/detected_obstacles' # 发布给 Nav2 的话题

        self.camera_frame = 'camera_link' # 相机坐标系
        # ===========================================

        # 加载模型
        model_path = '/home/nuc10/milk_dragon_ws/src/camera_detect/camera_detect/weights/best.pt'
        self.get_logger().info(f'正在加载模型: {model_path}')
        try:
            self.model = YOLO(model_path)
        except Exception as e:
            self.get_logger().error(f'模型加载失败: {e}')
            return

        self.bridge = CvBridge()
        self.create_subscription(CameraInfo, self.camera_info_topic, self.info_cb, 1)
        self.create_subscription(Image, self.rgb_topic, self.rgb_cb, 10)
        self.create_subscription(Image, self.depth_topic, self.depth_cb, 10)
        self.pub_obstacles = self.create_publisher(PointCloud2, self.obstacle_topic, 10)
        self.cam_k = None
        self.latest_depth = None

    def info_cb(self, msg):
        if self.cam_k is None:
            self.cam_k = np.array(msg.k).reshape(3, 3)
            self.fx = self.cam_k[0, 0]
            self.fy = self.cam_k[1, 1]
            self.cx = self.cam_k[0, 2]
            self.cy = self.cam_k[1, 2]
            self.get_logger().info('相机内参已获取')

    def depth_cb(self, msg):
        try:
            self.latest_depth = self.bridge.imgmsg_to_cv2(msg, desired_encoding='passthrough')
        except Exception:
            pass

    def rgb_cb(self, msg):
        if self.cam_k is None or self.latest_depth is None:
            return

        cv_img = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        results = self.model(cv_img, verbose=False)

        obstacle_points = []
        
        # 定义采样步长 (像素)
        # 步长越小，点越密，但计算量越大。20像素通常足够阻挡 Nav2
        step_u = 20 
        step_v = 20

        for r in results:
            for box in r.boxes:
                if float(box.conf) < 0.5: continue

                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                
                # --- 核心优化：网格采样逻辑 ---
                
                # 1. 计算宽和高
                w = x2 - x1
                h = y2 - y1
                
                # 2. 向内收缩 10% (Padding)
                # 这一步非常重要！物体边缘的深度通常很不准（会采到背景），导致“拖尾”效应
                start_x = int(x1 + w * 0.1)
                end_x = int(x2 - w * 0.1)
                start_y = int(y1 + h * 0.1)
                end_y = int(y2 - h * 0.1)

                # 3. 在框内进行循环采样
                # 确保范围有效
                if end_x <= start_x or end_y <= start_y:
                    continue

                for u in range(start_x, end_x, step_u):
                    for v in range(start_y, end_y, step_v):
                        
                        # 获取深度
                        try:
                            d_val = self.latest_depth[v, u]
                            # 处理单位 (mm -> m)
                            z_c = d_val / 1000.0 if self.latest_depth.dtype == np.uint16 else d_val
                        except IndexError:
                            continue

                        # 过滤无效深度 (0 或者 太远/太近)
                        if z_c <= 0.1 or np.isnan(z_c) or z_c > 10.0: 
                            continue

                        # 计算 3D 坐标
                        x_c = (u - self.cx) * z_c / self.fx
                        y_c = (v - self.cy) * z_c / self.fy

                        obstacle_points.append([x_c, y_c, z_c])

                # 画框 (可视化用)
                cv2.rectangle(cv_img, (int(x1), int(y1)), (int(x2), int(y2)), (0, 0, 255), 2)

        # 发布点云
        if len(obstacle_points) > 0:
            header = Header()
            header.stamp = msg.header.stamp
            header.frame_id = self.camera_frame
            
            # 使用 sensor_msgs_py 快速打包
            pc2_msg = point_cloud2.create_cloud_xyz32(header, obstacle_points)
            self.pub_obstacles.publish(pc2_msg)

        cv2.imshow("YOLO Obstacles (Dense)", cv_img)
        cv2.waitKey(1)

def main(args=None):
    rclpy.init(args=args)
    node = YoloDetector()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()
        cv2.destroyAllWindows()

if __name__ == '__main__':
    main()


