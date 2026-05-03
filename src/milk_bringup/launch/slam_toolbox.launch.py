#!/usr/bin/env python3
"""
SLAM Toolbox Launch File
Launches SLAM Toolbox for 2D mapping with Pioneer 3DX + LiDAR

Modes:
  mapping      - Create new map (default)
  localization - Localize on existing map
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    """Generate launch description for SLAM Toolbox"""
    
    # Arguments
    mode_arg = DeclareLaunchArgument(
        'mode',
        default_value='mapping',
        choices=['mapping', 'localization'],
        description='SLAM mode: mapping (create new map) or localization (use existing map)'
    )
    
    scan_topic_arg = DeclareLaunchArgument(
        'scan_topic',
        default_value='/scan',
        description='LiDAR scan topic'
    )
    
    map_file_arg = DeclareLaunchArgument(
        'map_file',
        default_value='/tmp/map',
        description='Map file path (for localization mode)'
    )
    
    use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value='false',
        description='Use simulation time'
    )
    
    # Get parameters - use source directory since config files aren't installed
    config_file = os.path.expanduser('~/milk_dragon_ws/src/milk_bringup/config/slam/slam_toolbox.yaml')
    
    mode = LaunchConfiguration('mode')
    scan_topic = LaunchConfiguration('scan_topic')
    map_file = LaunchConfiguration('map_file')
    use_sim_time = LaunchConfiguration('use_sim_time')
    
    # SLAM Toolbox node
    slam_toolbox_node = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        namespace='',
        parameters=[
            config_file,
            {
                'use_sim_time': use_sim_time,
                'scan_topic': scan_topic,
                'map_file_name': map_file,
                'mode': mode,
            }
        ],
        remappings=[
            ('/scan', scan_topic),
        ],
        output='screen',
    )
    
    # Lifecycle manager for SLAM Toolbox
    lifecycle_node = Node(
        package='nav2_lifecycle_manager',
        executable='lifecycle_manager',
        name='lifecycle_manager_slam',
        output='screen',
        parameters=[
            {'use_sim_time': use_sim_time},
            {'autostart': True},
            {'node_names': ['slam_toolbox']},
        ],
    )
    
    # Map saver node (for saving map)
    map_saver = Node(
        package='nav2_map_server',
        executable='map_saver_cli',
        arguments=['-f', '/tmp/my_map'],
        output='screen',
        condition=IfCondition(LaunchConfiguration('save_map', default='false'))
    )
    
    # Static TF: odom -> base_link (if no odometry source)
    static_tf_odom_base = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_odom_to_base',
        arguments=['0', '0', '0', '0', '0', '0', 'odom', 'base_link'],
        output='screen'
    )
    
    # Static TF: base_link -> laser
    static_tf_base_laser = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_base_to_laser',
        arguments=['0', '0', '0', '0', '0', '0', 'base_link', 'laser'],
        output='screen'
    )
    
    # Log mode info
    log_mode = LogInfo(
        msg=['SLAM Toolbox launched in ', mode, ' mode']
    )
    
    return LaunchDescription([
        # Arguments
        mode_arg,
        scan_topic_arg,
        map_file_arg,
        use_sim_time_arg,
        
        # Log info
        log_mode,
        
        # Static TF publishers
        static_tf_odom_base,
        static_tf_base_laser,
        
        # Nodes
        slam_toolbox_node,
        map_saver,
    ])
