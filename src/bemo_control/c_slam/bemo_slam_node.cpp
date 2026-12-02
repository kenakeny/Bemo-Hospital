/*
 * bemo_slam_node.cpp — ROS 2 Jazzy (rclcpp) Live SLAM & Environment Mapping Node
 *
 * Wraps the Pure C11 correlative scan-matching SLAM & log-odds occupancy mapping
 * engine (bemo_slam.h) for real-time online mapping in Gazebo / hardware.
 */

#include <chrono>
#include <cmath>
#include <cstdint>
#include <deque>
#include <functional>
#include <memory>
#include <mutex>
#include <stdexcept>
#include <string>
#include <vector>

#include <geometry_msgs/msg/transform_stamped.hpp>
#include <nav_msgs/msg/occupancy_grid.hpp>
#include <nav_msgs/msg/odometry.hpp>
#include <rclcpp/rclcpp.hpp>
#include <sensor_msgs/msg/laser_scan.hpp>
#include <tf2_ros/transform_broadcaster.h>

#include "bemo_slam.h"

namespace
{

constexpr double kPi = 3.14159265358979323846;
constexpr std::size_t kTimingWindow = 50;

double wrap_angle(double a)
{
  while (a > kPi) {
    a -= 2.0 * kPi;
  }
  while (a < -kPi) {
    a += 2.0 * kPi;
  }
  return a;
}

double yaw_from_quaternion(double x, double y, double z, double w)
{
  return std::atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z));
}

}  // namespace

class BemoSlamNode : public rclcpp::Node
{
public:
  BemoSlamNode()
  : rclcpp::Node("bemo_c_slam")
  {
    const int64_t width_param = this->declare_parameter<int64_t>("width", 520);
    const int64_t height_param = this->declare_parameter<int64_t>("height", 320);
    const double resolution_param = this->declare_parameter<double>("resolution", 0.05);
    const double origin_x_param = this->declare_parameter<double>("origin_x", -3.0);
    const double origin_y_param = this->declare_parameter<double>("origin_y", -8.5);
    map_frame_ = this->declare_parameter<std::string>("map_frame", "map");
    odom_frame_ = this->declare_parameter<std::string>("odom_frame", "odom");
    publish_period_s_ = this->declare_parameter<double>("publish_period_s", 1.0);
    do_match_ = this->declare_parameter<bool>("do_match", true);

    if (width_param <= 0 || height_param <= 0) {
      throw std::invalid_argument("Map width and height must be positive integers");
    }
    if (resolution_param <= 0.0) {
      throw std::invalid_argument("Map resolution must be positive");
    }
    if (publish_period_s_ <= 0.0) {
      throw std::invalid_argument("publish_period_s must be positive");
    }

    cfg_ = bemo_slam_default_config(
      static_cast<int32_t>(width_param),
      static_cast<int32_t>(height_param),
      static_cast<float>(resolution_param),
      static_cast<float>(origin_x_param),
      static_cast<float>(origin_y_param));

    slam_ = bemo_slam_create(&cfg_);
    if (!slam_) {
      throw std::runtime_error("Failed to allocate BemoSlam engine");
    }

    // Pre-size static OccupancyGrid metadata and buffer
    map_msg_.header.frame_id = map_frame_;
    map_msg_.info.resolution = cfg_.resolution;
    map_msg_.info.width = static_cast<uint32_t>(cfg_.width);
    map_msg_.info.height = static_cast<uint32_t>(cfg_.height);
    map_msg_.info.origin.position.x = static_cast<double>(cfg_.origin_x);
    map_msg_.info.origin.position.y = static_cast<double>(cfg_.origin_y);
    map_msg_.info.origin.position.z = 0.0;
    map_msg_.info.origin.orientation.x = 0.0;
    map_msg_.info.origin.orientation.y = 0.0;
    map_msg_.info.origin.orientation.z = 0.0;
    map_msg_.info.origin.orientation.w = 1.0;
    map_msg_.data.assign(
      static_cast<std::size_t>(cfg_.width) * static_cast<std::size_t>(cfg_.height),
      static_cast<int8_t>(-1));

    tf_broadcaster_ = std::make_unique<tf2_ros::TransformBroadcaster>(*this);

    auto map_qos = rclcpp::QoS(rclcpp::KeepLast(1)).transient_local().reliable();
    map_pub_ = this->create_publisher<nav_msgs::msg::OccupancyGrid>("/map", map_qos);

    odom_sub_ = this->create_subscription<nav_msgs::msg::Odometry>(
      "/odom",
      rclcpp::QoS(20),
      std::bind(&BemoSlamNode::odom_callback, this, std::placeholders::_1));

    scan_sub_ = this->create_subscription<sensor_msgs::msg::LaserScan>(
      "/scan",
      rclcpp::SensorDataQoS(),
      std::bind(&BemoSlamNode::scan_callback, this, std::placeholders::_1));

    map_timer_ = rclcpp::create_timer(
      this,
      this->get_clock(),
      rclcpp::Duration::from_seconds(publish_period_s_),
      std::bind(&BemoSlamNode::publish_map, this));

    RCLCPP_INFO(
      this->get_logger(),
      "bemo_c_slam ready (%dx%d @ %.3f m, origin=(%.2f, %.2f), do_match=%s, frames=%s->%s)",
      cfg_.width,
      cfg_.height,
      cfg_.resolution,
      cfg_.origin_x,
      cfg_.origin_y,
      do_match_ ? "true" : "false",
      map_frame_.c_str(),
      odom_frame_.c_str());
  }

  ~BemoSlamNode() override
  {
    if (slam_) {
      bemo_slam_destroy(slam_);
      slam_ = nullptr;
    }
  }

private:
  void odom_callback(const nav_msgs::msg::Odometry::SharedPtr msg)
  {
    const double ox = msg->pose.pose.position.x;
    const double oy = msg->pose.pose.position.y;
    const auto & q = msg->pose.pose.orientation;
    const double otheta = yaw_from_quaternion(q.x, q.y, q.z, q.w);

    std::lock_guard<std::mutex> lock(mtx_);
    if (!has_odom_) {
      odom_x_ = ox;
      odom_y_ = oy;
      odom_theta_ = otheta;
      est_x_ = ox;
      est_y_ = oy;
      est_theta_ = otheta;
      pred_x_ = ox;
      pred_y_ = oy;
      pred_theta_ = otheta;
      has_odom_ = true;
      return;
    }

    // Incremental odometry displacement in robot body frame
    const double wx = ox - odom_x_;
    const double wy = oy - odom_y_;
    const double c = std::cos(odom_theta_);
    const double s = std::sin(odom_theta_);
    const double dx_body = c * wx + s * wy;
    const double dy_body = -s * wx + c * wy;
    const double dtheta = wrap_angle(otheta - odom_theta_);

    // Propagate predicted pose in map frame using body-frame delta
    const double cp = std::cos(pred_theta_);
    const double sp = std::sin(pred_theta_);
    pred_x_ += cp * dx_body - sp * dy_body;
    pred_y_ += sp * dx_body + cp * dy_body;
    pred_theta_ = wrap_angle(pred_theta_ + dtheta);

    odom_x_ = ox;
    odom_y_ = oy;
    odom_theta_ = otheta;
  }

  void scan_callback(const sensor_msgs::msg::LaserScan::SharedPtr msg)
  {
    const int32_t n_rays = static_cast<int32_t>(msg->ranges.size());
    if (n_rays <= 0) {
      return;
    }

    geometry_msgs::msg::TransformStamped tf_msg;
    {
      std::lock_guard<std::mutex> lock(mtx_);
      if (!has_odom_ || !slam_) {
        return;
      }

      if (static_cast<int32_t>(angles_.size()) != n_rays) {
        angles_.resize(static_cast<std::size_t>(n_rays));
      }
      for (int32_t i = 0; i < n_rays; ++i) {
        angles_[static_cast<std::size_t>(i)] =
          msg->angle_min + static_cast<float>(i) * msg->angle_increment;
      }

      const BemoStepResult res = bemo_slam_step(
        slam_,
        static_cast<float>(pred_x_),
        static_cast<float>(pred_y_),
        static_cast<float>(pred_theta_),
        angles_.data(),
        msg->ranges.data(),
        n_rays,
        do_match_ ? 1 : 0);

      est_x_ = static_cast<double>(res.x);
      est_y_ = static_cast<double>(res.y);
      est_theta_ = wrap_angle(static_cast<double>(res.theta));

      // Anchor dead-reckoning predictor to latest scan-matched pose
      pred_x_ = est_x_;
      pred_y_ = est_y_;
      pred_theta_ = est_theta_;

      // Record rolling timing stats
      if (match_ms_window_.size() >= kTimingWindow) {
        match_ms_sum_ -= match_ms_window_.front();
        match_ms_window_.pop_front();
        map_ms_sum_ -= map_ms_window_.front();
        map_ms_window_.pop_front();
      }
      match_ms_window_.push_back(res.match_ms);
      match_ms_sum_ += res.match_ms;
      map_ms_window_.push_back(res.map_ms);
      map_ms_sum_ += res.map_ms;

      // Compute map -> odom correction: T_map_odom = T_map_base * T_odom_base^{-1}
      const double theta_mo = wrap_angle(est_theta_ - odom_theta_);
      const double c_mo = std::cos(theta_mo);
      const double s_mo = std::sin(theta_mo);
      const double tx = est_x_ - (c_mo * odom_x_ - s_mo * odom_y_);
      const double ty = est_y_ - (s_mo * odom_x_ + c_mo * odom_y_);

      if (msg->header.stamp.sec == 0 && msg->header.stamp.nanosec == 0) {
        tf_msg.header.stamp = this->now();
      } else {
        tf_msg.header.stamp = msg->header.stamp;
      }
      tf_msg.header.frame_id = map_frame_;
      tf_msg.child_frame_id = odom_frame_;
      tf_msg.transform.translation.x = tx;
      tf_msg.transform.translation.y = ty;
      tf_msg.transform.translation.z = 0.0;
      tf_msg.transform.rotation.x = 0.0;
      tf_msg.transform.rotation.y = 0.0;
      tf_msg.transform.rotation.z = std::sin(0.5 * theta_mo);
      tf_msg.transform.rotation.w = std::cos(0.5 * theta_mo);
    }

    tf_broadcaster_->sendTransform(tf_msg);
  }

  void publish_map()
  {
    int32_t scans = 0;
    double avg_match_ms = 0.0;
    double avg_map_ms = 0.0;
    double pose_x = 0.0;
    double pose_y = 0.0;
    double pose_th = 0.0;

    {
      std::lock_guard<std::mutex> lock(mtx_);
      if (!slam_) {
        return;
      }
      const auto stamp = this->now();
      map_msg_.header.stamp = stamp;
      map_msg_.info.map_load_time = stamp;
      bemo_slam_export_occupancy(slam_, map_msg_.data.data());
      map_pub_->publish(map_msg_);

      scans = bemo_slam_scan_count(slam_);
      if (!match_ms_window_.empty()) {
        const double inv_n = 1.0 / static_cast<double>(match_ms_window_.size());
        avg_match_ms = match_ms_sum_ * inv_n;
        avg_map_ms = map_ms_sum_ * inv_n;
      }
      pose_x = est_x_;
      pose_y = est_y_;
      pose_th = est_theta_;
    }

    if (scans > last_logged_scans_) {
      last_logged_scans_ = scans;
      const double avg_total_ms = avg_match_ms + avg_map_ms;
      const double throughput_hz = (avg_total_ms > 1e-6) ? (1000.0 / avg_total_ms) : 0.0;
      RCLCPP_INFO(
        this->get_logger(),
        "scans=%d pose=(%.2f, %.2f, %.2f rad) | C engine rolling avg: match=%.3f ms + map=%.3f ms = %.3f ms/scan (%.1f Hz)",
        scans,
        pose_x,
        pose_y,
        pose_th,
        avg_match_ms,
        avg_map_ms,
        avg_total_ms,
        throughput_hz);
    }
  }

  BemoSlamConfig cfg_{};
  BemoSlam * slam_{nullptr};

  std::string map_frame_;
  std::string odom_frame_;
  double publish_period_s_{1.0};
  bool do_match_{true};

  std::mutex mtx_;
  bool has_odom_{false};
  double odom_x_{0.0};
  double odom_y_{0.0};
  double odom_theta_{0.0};
  double est_x_{0.0};
  double est_y_{0.0};
  double est_theta_{0.0};
  double pred_x_{0.0};
  double pred_y_{0.0};
  double pred_theta_{0.0};

  std::vector<float> angles_;
  std::deque<double> match_ms_window_;
  std::deque<double> map_ms_window_;
  double match_ms_sum_{0.0};
  double map_ms_sum_{0.0};
  int32_t last_logged_scans_{0};

  nav_msgs::msg::OccupancyGrid map_msg_;
  std::unique_ptr<tf2_ros::TransformBroadcaster> tf_broadcaster_;
  rclcpp::Publisher<nav_msgs::msg::OccupancyGrid>::SharedPtr map_pub_;
  rclcpp::Subscription<nav_msgs::msg::Odometry>::SharedPtr odom_sub_;
  rclcpp::Subscription<sensor_msgs::msg::LaserScan>::SharedPtr scan_sub_;
  rclcpp::TimerBase::SharedPtr map_timer_;
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  try {
    auto node = std::make_shared<BemoSlamNode>();
    rclcpp::spin(node);
  } catch (const std::exception & e) {
    RCLCPP_FATAL(rclcpp::get_logger("bemo_c_slam"), "Fatal error: %s", e.what());
    rclcpp::shutdown();
    return 1;
  }
  rclcpp::shutdown();
  return 0;
}
