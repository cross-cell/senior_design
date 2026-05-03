"""
Test Motion Launch File
Launches sensor fusion with gamepad simulator or direct motion commander.

Usage:
  ros2 launch milk_bringup test_motion.launch.py mode:=forward duration:=20.0
  ros2 launch milk_bringup test_motion.launch.py mode:=rotate_ccw simulator:=direct
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch.conditions import IfCondition
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    # Get package directories
    milk_bringup_dir = get_package_share_directory('milk_bringup')
    config_dir = os.path.join(milk_bringup_dir, 'config')
    
    # Declare launch arguments
    declare_imu_port_arg = DeclareLaunchArgument(
        'imu_port',
        default_value='/dev/witmotion',
        description='IMU (Witmotion) serial port'
    )
    
    declare_p2os_port_arg = DeclareLaunchArgument(
        'p2os_port',
        default_value='/dev/pioneer',
        description='P2OS (Pioneer) serial port'
    )
    
    declare_simulator_arg = DeclareLaunchArgument(
        'simulator',
        default_value='gamepad',
        choices=['gamepad', 'direct', 'none'],
        description='Motion simulator type: gamepad (via joy), direct (via cmd_vel), or none'
    )
    
    declare_mode_arg = DeclareLaunchArgument(
        'mode',
        default_value='forward',
        choices=['forward', 'backward', 'rotate_ccw', 'rotate_cw', 'strafe_left', 'strafe_right', 'square', 'circle'],
        description='Motion pattern: forward, rotate_ccw, rotate_cw, square, circle, etc.'
    )
    
    declare_duration_arg = DeclareLaunchArgument(
        'duration',
        default_value='15.0',
        description='Motion duration in seconds'
    )
    
    declare_linear_velocity_arg = DeclareLaunchArgument(
        'linear_velocity',
        default_value='0.3',
        description='Linear velocity in m/s (for direct motion)'
    )
    
    declare_angular_velocity_arg = DeclareLaunchArgument(
        'angular_velocity',
        default_value='0.5',
        description='Angular velocity in rad/s (for direct motion)'
    )
    
    declare_enable_ekf_arg = DeclareLaunchArgument(
        'enable_ekf',
        default_value='true',
        choices=['true', 'false'],
        description='Enable EKF local node'
    )
    
    declare_enable_rviz_arg = DeclareLaunchArgument(
        'enable_rviz',
        default_value='true',
        choices=['true', 'false'],
        description='Enable RViz visualization'
    )
    
    # P2OS Driver node
    p2os_driver_node = Node(
        package='p2os_driver',
        executable='p2os_driver_node',
        name='p2os_driver',
        parameters=[{
            'port': LaunchConfiguration('p2os_port'),
            'baud_rate': 9600,
        }],
        output='screen',
    )
    
    # Witmotion IMU node
    witmotion_imu_node = Node(
        package='witmotion_ros2',
        executable='witmotion_ros2',
        name='witmotion_ros2',
        parameters=[{
            'port': LaunchConfiguration('imu_port'),
            'baud_rate': 115200,
        }],
        output='screen',
    )
    
    # EKF Local node
    ekf_local_node = Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_local_node',
        output='screen',
        parameters=[os.path.join(config_dir, 'robot_localization', 'ekf_local.yaml')],
        remappings=[('odometry/filtered', 'odometry/local')],
        condition=IfCondition(LaunchConfiguration('enable_ekf'))
    )
    
    # Static transform: base_link -> imu_link
    static_transform_node = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        arguments=['0', '0', '0', '0', '0', '0', 'base_link', 'imu_link'],
        output='screen',
    )
    
    # Gamepad simulator node
    gamepad_simulator_node = Node(
        package='milk_bringup',
        executable='gamepad_simulator.py',
        name='gamepad_simulator',
        parameters=[{
            'publish_rate': 10.0,
            'forward_speed': 0.5,
            'turn_speed': 0.3,
            'duration': LaunchConfiguration('duration'),
            'mode': LaunchConfiguration('mode'),
        }],
        output='screen',
        condition=IfCondition(LaunchConfiguration('simulator').perform(None) == 'gamepad')
    )
    
    # Direct motion commander node
    direct_motion_node = Node(
        package='milk_bringup',
        executable='direct_motion_commander.py',
        name='direct_motion_commander',
        parameters=[{
            'publish_rate': 10.0,
            'linear_velocity': LaunchConfiguration('linear_velocity'),
            'angular_velocity': LaunchConfiguration('angular_velocity'),
            'duration': LaunchConfiguration('duration'),
            'mode': LaunchConfiguration('mode'),
        }],
        output='screen',
        condition=IfCondition(LaunchConfiguration('simulator').perform(None) == 'direct')
    )
    
    # Teleop node (for manual control via gamepad if simulator is none)
    p2os_teleop_node = Node(
        package='p2os_teleop',
        executable='teleop_base',
        name='p2os_teleop',
        parameters=[{
            'max_vx': 0.6,
            'max_vy': 0.6,
            'max_vw': 0.8,
            'deadman_button': 0,
            'run_button': 0,
        }],
        output='screen',
        condition=IfCondition(LaunchConfiguration('simulator').perform(None) == 'none')
    )
    
    # RViz node (optional)
    rviz_config_file = os.path.join(config_dir, 'sensor_fusion.rviz')
    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        arguments=['-d', rviz_config_file],
        output='screen',
        condition=IfCondition(LaunchConfiguration('enable_rviz'))
    )
    
    # Info messages
    log_params = LogInfo(
        msg=[
            'Test Motion Configuration:\n',
            '  Simulator: ', LaunchConfiguration('simulator'), '\n',
            '  Mode: ', LaunchConfiguration('mode'), '\n',
            '  Duration: ', LaunchConfiguration('duration'), 's\n',
            '  Linear velocity: ', LaunchConfiguration('linear_velocity'), ' m/s\n',
            '  Angular velocity: ', LaunchConfiguration('angular_velocity'), ' rad/s\n',
            '  P2OS port: ', LaunchConfiguration('p2os_port'), '\n',
            '  IMU port: ', LaunchConfiguration('imu_port'), '\n',
        ]
    )
    
    return LaunchDescription([
        declare_imu_port_arg,
        declare_p2os_port_arg,
        declare_simulator_arg,
        declare_mode_arg,
        declare_duration_arg,
        declare_linear_velocity_arg,
        declare_angular_velocity_arg,
        declare_enable_ekf_arg,
        declare_enable_rviz_arg,
        log_params,
        p2os_driver_node,
        witmotion_imu_node,
        static_transform_node,
        ekf_local_node,
        gamepad_simulator_node,
        direct_motion_node,
        p2os_teleop_node,
        rviz_node,
    ])
