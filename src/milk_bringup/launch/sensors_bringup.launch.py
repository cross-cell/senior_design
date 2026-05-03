# launch/sensors_bringup.launch.py
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    GroupAction,
)
from launch.conditions import IfCondition
from launch.substitutions import (
    LaunchConfiguration,
    PathJoinSubstitution,
    TextSubstitution,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    # -------- 可覆盖参数 --------
    laser_params_file = LaunchConfiguration('laser_params_file')
    auto_start = LaunchConfiguration('auto_start')

    camera_enabled = LaunchConfiguration('camera_enabled')
    camera_frame = LaunchConfiguration('camera_frame')

    rviz_enabled = LaunchConfiguration('rviz_enabled')
    rviz_config = LaunchConfiguration('rviz_config')
    rgb_showimg_enabled = LaunchConfiguration('rgb_showimg_enabled')
    depth_showimg_enabled = LaunchConfiguration('depth_showimg_enabled')

    # -------- 参数声明 --------
    declare_laser_params = DeclareLaunchArgument(
        'laser_params_file',
        default_value=PathJoinSubstitution([
            FindPackageShare('urg_node2'), 'config', 'params_ether.yaml'
        ]),
        description='Path to urg_node2 YAML params.'
    )
    declare_auto = DeclareLaunchArgument(
        'auto_start',
        default_value=TextSubstitution(text='true'),
        description='Auto-activate the lifecycle node of urg_node2.'
    )

    declare_camera_enabled = DeclareLaunchArgument(
        'camera_enabled',
        default_value=TextSubstitution(text='true'),
        description='Whether to start the Kinect camera node.'
    )
    declare_camera_frame = DeclareLaunchArgument(
        'camera_frame',
        default_value=TextSubstitution(text='camera_link'),
        description='TF frame_id for camera messages.'
    )

    declare_rviz_enabled = DeclareLaunchArgument(
        'rviz_enabled',
        default_value=TextSubstitution(text='false'),
        description='Start RViz2 with a predefined config.'
    )
    declare_rviz_config = DeclareLaunchArgument(
        'rviz_config',
        default_value=PathJoinSubstitution([
            FindPackageShare('kinect_ros2'), 'rviz', 'pointcloud.rviz'
        ]),
        description='Absolute path to RViz config file.'
    )

    declare_rgb_showimg = DeclareLaunchArgument(
        'rgb_showimg_enabled',
        default_value=TextSubstitution(text='false'),
        description='Open image_tools/showimage window for RGB image.'
    )
    declare_depth_showimg = DeclareLaunchArgument(
        'depth_showimg_enabled',
        default_value=TextSubstitution(text='false'),
        description='Open image_tools/showimage window for Depth image.'
    )

    # -------- 静态 TF（按实物再改位姿）--------
    static_base_to_laser = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_base_to_laser',
        arguments=['0', '0', '0', '0', '0', '0', 'base_link', 'laser'],
        output='screen'
    )
    static_base_to_camera = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_base_to_camera',
        arguments=['0', '0', '0', '0', '0', '0', 'base_link', camera_frame],
        output='screen',
        condition=IfCondition(camera_enabled)
    )

    static_base_to_kinect_depth = Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_base_to_kinect_depth',
        arguments=['0', '0', '0', '0', '0', '0', 'base_link', 'kinect_depth'],
        output='screen',
        condition=IfCondition(camera_enabled)
    )

    # -------- 雷达：复用 urg_node2 官方 launch --------
    urg_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([FindPackageShare('urg_node2'), 'launch', 'urg_node2.launch.py'])
        ]),
        launch_arguments={
            'params_file': laser_params_file,
            'auto_start': auto_start,
        }.items()
    )

    # -------- 相机 + 可视化（可选）--------
    camera_group = GroupAction([
        Node(
            package='kinect_ros2',
            executable='kinect_ros2_node',
            name='kinect_ros2',
            namespace='kinect',
            output='screen',
            parameters=[{'frame_id': camera_frame}],
        ),
        Node(
            package='rviz2',
            executable='rviz2',
            name='rviz2',
            output='screen',
            arguments=['-d', rviz_config],
            condition=IfCondition(rviz_enabled)
        ),
        Node(
            package='image_tools',
            executable='showimage',
            name='rgb_showimage',
            parameters=[{'window_name': 'RGB'}],
            remappings=[('image', '/kinect/image_raw')],
            condition=IfCondition(rgb_showimg_enabled)
        ),
        Node(
            package='image_tools',
            executable='showimage',
            name='depth_showimage',
            parameters=[{'window_name': 'Depth'}],
            remappings=[('image', '/kinect/depth/image_raw')],
            condition=IfCondition(depth_showimg_enabled)
        ),
    ], condition=IfCondition(camera_enabled))

    # -------- 汇总 --------
    return LaunchDescription([
        declare_laser_params,
        declare_auto,
        declare_camera_enabled,
        declare_camera_frame,
        declare_rviz_enabled,
        declare_rviz_config,
        declare_rgb_showimg,
        declare_depth_showimg,
        static_base_to_kinect_depth, 
        static_base_to_laser,
        static_base_to_camera,
        urg_launch,
        camera_group,
    ])

