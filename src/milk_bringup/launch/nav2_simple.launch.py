#!/usr/bin/env python3

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


def generate_launch_description():
    """
    Nav2 简化启动脚本 for Milk Dragon IGVC
    
    自动使用工作空间中的配置文件
    """
    
    milk_bringup_dir = get_package_share_directory('milk_bringup')
    nav2_bringup_dir = get_package_share_directory('nav2_bringup')
    
    # 使用工作空间中的配置文件
    params_file = os.path.join(
        milk_bringup_dir, 'config', 'nav2', 'nav2_params.yaml'
    )
    
    # 使用 Nav2 官方的行为树
    bt_xml_file = os.path.join(
        nav2_bringup_dir, 'behavior_trees', 'navigate_w_replanning_new.xml'
    )
    
    # 启动 Nav2
    nav2_bringup_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup_dir, 'launch', 'bringup_launch.py')
        ),
        launch_arguments={
            'params_file': params_file,
            'bt_xml_file': bt_xml_file,
            'use_sim_time': 'false',
            'autostart': 'true',
        }.items()
    )
    
    ld = LaunchDescription([nav2_bringup_launch])
    
    return ld
