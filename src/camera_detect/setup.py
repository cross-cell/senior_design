from setuptools import find_packages, setup

package_name = 'camera_detect'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    package_data={
        package_name: ['weights/*.pt'],
    },
    include_package_data=True,
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='yi',
    maintainer_email='yi@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'run_yolo = camera_detect.yolo_node:main',
            'run_yolo2 = camera_detect.yolo_node2:main',
            'run_yolo_nav2 = camera_detect.yolo_nav2:main',
        ],
    },
)