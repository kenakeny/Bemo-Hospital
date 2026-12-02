/*
 * bemo_slam.h — Pure C11 2D Environment Mapping & Correlative Scan-Matching SLAM
 *
 * Implements:
 *   1. Log-odds 2D occupancy grid mapping with Bresenham raycasting
 *   2. Coarse-to-fine 2D correlative scan matching (odometry drift correction)
 *   3. OccupancyGrid int8 export, binary obstacle thresholding, despeckle,
 *      circular obstacle inflation, and exploration metrics
 *
 * Designed for 1-to-1 algorithmic parity with robot_workshop/py_slam.py.
 */
#ifndef BEMO_SLAM_H
#define BEMO_SLAM_H

#include <stddef.h>
#include <stdint.h>

#ifdef _WIN32
  #ifdef BEMO_SLAM_BUILD_DLL
    #define BEMO_API __declspec(dllexport)
  #else
    #define BEMO_API __declspec(dllimport)
  #endif
#else
  #define BEMO_API __attribute__((visibility("default")))
#endif

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    int32_t width;
    int32_t height;
    float resolution;
    float origin_x;
    float origin_y;

    float l_occ;
    float l_free;
    float l_min;
    float l_max;
    float max_range;
    float min_range;
    float laser_x;
    int32_t occupied_threshold;

    /* Coarse-to-fine correlative scan matcher parameters */
    float coarse_xy;
    float coarse_step_xy;
    float coarse_theta;
    float coarse_step_theta;
    float fine_xy;
    float fine_step_xy;
    float fine_theta;
    float fine_step_theta;
    float odom_xy_weight;
    float odom_theta_weight;
    int32_t scan_stride;
} BemoSlamConfig;

typedef struct {
    int32_t known_cells;
    int32_t free_cells;
    int32_t occupied_cells;
    float explored_area_m2;
    float known_percent;
} BemoMapMetrics;

typedef struct {
    float x;
    float y;
    float theta;
    float match_score;
    double match_ms;
    double map_ms;
} BemoStepResult;

typedef struct BemoSlam BemoSlam;

/* Default configuration matching BEMO hospital map (5 cm resolution, laser_x = 0.30 m). */
BEMO_API BemoSlamConfig bemo_slam_default_config(
    int32_t width, int32_t height, float resolution, float origin_x, float origin_y);

/* Lifecycle */
BEMO_API BemoSlam *bemo_slam_create(const BemoSlamConfig *cfg);
BEMO_API void bemo_slam_destroy(BemoSlam *slam);
BEMO_API void bemo_slam_reset(BemoSlam *slam);

/* Coordinate transforms */
BEMO_API void bemo_world_to_grid(
    const BemoSlam *slam, float x, float y, int32_t *out_row, int32_t *out_col);
BEMO_API void bemo_grid_to_world(
    const BemoSlam *slam, int32_t row, int32_t col, float *out_x, float *out_y);

/* Environment Mapping: integrate a 2D LiDAR scan via Bresenham raycasting */
BEMO_API void bemo_slam_integrate_scan(
    BemoSlam *slam,
    float pose_x,
    float pose_y,
    float pose_theta,
    const float *angles,
    const float *ranges,
    int32_t n_rays);

/* SLAM: coarse-to-fine correlative scan matching around predicted pose */
BEMO_API float bemo_slam_match_scan(
    const BemoSlam *slam,
    float pred_x,
    float pred_y,
    float pred_theta,
    const float *angles,
    const float *ranges,
    int32_t n_rays,
    float *out_x,
    float *out_y,
    float *out_theta);

/* Combined online SLAM step: match (after first scan) + integrate */
BEMO_API BemoStepResult bemo_slam_step(
    BemoSlam *slam,
    float pred_x,
    float pred_y,
    float pred_theta,
    const float *angles,
    const float *ranges,
    int32_t n_rays,
    int32_t do_match);

/* Export & grid post-processing */
BEMO_API void bemo_slam_export_occupancy(const BemoSlam *slam, int8_t *out_occ);
BEMO_API void bemo_slam_to_binary(
    const int8_t *occ, int32_t width, int32_t height,
    int32_t occupied_threshold, int32_t unknown_is_obstacle, uint8_t *out_bin);
BEMO_API void bemo_slam_despeckle(
    const uint8_t *in_bin, int32_t width, int32_t height,
    int32_t min_neighbors, uint8_t *out_bin);
BEMO_API void bemo_slam_inflate(
    const uint8_t *in_bin, int32_t width, int32_t height,
    int32_t radius_cells, uint8_t *out_bin);
BEMO_API BemoMapMetrics bemo_slam_compute_metrics(
    const int8_t *occ, int32_t width, int32_t height,
    float resolution, int32_t occupied_threshold);

/* Direct read access to internal buffers for parity tests / zero-copy inspection */
BEMO_API const float *bemo_slam_log_odds_ptr(const BemoSlam *slam);
BEMO_API int32_t bemo_slam_scan_count(const BemoSlam *slam);

#ifdef __cplusplus
}
#endif

#endif /* BEMO_SLAM_H */
