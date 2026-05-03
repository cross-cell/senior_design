from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch.conditions import IfCondition
from ament_index_python.packages import get_package_share_directory
from launch_ros.actions import Node
import os

def generate_launch_description():
    use_relay   = LaunchConfiguration('use_relay')
    params_file = LaunchConfiguration('params_file')

    declare_relay  = DeclareLaunchArgument('use_relay', default_value='false',
        description='Republish /kinect/points to /ouster/points with RELIABLE QoS.')
    declare_params = DeclareLaunchArgument('params_file',
        default_value=os.path.join(get_package_share_directory('milk_bringup'),
                                   'config', 'obstacles_kinect.yaml'),
        description='YAML for lidar_detection_tracking parameters')

    # 可选：QoS 中继（BEST_EFFORT -> RELIABLE）
    relay = Node(
        package='topic_tools', executable='relay', output='screen',
        arguments=['/kinect/points', '/ouster/points',
                   '--qos-reliability','reliable',
                   '--qos-history','keep_last',
                   '--qos-depth','5'],
        condition=IfCondition(use_relay)
    )

    # 直接起上游节点（不依赖其自带 launch），并做 remap
    detector = Node(
        package='lidar_detection_tracking',
        executable='obstacle_detector',
        name='obstacle_detector',
        output='screen',
        parameters=[params_file],
        remappings=[
            ('/ouster/points', '/kinect/points'),   # 绝对名
            ('ouster/points',  '/kinect/points'),   # 相对名，双保险
        ]
    )

    return LaunchDescription([declare_relay, declare_params, relay, detector])
