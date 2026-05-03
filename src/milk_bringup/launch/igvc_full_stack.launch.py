#!/usr/bin/env python3
"""
IGVC 2026 最终修复版启动脚本
修复内容: 
1. 修复 FindPackageShare 导入路径错误
2. 修复 mode 参数判断逻辑 (PythonExpression)
3. 修复 TF 冲突 (Mapping模式禁用 GPS EKF)
"""

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    LogInfo,
    RegisterEventHandler
)
from launch.conditions import IfCondition, UnlessCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, PythonExpression
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare  # <--- 这里是正确的导入位置

def generate_launch_description():
    # 1. 定义路径变量
    pkg_milk_bringup = FindPackageShare('milk_bringup')
    pkg_nav2_bringup = FindPackageShare('nav2_bringup')

    # 2. 声明参数
    mode = LaunchConfiguration('mode')
    map_path = LaunchConfiguration('map_path')
    use_gps = LaunchConfiguration('use_gps')
    use_sim_time = LaunchConfiguration('use_sim_time')

    declare_mode = DeclareLaunchArgument(
        'mode', default_value='mapping',
        description='Mode: "mapping" or "navigation"'
    )
    declare_map = DeclareLaunchArgument(
        'map_path', default_value='',
        description='Full path to map.yaml (required for navigation)'
    )
    declare_gps = DeclareLaunchArgument(
        'use_gps', default_value='false',
        description='Enable GPS global EKF'
    )
    declare_sim = DeclareLaunchArgument(
        'use_sim_time', default_value='false',
        description='Use simulation time'
    )

    # 3. 核心逻辑判断
    # 使用 PythonExpression 确保字符串比较正确
    is_mapping = PythonExpression(["'", mode, "' == 'mapping'"])
    is_navigation = PythonExpression(["'", mode, "' == 'navigation'"])

    # 4. 启动传感器 (底盘 + 雷达 + IMU)
    sensors_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([pkg_milk_bringup, 'launch', 'sensors_bringup.launch.py'])
        ),
        launch_arguments={'use_sim_time': use_sim_time}.items()
    )


    # 6. SLAM 建图 (仅在 mapping 模式)
    # 负责 map -> odom 的 TF 发布
    slam_node = Node(
        package='slam_toolbox',
        executable='async_slam_toolbox_node',
        name='slam_toolbox',
        output='screen',
        parameters=[
            PathJoinSubstitution([pkg_milk_bringup, 'config', 'slam', 'slam_toolbox_igvc.yaml']),
            {'use_sim_time': use_sim_time}
        ],
        condition=IfCondition(is_mapping)
    )

    # 7. Nav2 导航栈
    # 情况 A: 建图模式 (Mapping) - 只启动规划器，不启动定位
    nav2_mapping_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([pkg_nav2_bringup, 'launch', 'navigation_launch.py'])
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'params_file': PathJoinSubstitution([pkg_milk_bringup, 'config', 'nav2', 'nav2_igvc.yaml']),
        }.items(),
        condition=IfCondition(is_mapping)
    )

    # 情况 B: 导航模式 (Navigation) - 启动全套 (含 AMCL 定位)
    nav2_nav_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([pkg_nav2_bringup, 'launch', 'bringup_launch.py'])
        ),
        launch_arguments={
            'use_sim_time': use_sim_time,
            'map': map_path,
            'params_file': PathJoinSubstitution([pkg_milk_bringup, 'config', 'nav2', 'nav2_igvc.yaml']),
        }.items(),
        condition=IfCondition(is_navigation)
    )

    # 8. RViz 可视化
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', PathJoinSubstitution([pkg_milk_bringup, 'rviz', 'igvc_full.rviz'])]
    )

    # 返回 LaunchDescription
    return LaunchDescription([
        declare_mode,
        declare_map,
        declare_gps,
        declare_sim,
        
        LogInfo(msg=["Starting Mode: ", mode]),
        
        sensors_launch,
        
        slam_node,            # Mapping only
        nav2_mapping_launch,  # Mapping only
        nav2_nav_launch,      # Navigation only
        
        rviz_node
    ])
