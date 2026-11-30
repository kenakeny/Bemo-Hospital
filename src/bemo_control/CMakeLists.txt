cmake_minimum_required(VERSION 3.8)
project(bemo_control)

find_package(ament_cmake REQUIRED)

install(DIRECTORY urdf config launch worlds maps rviz models DESTINATION share/${PROJECT_NAME})

ament_package()
