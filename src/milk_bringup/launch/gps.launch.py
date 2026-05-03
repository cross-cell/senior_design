"""Launch ublox_gps node for GNSS positioning."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from ament_index_python.packages import get_package_share_directory
import os


def generate_launch_description():
    # Declare arguments
    declare_gps_port = DeclareLaunchArgument(
        'gps_port',
        default_value='/dev/ttyACM0',
        description='Serial port for GPS device'
    )
    
    gps_port = LaunchConfiguration('gps_port')
    
    # ublox_gps node
    ublox_gps_node = Node(
        package='ublox_gps',
        executable='ublox_gps_node',
        name='ublox_gps',
        output='screen',
        parameters=[{
            'device': gps_port,
            'baudrate': 115200,
            'frame_id': 'gps_link',
            'navsys': 0,  # Auto
            'enable_nav_pvt': True,
            'enable_nav_relposned': False,
            'enable_rtcm': False,
        }]
    )
    
    return LaunchDescription([
        declare_gps_port,
        ublox_gps_node,
    ])
