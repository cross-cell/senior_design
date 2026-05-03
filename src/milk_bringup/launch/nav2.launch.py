#!/usr/bin/env python3

import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    SetEnvironmentVariable,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node


def generate_launch_description():
    """
    Nav2 启动文件 for Milk Dragon IGVC
    
    使用方式:
      ros2 launch milk_bringup nav2.launch.py
      ros2 launch milk_bringup nav2.launch.py use_rviz:=true
      ros2 launch milk_bringup nav2.launch.py params_file:=/path/to/custom_params.yaml
    """
    
    # 获取包目录
    milk_bringup_dir = get_package_share_directory('milk_bringup')
    nav2_bringup_dir = get_package_share_directory('nav2_bringup')
    
    # 参数文件路径
    default_params_file = PathJoinSubstitution(
        [milk_bringup_dir, 'config', 'nav2', 'nav2_params.yaml']
    )
    
    # 行为树文件路径
    default_bt_xml_file = PathJoinSubstitution(
        [nav2_bringup_dir, 'behavior_trees', 'navigate_w_replanning_new.xml']
    )
    
    # 声明参数
    declare_params_file_arg = DeclareLaunchArgument(
        'params_file',
        default_value=default_params_file,
        description='Nav2 参数文件路径'
    )
    
    declare_bt_xml_file_arg = DeclareLaunchArgument(
        'bt_xml_file',
        default_value=default_bt_xml_file,
        description='行为树 XML 文件路径'
    )
    
    declare_use_sim_time_arg = DeclareLaunchArgument(
        'use_sim_time',
        default_value='false',
        description='是否使用仿真时间'
    )
    
    declare_use_rviz_arg = DeclareLaunchArgument(
        'use_rviz',
        default_value='false',
        description='是否启动 RViz 可视化'
    )
    
    declare_autostart_arg = DeclareLaunchArgument(
        'autostart',
        default_value='true',
        description='导航节点是否自动启动'
    )
    
    # 获取参数值
    params_file = LaunchConfiguration('params_file')
    bt_xml_file = LaunchConfiguration('bt_xml_file')
    use_sim_time = LaunchConfiguration('use_sim_time')
    use_rviz = LaunchConfiguration('use_rviz')
    autostart = LaunchConfiguration('autostart')
    
    # RViz 配置文件
    rviz_config_file = PathJoinSubstitution(
        [nav2_bringup_dir, 'rviz', 'nav2_default_view.rviz']
    )
    
    # 设置环境变量
    set_log_level = SetEnvironmentVariable(
        'RCL_CPP_LOGGING_CONFIG_FILE',
        os.path.join(
            get_package_share_directory('nav2_bringup'),
            'logging_level_default.config'
        )
    )
    
    # 启动 Nav2 Bringup
    nav2_bringup_cmd = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(nav2_bringup_dir, 'launch', 'bringup_launch.py')
        ),
        launch_arguments={
            'params_file': params_file,
            'bt_xml_file': bt_xml_file,
            'use_sim_time': use_sim_time,
            'autostart': autostart,
        }.items()
    )
    
    # RViz 节点
    rviz_cmd = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config_file],
        condition=LaunchConfigurationEquals('use_rviz', 'true'),
        remappings=[
            ('/map', '/map'),
            ('/tf', '/tf'),
            ('/cmd_vel_nav', '/cmd_vel'),
        ]
    ) if use_rviz else None
    
    # 创建启动描述
    ld = LaunchDescription()
    
    # 添加设置
    ld.add_action(set_log_level)
    
    # 添加参数声明
    ld.add_action(declare_params_file_arg)
    ld.add_action(declare_bt_xml_file_arg)
    ld.add_action(declare_use_sim_time_arg)
    ld.add_action(declare_use_rviz_arg)
    ld.add_action(declare_autostart_arg)
    
    # 添加启动文件
    ld.add_action(nav2_bringup_cmd)
    
    # 添加 RViz（如果启用）
    if rviz_cmd is not None:
        ld.add_action(rviz_cmd)
    
    return ld


# 辅助函数：条件判断
from launch.conditions import LaunchConfigurationEquals


class LaunchConfigurationEquals:
    """条件判断类（使用字符串比较）"""
    
    def __init__(self, key: str, value: str):
        self.key = key
        self.value = value
    
    def __call__(self, context) -> bool:
        config_value = LaunchConfiguration(self.key).perform(context)
        return config_value == self.value
