#!/usr/bin/env python3
"""
IGVC 2026 — Nav2 + 车道线虚拟墙 + YOLO 障碍物
  Terminal 1: ros2 launch milk_bringup sensor_all.launch.py
  Terminal 2: ros2 launch milk_bringup igvc_nav2_lane.launch.py
  Terminal 3: rviz2
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, LogInfo
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    pkg_milk = FindPackageShare('milk_bringup')
    pkg_nav2 = FindPackageShare('nav2_bringup')
    use_sim_time = LaunchConfiguration('use_sim_time')

    lane_onnx_share = get_package_share_directory('lane_onnx')
    default_model = os.path.join(lane_onnx_share, 'models', 'lane.onnx')

    # ==================== 参数声明 ====================
    declare_sim = DeclareLaunchArgument('use_sim_time', default_value='false')

    # ==================== 1. EKF 局部状态估计 ====================
    ekf_local = Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_local',
        output='screen',
        parameters=[
            PathJoinSubstitution([pkg_milk, 'config', 'robot_localization', 'ekf_local.yaml']),
            {'use_sim_time': use_sim_time}
        ],
        remappings=[('/odometry/filtered', '/odometry/local')]
    )

    # ==================== 2. SLAM 建图 ====================
    slam_node = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[
            PathJoinSubstitution([pkg_milk, 'config', 'slam', 'slam_toolbox_igvc.yaml']),
            {'use_sim_time': use_sim_time}
        ],
    )

    # ==================== 3. 车道线 ONNX → 3D 点云 ====================
    lane_onnx_node = Node(
        package='lane_onnx',
        executable='lane_onnx_node',
        name='lane_onnx',
        output='screen',
        parameters=[{
            'model_path': default_model,
            'model_type': 'tusimple',
            'publish_hz': 10.0,
            'max_points_per_lane': 30,
        }],
        remappings=[('/image_raw', '/kinect/image_raw')]
    )

    pixel_to_xyz_node = Node(
        package='lane_pixel_to_xyz',
        executable='pixel_to_xyz',
        name='pixel_to_xyz',
        output='screen',
        remappings=[
            ('/depth/image_raw', '/kinect/depth/image_raw'),
            ('/camera_info', '/kinect/depth/camera_info'),
        ]
    )

    lane_target_node = Node(
        package='lane_pixel_to_xyz',
        executable='lane_target_from_xyz',
        name='lane_target_from_xyz',
        output='screen',
        parameters=[{
            'left_topic': '/lane_left_points_xyz',
            'right_topic': '/lane_right_points_xyz',
            'target_topic': '/lane_target_point',
            'valid_topic': '/lane_valid',
            'output_frame': 'kinect_depth',
            'lookahead_z': 1.5,
            'window_half_width': 0.35,
            'min_points_per_side': 2,
        }]
    )

    lane_viz_node = Node(
        package='lane_pixel_to_xyz',
        executable='lane_visualizer',
        name='lane_visualizer',
        output='screen',
    )

    # ==================== 4. YOLO 障碍物 → PointCloud2 ====================
    yolo_nav2_node = Node(
        package='camera_detect',
        executable='run_yolo_nav2',
        name='yolo_nav2',
        output='screen',
    )

    # ==================== 5. Nav2 导航 ====================
    nav2_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([pkg_nav2, 'launch', 'navigation_launch.py'])
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'params_file': PathJoinSubstitution(
                [pkg_milk, 'config', 'nav2', 'nav2_igvc.yaml']
            ),
        }.items()
    )

    # ==================== 6. Motor Controller ====================
    motor_ctrl = Node(
        package='lane_pixel_to_xyz',
        executable='motor_controller',
        name='motor_controller',
        output='screen',
        parameters=[{
            'input_topic': '/cmd_vel',
            'output_topic': '/p2os_driver/cmd_vel',
            'motor_enable': True,
            'max_linear_vel': 0.5,
            'max_angular_vel': 1.0,
        }]
    )

    # ==================== 汇总 ====================
    return LaunchDescription([
        declare_sim,
        LogInfo(msg=['=== IGVC Nav2 + Lane + YOLO 启动 ===']),
        ekf_local,
        slam_node,
        lane_onnx_node,
        pixel_to_xyz_node,
        lane_target_node,
        lane_viz_node,
        yolo_nav2_node,
        nav2_launch,
        motor_ctrl,
    ])
