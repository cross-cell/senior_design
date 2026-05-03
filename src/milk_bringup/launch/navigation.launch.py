#!/usr/bin/env python3
"""
完整导航系统启动文件 - 使用AMCL定位 + Sensor Fusion + Nav2
"""
import os
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # 获取包路径
    bringup_dir = get_package_share_directory('milk_bringup')
    nav2_bringup_dir = get_package_share_directory('nav2_bringup')
    
    # 参数
    map_yaml_file = LaunchConfiguration('map_yaml_file')
    params_file = LaunchConfiguration('params_file')
    use_sim_time = LaunchConfiguration('use_sim_time')
    autostart = LaunchConfiguration('autostart')
    use_sensor_fusion = LaunchConfiguration('use_sensor_fusion')
    
    # 声明参数
    declare_map_yaml_file_cmd = DeclareLaunchArgument(
        'map_yaml_file',
        default_value=os.path.expanduser('~/milk_dragon_ws/indoor_map_nav2.yaml'),
        description='加载的地图YAML文件路径（.yaml文件）')
    
    declare_params_file_cmd = DeclareLaunchArgument(
        'params_file',
        default_value=os.path.join(bringup_dir, 'config', 'nav2', 'nav2_params.yaml'),
        description='Nav2 参数文件路径')
    
    declare_use_sim_time_cmd = DeclareLaunchArgument(
        'use_sim_time',
        default_value='false',
        description='使用仿真时间')
    
    declare_autostart_cmd = DeclareLaunchArgument(
        'autostart',
        default_value='true',
        description='自动启动导航栈')
    
    declare_use_sensor_fusion_cmd = DeclareLaunchArgument(
        'use_sensor_fusion',
        default_value='true',
        description='启用传感器融合（robot_localization EKF）')
    
    # 启动传感器融合（可选）
    sensor_fusion_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(bringup_dir, 'launch', 'sensor_fusion.launch.py')),
        launch_arguments={
            'use_sim_time': use_sim_time,
        }.items(),
        condition=None  # 总是启动，如果不需要可以设置use_sensor_fusion:=false
    )
    
    # 启动地图服务器 + AMCL定位
    localization_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup_dir, 'launch', 'localization_launch.py')),
        launch_arguments={
            'map': map_yaml_file,
            'use_sim_time': use_sim_time,
            'params_file': params_file,
        }.items()
    )
    
    # 启动 Nav2 导航栈
    nav2_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup_dir, 'launch', 'navigation_launch.py')),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'autostart': autostart,
            'params_file': params_file,
        }.items()
    )
    
    return LaunchDescription([
        # 声明参数
        declare_map_yaml_file_cmd,
        declare_params_file_cmd,
        declare_use_sim_time_cmd,
        declare_autostart_cmd,
        declare_use_sensor_fusion_cmd,
        
        # 启动节点
        sensor_fusion_launch,
        localization_launch,
        nav2_launch,
    ])
