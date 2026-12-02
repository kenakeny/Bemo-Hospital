/*
 * bemo_slam.hpp — Idiomatic C++17 2D Environment Mapping & Correlative Scan-Matching SLAM
 *
 * Implements:
 *   1. Log-odds 2D occupancy grid mapping with Bresenham raycasting
 *   2. Coarse-to-fine 2D correlative scan matching (odometry drift correction)
 *   3. OccupancyGrid int8 export, binary obstacle thresholding, despeckle,
 *      circular obstacle inflation, and exploration metrics
 *
 * Designed for 1-to-1 algorithmic parity with robot_workshop/py_slam.py, with
 * an extern "C" C-ABI wrapper for seamless Python ctypes interoperability.
 */
#ifndef BEMO_SLAM_HPP
#define BEMO_SLAM_HPP

#include <cstddef>
#include <cstdint>
#include <utility>
#include <vector>

#ifdef _WIN32
  #ifdef BEMO_SLAM_BUILD_DLL
    #define BEMO_API __declspec(dllexport)
  #else
    #define BEMO_API __declspec(dllimport)
  #endif
#else
  #define BEMO_API __attribute__((visibility("default")))
#endif

namespace bemo
{

struct SlamConfig
{
  int32_t width{520};
  int32_t height{320};
  float resolution{0.05f};
  float origin_x{-3.0f};
  float origin_y{-8.5f};

  float l_occ{0.85f};
  float l_free{-0.40f};
  float l_min{-4.0f};
  float l_max{4.0f};
  float max_range{8.0f};
  float min_range{0.14f};
  float laser_x{0.30f};
  int32_t occupied_threshold{65};

  /* Coarse-to-fine correlative scan matcher parameters */
  float coarse_xy{0.20f};
  float coarse_step_xy{0.05f};
  float coarse_theta{0.12f};
  float coarse_step_theta{0.03f};
  float fine_xy{0.04f};
  float fine_step_xy{0.02f};
  float fine_theta{0.02f};
  float fine_step_theta{0.01f};
  float odom_xy_weight{15.0f};
  float odom_theta_weight{25.0f};
  int32_t scan_stride{2};

  /* Default configuration matching BEMO hospital map (5 cm resolution, laser_x = 0.30 m). */
  static SlamConfig make_default(
    int32_t w, int32_t h, float res, float ox, float oy) noexcept
  {
    SlamConfig c;
    c.width = w;
    c.height = h;
    c.resolution = res;
    c.origin_x = ox;
    c.origin_y = oy;
    return c;
  }
};

struct MapMetrics
{
  int32_t known_cells{0};
  int32_t free_cells{0};
  int32_t occupied_cells{0};
  float explored_area_m2{0.0f};
  float known_percent{0.0f};
};

struct StepResult
{
  float x{0.0f};
  float y{0.0f};
  float theta{0.0f};
  float match_score{0.0f};
  double match_ms{0.0};
  double map_ms{0.0};
};

class BEMO_API SlamEngine
{
public:
  explicit SlamEngine(const SlamConfig & cfg);

  void reset() noexcept;

  /* Coordinate transforms */
  std::pair<int32_t, int32_t> world_to_grid(float x, float y) const noexcept;
  std::pair<float, float> grid_to_world(int32_t row, int32_t col) const noexcept;

  /* Environment Mapping: integrate a 2D LiDAR scan via Bresenham raycasting */
  void integrate_scan(
    float pose_x,
    float pose_y,
    float pose_theta,
    const float * angles,
    const float * ranges,
    int32_t n_rays);

  /* SLAM: coarse-to-fine correlative scan matching around predicted pose */
  float match_scan(
    float pred_x,
    float pred_y,
    float pred_theta,
    const float * angles,
    const float * ranges,
    int32_t n_rays,
    float & out_x,
    float & out_y,
    float & out_theta) const;

  /* Combined online SLAM step: match (after first scan) + integrate */
  StepResult step(
    float pred_x,
    float pred_y,
    float pred_theta,
    const float * angles,
    const float * ranges,
    int32_t n_rays,
    bool do_match = true);

  /* Export occupancy grid [-1, 0..100] */
  void export_occupancy(int8_t * out_occ) const;
  std::vector<int8_t> export_occupancy() const;

  /* Direct read access to internal state */
  const SlamConfig & config() const noexcept { return cfg_; }
  const float * log_odds_data() const noexcept { return log_odds_.data(); }
  const std::vector<float> & log_odds() const noexcept { return log_odds_; }
  int32_t num_cells() const noexcept { return n_cells_; }
  int32_t scan_count() const noexcept { return scan_count_; }

private:
  int32_t world_to_col(float x) const noexcept;
  int32_t world_to_row(float y) const noexcept;

  void trace_ray(int32_t r0, int32_t c0, int32_t r1, int32_t c1, bool hit);

  float score_candidate(
    float cx,
    float cy,
    float ctheta,
    float pred_x,
    float pred_y,
    float pred_theta,
    const float * hit_x,
    const float * hit_y,
    int32_t n_hits) const noexcept;

  void search_window(
    float center_x,
    float center_y,
    float center_theta,
    float pred_x,
    float pred_y,
    float pred_theta,
    float half_xy,
    float step_xy,
    float half_theta,
    float step_theta,
    const float * hit_x,
    const float * hit_y,
    int32_t n_hits,
    float & best_x,
    float & best_y,
    float & best_theta,
    float & best_score) const noexcept;

  SlamConfig cfg_;
  std::vector<float> log_odds_;
  std::vector<uint8_t> seen_;
  int32_t n_cells_{0};
  int32_t scan_count_{0};
};

/* Grid post-processing and exploration metrics */
BEMO_API void to_binary(
  const int8_t * occ,
  int32_t width,
  int32_t height,
  int32_t occupied_threshold,
  bool unknown_is_obstacle,
  uint8_t * out_bin);

BEMO_API void despeckle(
  const uint8_t * in_bin,
  int32_t width,
  int32_t height,
  int32_t min_neighbors,
  uint8_t * out_bin);

BEMO_API void inflate(
  const uint8_t * in_bin,
  int32_t width,
  int32_t height,
  int32_t radius_cells,
  uint8_t * out_bin);

BEMO_API MapMetrics compute_metrics(
  const int8_t * occ,
  int32_t width,
  int32_t height,
  float resolution,
  int32_t occupied_threshold);

}  // namespace bemo

/* ============================================================================
 * C-ABI wrapper for Python ctypes & C interoperability
 * ============================================================================ */
extern "C" {

using BemoSlamConfig = bemo::SlamConfig;
using BemoMapMetrics = bemo::MapMetrics;
using BemoStepResult = bemo::StepResult;
using BemoSlam = bemo::SlamEngine;

BEMO_API BemoSlamConfig bemo_slam_default_config(
  int32_t width, int32_t height, float resolution, float origin_x, float origin_y);

BEMO_API BemoSlam * bemo_slam_create(const BemoSlamConfig * cfg);
BEMO_API void bemo_slam_destroy(BemoSlam * slam);
BEMO_API void bemo_slam_reset(BemoSlam * slam);

BEMO_API void bemo_world_to_grid(
  const BemoSlam * slam, float x, float y, int32_t * out_row, int32_t * out_col);
BEMO_API void bemo_grid_to_world(
  const BemoSlam * slam, int32_t row, int32_t col, float * out_x, float * out_y);

BEMO_API void bemo_slam_integrate_scan(
  BemoSlam * slam,
  float pose_x,
  float pose_y,
  float pose_theta,
  const float * angles,
  const float * ranges,
  int32_t n_rays);

BEMO_API float bemo_slam_match_scan(
  const BemoSlam * slam,
  float pred_x,
  float pred_y,
  float pred_theta,
  const float * angles,
  const float * ranges,
  int32_t n_rays,
  float * out_x,
  float * out_y,
  float * out_theta);

BEMO_API BemoStepResult bemo_slam_step(
  BemoSlam * slam,
  float pred_x,
  float pred_y,
  float pred_theta,
  const float * angles,
  const float * ranges,
  int32_t n_rays,
  int32_t do_match);

BEMO_API void bemo_slam_export_occupancy(const BemoSlam * slam, int8_t * out_occ);
BEMO_API void bemo_slam_to_binary(
  const int8_t * occ,
  int32_t width,
  int32_t height,
  int32_t occupied_threshold,
  int32_t unknown_is_obstacle,
  uint8_t * out_bin);
BEMO_API void bemo_slam_despeckle(
  const uint8_t * in_bin,
  int32_t width,
  int32_t height,
  int32_t min_neighbors,
  uint8_t * out_bin);
BEMO_API void bemo_slam_inflate(
  const uint8_t * in_bin,
  int32_t width,
  int32_t height,
  int32_t radius_cells,
  uint8_t * out_bin);
BEMO_API BemoMapMetrics bemo_slam_compute_metrics(
  const int8_t * occ,
  int32_t width,
  int32_t height,
  float resolution,
  int32_t occupied_threshold);

BEMO_API const float * bemo_slam_log_odds_ptr(const BemoSlam * slam);
BEMO_API int32_t bemo_slam_scan_count(const BemoSlam * slam);

}  // extern "C"

#endif  // BEMO_SLAM_HPP
