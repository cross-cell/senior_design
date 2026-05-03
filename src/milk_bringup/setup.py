from setuptools import find_packages, setup
from glob import glob
import os

package_name = 'milk_bringup'

setup(
    name=package_name,
    version='0.0.1',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # 安装 launch 目录下的所有 .launch.py
        (os.path.join('share', package_name, 'launch'), glob('launch/*.launch.py')),
        # 安装传感器配置文件
        (os.path.join('share', package_name, 'config'), glob('config/*.yaml')),
        # 安装 robot_localization 配置文件
        (os.path.join('share', package_name, 'config', 'robot_localization'), 
         glob('config/robot_localization/*.yaml')),
        # 安装 Nav2 配置文件
        (os.path.join('share', package_name, 'config', 'nav2'), 
         glob('config/nav2/*.yaml')),
        # 安装 SLAM 配置文件
        (os.path.join('share', package_name, 'config', 'slam'), 
         glob('config/slam/*.yaml')),
        # 如果将来你放 rviz 配置，也一并安装（可选）
        (os.path.join('share', package_name, 'rviz'), glob('rviz/*.rviz')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='nuc10',
    maintainer_email='nuc10@todo.todo',
    description='Bringup with static TF and urg_node2',
    license='Apache-2.0',
    tests_require=['pytest'],
    entry_points={
        'console_scripts': [
            'gamepad_simulator.py=milk_bringup.gamepad_simulator:main',
            'direct_motion_commander.py=milk_bringup.direct_motion_commander:main',
            'indoor_waypoint_nav = milk_bringup.indoor_waypoint_nav:main',
            'scan_front_filter = milk_bringup.scan_front_filter:main',
        ]
    },
)
