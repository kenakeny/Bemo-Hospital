from glob import glob

from setuptools import find_packages, setup

package_name = "hospital_obstacles"

setup(
    name=package_name,
    version="0.2.0",
    packages=find_packages(exclude=["test"]),
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/launch", glob("launch/*.py")),
        ("share/" + package_name + "/config", glob("config/*.yaml")),
        ("share/" + package_name + "/models", glob("models/*.sdf")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="student",
    maintainer_email="student@example.com",
    description="Moving people for the hospital Gazebo world",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            "obstacle_mover = hospital_obstacles.obstacle_mover:main",
        ],
    },
)
