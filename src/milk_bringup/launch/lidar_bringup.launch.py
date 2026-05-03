from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution, TextSubstitution
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare

def generate_launch_description():
    # 可通过参数覆盖 urg_node2 的参数文件与 auto_start
    params_file = LaunchConfiguration('params_file')
    auto_start = LaunchConfiguration('auto_start')

    declare_params = DeclareLaunchArgument(
        'params_file',
        default_value=PathJoinSubstitution([
            FindPackageShare('urg_node2'), 'config', 'params_ether.yaml'
        ]),
        description='Path to urg_node2 YAML params.'
    )

    declare_auto = DeclareLaunchArgument(
        'auto_start',
        default_value=TextSubstitution(text='true'),
        description='Auto-activate the lifecycle node.'
    )

    # (1) 发布静态 TF：base_link -> laser（x y z roll pitch yaw）
    static_tf = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_base_to_laser',
        arguments=['0', '0', '0', '0', '0', '0', 'base_link', 'laser'],
        output='screen'
    )

    # (2) 复用 urg_node2 官方 launch（更稳妥）
    urg_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([FindPackageShare('urg_node2'), 'launch', 'urg_node2.launch.py'])
        ]),
        launch_arguments={
            'params_file': params_file,
            'auto_start': auto_start,
        }.items()
    )

    return LaunchDescription([
        declare_params,
        declare_auto,
        static_tf,
        urg_launch,
    ])

