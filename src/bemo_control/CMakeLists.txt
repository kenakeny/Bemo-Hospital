cmake_minimum_required(VERSION 3.8)
project(bemo_control LANGUAGES C CXX)

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(sensor_msgs REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(tf2_ros REQUIRED)

# Pure C11 Environment Mapping & Correlative Scan-Matching SLAM (Bonus)
add_library(bemo_slam SHARED c_slam/bemo_slam.c)
target_include_directories(bemo_slam PUBLIC c_slam)
set_target_properties(bemo_slam PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED ON)
if(NOT MSVC)
  target_compile_options(bemo_slam PRIVATE -O3 -Wall -Wextra)
  target_link_libraries(bemo_slam m)
endif()

add_executable(bemo_slam_cli c_slam/bemo_slam_cli.c)
target_link_libraries(bemo_slam_cli bemo_slam)
set_target_properties(bemo_slam_cli PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED ON)
if(NOT MSVC)
  target_compile_options(bemo_slam_cli PRIVATE -O3 -Wall -Wextra)
  target_link_libraries(bemo_slam_cli m)
endif()

add_executable(bemo_slam_node c_slam/bemo_slam_node.cpp)
target_link_libraries(bemo_slam_node bemo_slam)
ament_target_dependencies(bemo_slam_node
  rclcpp
  sensor_msgs
  nav_msgs
  geometry_msgs
  tf2_ros
)
set_target_properties(bemo_slam_node PROPERTIES CXX_STANDARD 17 CXX_STANDARD_REQUIRED ON)
if(NOT MSVC)
  target_compile_options(bemo_slam_node PRIVATE -O3 -Wall -Wextra)
endif()

install(TARGETS bemo_slam
  LIBRARY DESTINATION lib
  ARCHIVE DESTINATION lib
  RUNTIME DESTINATION bin
)
install(TARGETS bemo_slam_cli bemo_slam_node
  RUNTIME DESTINATION lib/${PROJECT_NAME}
)
install(DIRECTORY c_slam DESTINATION share/${PROJECT_NAME})
install(DIRECTORY urdf config launch worlds maps rviz models DESTINATION share/${PROJECT_NAME})

ament_package()
