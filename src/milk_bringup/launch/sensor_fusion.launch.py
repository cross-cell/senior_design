#!/usr/bin/env python3
"""
Sensor Fusion Launch File
Launches IMU, Pioneer 3DX odometry, and robot_localization EKF nodes
for sensor fusion.

Author: Antigravity AI
Date: 2025-11-25
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.conditions import IfCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, TextSubstitution
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory
import os
import yaml


def generate_launch_description():
    # ========================================
    # Launch Arguments (with simple defaults)
    # ========================================
    # Declare all arguments FIRST, before loading config
    # This allows command-line overrides to take precedence
    
    # IMU configuration
    imu_port_arg = DeclareLaunchArgument(
        'imu_port',
        default_value='/dev/witmotion',  # Simple default
        description='Serial port for WitMotion IMU'
    )
    
    imu_enabled_arg = DeclareLaunchArgument(
        'imu_enabled',
        default_value='true',
        description='Enable IMU sensor'
    )
    
    # Pioneer 3DX configuration
    p2os_port_arg = DeclareLaunchArgument(
        'p2os_port',
        default_value='/dev/pioneer',  # Simple default
        description='Serial port for Pioneer 3DX'
    )
    
    p2os_enabled_arg = DeclareLaunchArgument(
        'p2os_enabled',
        default_value='true',
        description='Enable Pioneer 3DX odometry'
    )
    
    # GPS configuration (for future use)
    gps_enabled_arg = DeclareLaunchArgument(
        'gps_enabled',
        default_value='false',
        description='Enable GPS sensor (u-blox ZED-F9P)'
    )
    
    gps_port_arg = DeclareLaunchArgument(
        'gps_port',
        default_value='/dev/ttyACM0',
        description='Serial port for GPS'
    )
    
    # EKF configuration
    ekf_local_enabled_arg = DeclareLaunchArgument(
        'ekf_local_enabled',
        default_value='true',
        description='Enable local EKF (IMU + Odometry)'
    )
    
    ekf_global_enabled_arg = DeclareLaunchArgument(
        'ekf_global_enabled',
        default_value='false',
        description='Enable global EKF (IMU + Odometry + GPS)'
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
    rviz_enabled = LaunchConfiguration('rviz_enabled')
    
    # Load config file for reference (optional, for backwards compatibility)
    pkg_share = get_package_share_directory('milk_bringup')
    config_file = os.path.join(pkg_share, 'config', 'sensors.yaml')
    sensor_config = {
        'imu': {'baud_rate': 115200, 'update_rate': 50.0, 'frame_id': 'base_link'},
        'p2os': {'mock_hardware': False},
        'gps': {'frame_id': 'gps', 'rate': 4},
    }
    if os.path.exists(config_file):
        with open(config_file, 'r') as f:
            loaded_config = yaml.safe_load(f)
            if loaded_config:
                sensor_config.update(loaded_config)
    
    # Debug: print final configuration (including command-line overrides)
    print(f"[DEBUG] Launch args: IMU port={imu_port}, P2OS port={p2os_port}")
    
    # ========================================
    # Sensor Nodes
    # ========================================
    
    # WitMotion IMU Node
    imu_node = Node(
        package='witmotion_ros2',
        executable='witmotion_ros2',
        name='witmotion_node',
        output='screen',
        parameters=[{
            'port': imu_port,
            'baud_rate': 115200,
            'update_rate': 50.0,
            'frame_id': 'base_link',
            'topic_name': '/witmotion'
        }],
        condition=IfCondition(imu_enabled)
    )
    
    # Pioneer 3DX Driver Node
    # Pass all parameters directly instead of loading from config file
    # to ensure proper parameter override precedence
    p2os_driver_node = Node(
        package='p2os_driver',
        executable='p2os_driver',
        name='p2os',
        output='screen',
        parameters=[{
            'port': p2os_port,  # Use LaunchConfiguration directly (will be substituted)
            'mock_hardware': False,
            'use_tcp': False,
            'tcp_remote_host': '192.168.0.60',
            'tcp_remote_port': 8101,
            'desired_freq': 10,
            'motor_max_speed': 500,
            'motor_max_turnspeed': 100,
            'motor_max_trans_accel': 200,
            'motor_max_trans_decel': 200,
            'motor_max_rot_accel': 100,
            'motor_max_rot_decel': 100,
            'rot_kp': 10,
            'rot_kv': 5,
            'rot_ki': 0,
            'trans_kp': 10,
            'trans_kv': 5,
            'trans_ki': 0,
            'bumpstall': -1,
            'use_sonar': True,
            'odom_frame_id': 'odom',
            'base_link_frame_id': 'base_link',
        }],
        condition=IfCondition(p2os_enabled)
    )
    
    # P2OS URDF Publisher (optional - only if p2os_urdf is available)
    # This is optional for sensor fusion, only needed for visualization
    try:
        from ament_index_python.packages import get_package_share_directory as get_pkg_share
        get_pkg_share('p2os_urdf')  # Check if package exists
        p2os_urdf_available = True
    except:
        p2os_urdf_available = False
    
    if p2os_urdf_available:
        p2os_urdf_node = Node(
            package='p2os_urdf',
            executable='p2os_publisher',
            name='p2os_urdf_publisher',
            output='screen',
            condition=IfCondition(p2os_enabled)
        )
    else:
        p2os_urdf_node = None
    
    # GPS Node - Simple U-Blox GNSS configuration (without RTK)
    gps_node = Node(
        package='ublox_gps',
        executable='ublox_gps_node',
        name='ublox_gps',
        output='screen',
        condition=IfCondition(gps_enabled),
        parameters=[{
            'device': gps_port,
            'baudrate': 115200,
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
    
    # Local EKF Node (IMU + Odometry)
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
                'ekf_local.yaml'
            ])
        ],
        remappings=[
            ('odometry/filtered', 'odometry/local')
        ],
        condition=IfCondition(ekf_local_enabled)
    )
    
    # Global EKF Node (IMU + Odometry + GPS)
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
                'ekf_global.yaml'
            ])
        ],
        remappings=[
            ('odometry/filtered', 'odometry/global')
        ],
        condition=IfCondition(ekf_global_enabled)
    )
    
    # Navsat Transform Node (GPS to Odometry conversion)
    navsat_transform_node = Node(
        package='robot_localization',
        executable='navsat_transform_node',
        name='navsat_transform_node',
        output='screen',
        parameters=[
            PathJoinSubstitution([
                FindPackageShare('milk_bringup'),
                'config',
                'robot_localization',
                'ekf_global.yaml'
            ])
        ],
        remappings=[
            ('imu', '/witmotion/imu'),
            ('gps/fix', '/fix'),
            ('odometry/filtered', 'odometry/global'),
            ('odometry/gps', 'odometry/gps')
        ],
        condition=IfCondition(gps_enabled)
    )
    
    # ========================================
    # Static TF Publishers
    # ========================================
    
    # base_link to imu_link transform (adjust based on your robot's actual IMU position)
    static_tf_base_to_imu = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_tf_base_to_imu',
        arguments=['0', '0', '0', '0', '0', '0', 'base_link', 'imu_link'],
        output='screen'
    )
    
    # ========================================
    # Visualization
    # ========================================
    
    # RViz Node
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', PathJoinSubstitution([
            FindPackageShare('milk_bringup'),
            'config',
            'sensor_fusion.rviz'
        ])],
        condition=IfCondition(rviz_enabled)
    )
    
    # ========================================
    # Launch Description
    # ========================================
    
    # Build the launch description list
    launch_list = [
        # Arguments
        imu_port_arg,
        imu_enabled_arg,
        p2os_port_arg,
        p2os_enabled_arg,
        gps_enabled_arg,
        gps_port_arg,
        ekf_local_enabled_arg,
        ekf_global_enabled_arg,
        rviz_enabled_arg,
        
        # Sensor nodes
        imu_node,
        p2os_driver_node,
        gps_node,
        
        # Robot localization nodes
        ekf_local_node,
        ekf_global_node,
        navsat_transform_node,
        
        # Static transforms
        static_tf_base_to_imu,
        
        # Visualization
        # rviz_node,  # Commented out for now, uncomment when rviz config is ready
    ]
    
    # Add p2os_urdf_node if available
    if p2os_urdf_node is not None:
        launch_list.insert(launch_list.index(gps_launch), p2os_urdf_node)
    
    return LaunchDescription(launch_list)
