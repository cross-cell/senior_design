#!/usr/bin/env python3
"""
Enhanced Sensor Fusion Launch File
Launches IMU, Pioneer 3DX odometry, GPS, and robot_localization EKF nodes
with support for optimized configurations for three-sensor fusion.

Features:
- Two-sensor fusion: IMU + Odometry (local EKF)
- Three-sensor fusion: IMU + Odometry + GPS (local + global EKF with navsat_transform)
- Configuration selection: original vs optimized parameter sets
- Automatic topic remapping and frame transforms

Author: Antigravity AI
Date: 2025-11-25
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, TextSubstitution
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory
import os
import yaml


def generate_launch_description():
    """
    Generate launch description for multi-sensor fusion with three sensors.
    
    Command Examples:
    ================
    # Two-sensor fusion (IMU + Odometry) - recommended for indoor testing
    ros2 launch milk_bringup sensor_fusion.launch.py \
        ekf_local_enabled:=true \
        ekf_global_enabled:=false
    
    # Three-sensor fusion (IMU + Odometry + GPS) - requires outdoor GPS signal
    ros2 launch milk_bringup sensor_fusion.launch.py \
        ekf_local_enabled:=true \
        ekf_global_enabled:=true \
        gps_enabled:=true
    
    # Three-sensor fusion with optimized configs
    ros2 launch milk_bringup sensor_fusion.launch.py \
        ekf_local_enabled:=true \
        ekf_global_enabled:=true \
        gps_enabled:=true \
        use_optimized_ekf:=true
    """
    
    # ========================================
    # Launch Arguments
    # ========================================
    
    # IMU Configuration
    imu_port_arg = DeclareLaunchArgument(
        'imu_port',
        default_value='/dev/witmotion',
        description='Serial port for WitMotion IMU'
    )
    
    imu_enabled_arg = DeclareLaunchArgument(
        'imu_enabled',
        default_value='true',
        description='Enable IMU sensor'
    )
    
    # Pioneer 3DX Configuration
    p2os_port_arg = DeclareLaunchArgument(
        'p2os_port',
        default_value='/dev/pioneer',
        description='Serial port for Pioneer 3DX robot'
    )
    
    p2os_enabled_arg = DeclareLaunchArgument(
        'p2os_enabled',
        default_value='true',
        description='Enable Pioneer 3DX odometry'
    )
    
    # GPS Configuration
    gps_enabled_arg = DeclareLaunchArgument(
        'gps_enabled',
        default_value='false',
        description='Enable GPS sensor (u-blox ZED-F9P) for three-sensor fusion'
    )
    
    gps_port_arg = DeclareLaunchArgument(
        'gps_port',
        default_value='/dev/ttyACM0',
        description='Serial port for GPS receiver'
    )
    
    # EKF Configuration
    ekf_local_enabled_arg = DeclareLaunchArgument(
        'ekf_local_enabled',
        default_value='true',
        description='Enable local EKF (50Hz, IMU + Odometry fusion)'
    )
    
    ekf_global_enabled_arg = DeclareLaunchArgument(
        'ekf_global_enabled',
        default_value='false',
        description='Enable global EKF (30Hz, IMU + Odometry + GPS fusion)'
    )
    
    # Configuration Selection
    use_optimized_ekf_arg = DeclareLaunchArgument(
        'use_optimized_ekf',
        default_value='false',
        description='Use optimized EKF configs (ekf_local_optimized.yaml, ekf_global_optimized.yaml) instead of default'
    )
    
    # Visualization
    rviz_enabled_arg = DeclareLaunchArgument(
        'rviz_enabled',
        default_value='false',
        description='Launch RViz for visualization'
    )
    
    # ========================================
    # Launch Configurations
    # ========================================
    imu_port = LaunchConfiguration('imu_port')
    imu_enabled = LaunchConfiguration('imu_enabled')
    p2os_port = LaunchConfiguration('p2os_port')
    p2os_enabled = LaunchConfiguration('p2os_enabled')
    gps_enabled = LaunchConfiguration('gps_enabled')
    gps_port = LaunchConfiguration('gps_port')
    ekf_local_enabled = LaunchConfiguration('ekf_local_enabled')
    ekf_global_enabled = LaunchConfiguration('ekf_global_enabled')
    use_optimized_ekf = LaunchConfiguration('use_optimized_ekf')
    rviz_enabled = LaunchConfiguration('rviz_enabled')
    
    pkg_share = get_package_share_directory('milk_bringup')
    
    # ========================================
    # Sensor Nodes
    # ========================================
    
    # WitMotion IMU Node
    witmotion_node = Node(
        package='witmotion_ros2',
        executable='witmotion_ros2_node',
        name='witmotion_ros2_node',
        output='screen',
        parameters=[
            {
                'port': imu_port,
                'baud_rate': 115200,
                'update_rate': 50.0,
                'frame_id': 'base_link',
                'enable_tilt_calibration': True,
            }
        ],
        condition=IfCondition(imu_enabled)
    )
    
    # Pioneer 3DX Odometry Driver
    p2os_node = Node(
        package='p2os_driver',
        executable='p2os_node',
        name='p2os_node',
        output='screen',
        parameters=[
            {
                'port': p2os_port,
                'publish_odometry': True,
                'publish_motor_state': True,
            }
        ],
        condition=IfCondition(p2os_enabled)
    )
    
    # U-Blox GPS Node (optional, for three-sensor fusion)
    ublox_gps_node = Node(
        package='ublox_gps',
        executable='ublox_gps_node',
        name='ublox_gps_node',
        output='screen',
        condition=IfCondition(gps_enabled),
        parameters=[{
            'device': gps_port,
            'baudrate': 460800,
            'frame_id': 'gps_link',
            'enable_nav_pvt': True,
            'enable_nav_relposned': False,
            'enable_rtcm': False,
            'nav_rate': 10,  # 10 Hz
        }]
    )
    
    # ========================================
    # Robot Localization Nodes
    # ========================================
    
    # Local EKF Node (50Hz, IMU + Wheel Odometry)
    # This node fuses high-frequency IMU and wheel odometry
    ekf_local_node = Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_local_node',
        output='screen',
        parameters=[
            PathJoinSubstitution([
                FindPackageShare('milk_bringup'),
                'config',
                'robot_localization',
                TextSubstitution(
                    text='ekf_local_optimized.yaml' if use_optimized_ekf.evaluate(None) == 'true' else 'ekf_local.yaml'
                )
            ])
        ],
        remappings=[
            ('odometry/filtered', 'odometry/local')
        ],
        condition=IfCondition(ekf_local_enabled)
    )
    
    # Global EKF Node (30Hz, IMU + Odometry + GPS)
    # This node fuses local EKF output with GPS for global positioning
    ekf_global_node = Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_global_node',
        output='screen',
        parameters=[
            PathJoinSubstitution([
                FindPackageShare('milk_bringup'),
                'config',
                'robot_localization',
                TextSubstitution(
                    text='ekf_global_optimized.yaml' if use_optimized_ekf.evaluate(None) == 'true' else 'ekf_global.yaml'
                )
            ])
        ],
        remappings=[
            ('odometry/filtered', 'odometry/global'),
            ('odom0', '/odometry/local'),
            ('imu0', '/witmotion/imu'),
            ('pose0', '/odometry/gps')
        ],
        condition=IfCondition(ekf_global_enabled)
    )
    
    # Navsat Transform Node (converts GPS to odometry)
    # Required for GPS integration - converts lat/lon to UTM coordinates
    navsat_transform_node = Node(
        package='robot_localization',
        executable='navsat_transform_node',
        name='navsat_transform_node',
        output='screen',
        parameters=[
            PathJoinSubstitution([
                FindPackageShare('milk_bringup'),
                'config',
                'gps',
                'ublox_config.yaml'
            ])
        ],
        remappings=[
            ('imu', '/witmotion/imu'),
            ('gps/fix', '/fix'),
            ('odometry/filtered', '/odometry/global'),
            ('odometry/gps', '/odometry/gps')
        ],
        condition=IfCondition(gps_enabled)
    )
    
    # ========================================
    # Static TF Publishers
    # ========================================
    
    # Map -> Odom transform (required for global EKF)
    map_odom_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='map_odom_tf_broadcaster',
        arguments=[
            '0', '0', '0', '0', '0', '0',
            'map', 'odom'
        ],
        condition=IfCondition(ekf_global_enabled)
    )
    
    # Odom -> Base Link transform (required for local EKF)
    odom_baselink_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='odom_baselink_tf_broadcaster',
        arguments=[
            '0', '0', '0', '0', '0', '0',
            'odom', 'base_link'
        ],
        condition=UnlessCondition(ekf_local_enabled)  # EKF publishes this if enabled
    )
    
    # GPS -> Base Link transform
    gps_baselink_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='gps_baselink_tf_broadcaster',
        arguments=[
            '0', '0', '0', '0', '0', '0',
            'base_link', 'gps_link'
        ],
        condition=IfCondition(gps_enabled)
    )
    
    # IMU -> Base Link transform
    imu_baselink_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='imu_baselink_tf_broadcaster',
        arguments=[
            '0', '0', '0', '0', '0', '0',
            'base_link', 'imu_link'
        ],
        condition=IfCondition(imu_enabled)
    )
    
    # ========================================
    # RViz Visualization (optional)
    # ========================================
    
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=[
            '-d', os.path.join(pkg_share, 'config', 'rviz', 'sensor_fusion.rviz')
        ],
        condition=IfCondition(rviz_enabled)
    )
    
    # ========================================
    # Return Launch Description
    # ========================================
    
    return LaunchDescription([
        # Arguments
        imu_port_arg,
        imu_enabled_arg,
        p2os_port_arg,
        p2os_enabled_arg,
        gps_enabled_arg,
        gps_port_arg,
        ekf_local_enabled_arg,
        ekf_global_enabled_arg,
        use_optimized_ekf_arg,
        rviz_enabled_arg,
        
        # Sensor Nodes
        witmotion_node,
        p2os_node,
        ublox_gps_node,
        
        # Localization Nodes
        ekf_local_node,
        ekf_global_node,
        navsat_transform_node,
        
        # Transform Publishers
        map_odom_tf,
        odom_baselink_tf,
        gps_baselink_tf,
        imu_baselink_tf,
        
        # Visualization
        rviz_node,
    ])
