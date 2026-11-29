from glob import glob

from setuptools import find_packages, setup

package_name = 'robot_workshop'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='ros',
    maintainer_email='ros@todo.todo',
    description='TODO: Package description',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': ['drive_distance = robot_workshop.drive_distance:main',
            'hospital_nav = robot_workshop.hospital_nav:main',
            'delivery_manager = robot_workshop.delivery_manager:main',
            'submit_task = robot_workshop.submit_task:main',
            'slam_metrics = robot_workshop.slam_metrics:main',
            'scenario_runner = robot_workshop.scenario_runner:main',
            'fleet_node = robot_workshop.fleet_node:main',
        ],
    },
)
