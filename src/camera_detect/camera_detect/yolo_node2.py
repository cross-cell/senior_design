# #!/usr/bin/env python3
# import rclpy
# from rclpy.node import Node
# from sensor_msgs.msg import Image, CameraInfo
# from geometry_msgs.msg import PointStamped
# from cv_bridge import CvBridge
# import cv2
# import numpy as np
# from ultralytics import YOLO
# import tf2_geometry_msgs
# from tf2_ros import Buffer, TransformListener
# import os


# class YoloDetector(Node):
#     def __init__(self):
#         super().__init__('yolo_detector')

#         # ===== Topics (match your current bringup) =====
#         self.rgb_topic = '/kinect/image_raw_fixed'
#         self.depth_topic = '/kinect/depth/image_raw'
#         self.camera_info_topic = '/kinect/camera_info'

#         # ===== Frames =====
#         # RGB is re-published with frame_id=kinect_depth; depth/points are also kinect_depth
#         self.camera_frame = 'kinect_depth'
#         self.robot_frame = 'base_link'
#         self.world_frame = 'odom'  # map may not exist yet

#         # ===== Load YOLO model =====
#         current_dir = os.path.dirname(os.path.realpath(__file__))
#         model_path = os.path.join(current_dir, 'weights', 'best.pt')

#         self.get_logger().info(f'Loading model: {model_path}')
#         self.model = YOLO(model_path)

#         # Optional: show class names once (helpful to verify your custom training)
#         self.get_logger().info(f"Model classes: {self.model.names}")

#         # ===== Utilities =====
#         self.bridge = CvBridge()
#         self.tf_buffer = Buffer()
#         self.tf_listener = TransformListener(self.tf_buffer, self)

#         # ===== Subscriptions =====
#         self.create_subscription(CameraInfo, self.camera_info_topic, self.info_cb, 10)
#         self.create_subscription(Image, self.rgb_topic, self.rgb_cb, 10)
#         self.create_subscription(Image, self.depth_topic, self.depth_cb, 10)

#         # ===== Cache =====
#         self.cam_k = None
#         self.fx = self.fy = self.cx = self.cy = None
#         self.latest_depth = None

#         self.get_logger().info("YoloDetector started. Waiting for camera_info and depth...")

#     def info_cb(self, msg: CameraInfo):
#         if self.cam_k is not None:
#             return
#         self.cam_k = np.array(msg.k).reshape(3, 3)
#         self.fx = float(self.cam_k[0, 0])
#         self.fy = float(self.cam_k[0, 0]) if msg.k[4] == 0 else float(self.cam_k[1, 1])
#         self.cx = float(self.cam_k[0, 2])
#         self.cy = float(self.cam_k[1, 2])
#         self.get_logger().info(
#             f'Camera intrinsics loaded: fx={self.fx:.2f}, fy={self.fy:.2f}, cx={self.cx:.2f}, cy={self.cy:.2f}'
#         )

#     def depth_cb(self, msg: Image):
#         try:
#             self.latest_depth = self.bridge.imgmsg_to_cv2(msg, desired_encoding='passthrough')
#         except Exception:
#             self.latest_depth = None

#     def rgb_cb(self, msg: Image):
#         if self.cam_k is None or self.latest_depth is None:
#             return

#         try:
#             cv_img = self.bridge.imgmsg_to_cv2(msg, "bgr8")
#         except Exception:
#             return

#         results = self.model(cv_img, verbose=False)

#         for r in results:
#             for box in r.boxes:
#                 conf = float(box.conf)
#                 if conf < 0.5:
#                     continue

#                 cls_id = int(box.cls)
#                 cls_name = r.names.get(cls_id, str(cls_id)) if isinstance(r.names, dict) else r.names[cls_id]

#                 x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
#                 u = int((x1 + x2) / 2)
#                 v = int((y1 + y2) / 2)

#                 # Depth at (u, v)
#                 try:
#                     d_val = self.latest_depth[v, u]
#                 except Exception:
#                     continue

#                 # Convert depth to meters
#                 if self.latest_depth.dtype == np.uint16:
#                     z_c = float(d_val) / 1000.0
#                 else:
#                     z_c = float(d_val)

#                 if not np.isfinite(z_c) or z_c <= 0.1:
#                     continue

#                 # Camera coordinates in camera_frame (kinect_depth)
#                 x_c = (u - self.cx) * z_c / self.fx
#                 y_c = (v - self.cy) * z_c / self.fy

#                 pt_cam = PointStamped()
#                 pt_cam.header.stamp = msg.header.stamp
#                 pt_cam.header.frame_id = self.camera_frame
#                 pt_cam.point.x = float(x_c)
#                 pt_cam.point.y = float(y_c)
#                 pt_cam.point.z = float(z_c)

#                 pt_robot = self.transform_point(pt_cam, self.robot_frame)
#                 pt_world = self.transform_point(pt_cam, self.world_frame)

#                 print(f"Detect: {cls_name} ({conf:.2f})")
#                 print(f"  [camera:{self.camera_frame}] X: {x_c:.2f}, Y: {y_c:.2f}, Z: {z_c:.2f}")

#                 if pt_robot is not None:
#                     print(
#                         f"  [robot:{self.robot_frame}] X: {pt_robot.point.x:.2f}, "
#                         f"Y: {pt_robot.point.y:.2f}, Z: {pt_robot.point.z:.2f}"
#                     )
#                 else:
#                     print(f"  [robot:{self.robot_frame}] TF failed")

#                 if pt_world is not None:
#                     print(
#                         f"  [world:{self.world_frame}] X: {pt_world.point.x:.2f}, "
#                         f"Y: {pt_world.point.y:.2f}, Z: {pt_world.point.z:.2f}"
#                     )
#                 else:
#                     print(f"  [world:{self.world_frame}] TF failed")

#                 print("-" * 30)

#                 # Draw box & label
#                 cv2.rectangle(cv_img, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
#                 cv2.circle(cv_img, (u, v), 3, (0, 0, 255), -1)
#                 cv2.putText(
#                     cv_img, f"{cls_name} {conf:.2f}", (int(x1), int(y1) - 6),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1
#                 )

#         cv2.imshow("YOLO View", cv_img)
#         cv2.waitKey(1)

#     def transform_point(self, point_stamped: PointStamped, target_frame: str):
#         try:
#             transform = self.tf_buffer.lookup_transform(
#                 target_frame,
#                 point_stamped.header.frame_id,
#                 point_stamped.header.stamp,
#                 rclpy.duration.Duration(seconds=0.2)
#             )
#             return tf2_geometry_msgs.do_transform_point(point_stamped, transform)
#         except Exception:
#             return None


# def main(args=None):
#     rclpy.init(args=args)
#     node = YoloDetector()
#     try:
#         rclpy.spin(node)
#     finally:
#         node.destroy_node()
#         rclpy.shutdown()


# if __name__ == '__main__':
#     main()

#!/usr/bin/env python3

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image, CameraInfo
from geometry_msgs.msg import PointStamped
from cv_bridge import CvBridge
import cv2
import numpy as np
from ultralytics import YOLO
import tf2_geometry_msgs
from tf2_ros import Buffer, TransformListener
import os


class YoloDetector(Node):
    def __init__(self):
        super().__init__('yolo_detector')

        # ===== Topics =====
        self.rgb_topic = '/camera/image_raw'
        self.depth_topic = '/camera/depth/image_raw'
        self.camera_info_topic = '/camera/camera_info'
        self.obstacle_topic = '/camera/detected_obstacles'

        # ===== Frames =====
        self.camera_frame = 'kinect_depth'
        self.robot_frame = 'base_link'
        self.world_frame = 'odom'  # map may not exist yet

        # ===== YOLO settings =====
        self.conf_thres = 0.5

        # ===== Depth-from-ROI settings =====
        # 在 bbox ROI 里取“更近”的深度分位数（背景更远，障碍物更近）
        self.roi_percentile = 10  # 取10%分位数，越小越偏向“更近”
        self.roi_min_valid = 200  # ROI里至少需要多少个有效深度点，否则跳过

        # 可选：RGB->Depth 像素固定偏移（无标定救命稻草），先都设 0
        self.depth_uv_dx = 0
        self.depth_uv_dy = 0

        # 可选：如果你尺子量的是“车头到锥桶”的距离，
        # base_link 通常在底盘中心，需要减掉 base_link 到车头的固定距离（英寸）
        self.base_to_front_in = 0 # 例如你估计是 9 in,

        # ===== Load YOLO model =====
        model_path = '/home/nuc10/milk_dragon_ws/src/camera_detect/camera_detect/weights/best.pt'
        self.get_logger().info(f'Loading model: {model_path}')
        self.model = YOLO(model_path)

        try:
            self.get_logger().info(f"Model classes: {self.model.names}")
        except Exception:
            pass

        # ===== Utilities =====
        self.bridge = CvBridge()
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        # ===== Subscriptions =====
        self.create_subscription(CameraInfo, self.camera_info_topic, self.info_cb, 10)
        self.create_subscription(Image, self.rgb_topic, self.rgb_cb, 10)
        self.create_subscription(Image, self.depth_topic, self.depth_cb, 10)

        # ===== Cache =====
        self.cam_k = None
        self.fx = self.fy = self.cx = self.cy = None
        self.latest_depth = None

        self.get_logger().info("YoloDetector started. Waiting for camera_info and depth...")

    def info_cb(self, msg: CameraInfo):
        if self.cam_k is not None:
            return
        self.cam_k = np.array(msg.k, dtype=np.float32).reshape(3, 3)
        self.fx = float(self.cam_k[0, 0])
        self.fy = float(self.cam_k[1, 1])
        self.cx = float(self.cam_k[0, 2])
        self.cy = float(self.cam_k[1, 2])
        self.get_logger().info(
            f'Camera intrinsics loaded: fx={self.fx:.2f}, fy={self.fy:.2f}, cx={self.cx:.2f}, cy={self.cy:.2f}'
        )

    def depth_cb(self, msg: Image):
        try:
            self.latest_depth = self.bridge.imgmsg_to_cv2(msg, desired_encoding='passthrough')
        except Exception:
            self.latest_depth = None

    def _depth_to_meters(self, arr: np.ndarray) -> np.ndarray:
        arr_f = arr.astype(np.float32, copy=False)
        if arr.dtype == np.uint16:
            arr_f = arr_f / 1000.0  # mm -> m
        return arr_f

    def _get_depth_from_bbox_roi(self, x1, y1, x2, y2) -> float | None:
        """
        在 bbox ROI 内取深度的更近分位数(roi_percentile)，返回米。
        这比“中心一个像素/小patch中位数”更能抓到障碍物本体深度。
        """
        if self.latest_depth is None:
            return None

        H, W = self.latest_depth.shape[:2]

        # clamp bbox 到图像内
        x1i = max(0, min(W - 1, int(x1)))
        x2i = max(0, min(W - 1, int(x2)))
        y1i = max(0, min(H - 1, int(y1)))
        y2i = max(0, min(H - 1, int(y2)))
        if x2i <= x1i or y2i <= y1i:
            return None

        # 可选：缩小 ROI，减少背景占比（建议保留）
        # 取 bbox 中心 60% 的区域
        shrink = 0.6
        cx = (x1i + x2i) * 0.5
        cy = (y1i + y2i) * 0.5
        hw = (x2i - x1i) * 0.5 * shrink
        hh = (y2i - y1i) * 0.5 * shrink
        sx1 = int(max(0, cx - hw))
        sx2 = int(min(W - 1, cx + hw))
        sy1 = int(max(0, cy - hh))
        sy2 = int(min(H - 1, cy + hh))
        if sx2 <= sx1 or sy2 <= sy1:
            sx1, sx2, sy1, sy2 = x1i, x2i, y1i, y2i

        roi = self.latest_depth[sy1:sy2 + 1, sx1:sx2 + 1]
        roi = self._depth_to_meters(roi)

        roi = roi[np.isfinite(roi)]
        roi = roi[(roi > 0.1) & (roi < 10.0)]
        if roi.size < self.roi_min_valid:
            return None

        return float(np.percentile(roi, self.roi_percentile))

    def rgb_cb(self, msg: Image):
        if self.cam_k is None or self.latest_depth is None:
            return

        try:
            cv_img = self.bridge.imgmsg_to_cv2(msg, "bgr8")
        except Exception:
            return

        results = self.model(cv_img, verbose=False)

        for r in results:
            names = r.names
            for box in r.boxes:
                conf = float(box.conf)
                if conf < self.conf_thres:
                    continue

                cls_id = int(box.cls)
                cls_name = names.get(cls_id, str(cls_id)) if isinstance(names, dict) else names[cls_id]

                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()

                # bbox中心像素（用于反投影的 u,v）
                u = int((x1 + x2) / 2) + self.depth_uv_dx
                v = int((y1 + y2) / 2) + self.depth_uv_dy

                # 关键：用 bbox ROI 获取更接近障碍物的深度
                z_c = self._get_depth_from_bbox_roi(x1 + self.depth_uv_dx, y1 + self.depth_uv_dy,
                                                    x2 + self.depth_uv_dx, y2 + self.depth_uv_dy)
                if z_c is None:
                    continue

                # 反投影到相机坐标 (camera_frame=kinect_depth)
                x_c = (u - self.cx) * z_c / self.fx
                y_c = (v - self.cy) * z_c / self.fy

                pt_cam = PointStamped()
                pt_cam.header.stamp = msg.header.stamp
                pt_cam.header.frame_id = self.camera_frame
                pt_cam.point.x = float(x_c)
                pt_cam.point.y = float(y_c)
                pt_cam.point.z = float(z_c)

                pt_robot = self.transform_point(pt_cam, self.robot_frame)
                pt_world = self.transform_point(pt_cam, self.world_frame)

                print(f"Detect: {cls_name} ({conf:.2f})")
                print(f"  [camera:{self.camera_frame}] X: {x_c:.2f}, Y: {y_c:.2f}, Z: {z_c:.2f}")

                if pt_robot is not None:
                    dx = float(pt_robot.point.x)
                    dy = float(pt_robot.point.y)
                    dz = float(pt_robot.point.z)

                    d_xy = (dx * dx + dy * dy) ** 0.5
                    d_xy_in = d_xy / 0.0254

                    # 如果你尺子量的是“车头到障碍物”，用这个修正
                    d_front_in = d_xy_in - float(self.base_to_front_in)

                    print(f"  [robot:{self.robot_frame}] X: {dx:.2f}, Y: {dy:.2f}, Z: {dz:.2f}")
                    print(f"  [robot] d_xy: {d_xy:.2f} m ({d_xy_in:.1f} in) | d_front≈ {d_front_in:.1f} in (base_to_front={self.base_to_front_in:.1f} in)")
                else:
                    print(f"  [robot:{self.robot_frame}] TF failed (need {self.camera_frame}->{self.robot_frame})")

                if pt_world is not None:
                    print(f"  [world:{self.world_frame}] X: {pt_world.point.x:.2f}, Y: {pt_world.point.y:.2f}, Z: {pt_world.point.z:.2f}")
                else:
                    print(f"  [world:{self.world_frame}] TF failed (need {self.camera_frame}->{self.world_frame})")

                print("-" * 30)

                # 画框
                cv2.rectangle(cv_img, (int(x1), int(y1)), (int(x2), int(y2)), (0, 255, 0), 2)
                cv2.circle(cv_img, (u - self.depth_uv_dx, v - self.depth_uv_dy), 3, (0, 0, 255), -1)
                cv2.putText(
                    cv_img, f"{cls_name} {conf:.2f}", (int(x1), int(y1) - 6),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 1
                )

        cv2.imshow("YOLO View", cv_img)
        cv2.waitKey(1)

    def transform_point(self, point_stamped: PointStamped, target_frame: str):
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
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()

