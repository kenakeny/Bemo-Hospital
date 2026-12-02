/*
 * bemo_slam_cli.c — Standalone pure-C driver for benchmarking BEMO Mapping & SLAM
 * with zero Python / ctypes overhead.
 *
 * Binary trace format (little-endian):
 *   Header: int32 width, int32 height, float resolution, float origin_x, float origin_y,
 *           int32 n_steps, int32 n_rays
 *   Angles: float[n_rays]
 *   Steps:  for each step: float odom_dx, float odom_dy, float odom_dtheta, float[n_rays] ranges
 *           (step 0 carries initial pose x0, y0, theta0 instead of delta)
 */
#include "bemo_slam.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
  #define WIN32_LEAN_AND_MEAN
  #include <windows.h>
  static double wall_ms(void) {
      LARGE_INTEGER freq, t;
      QueryPerformanceFrequency(&freq);
      QueryPerformanceCounter(&t);
      return (double)t.QuadPart * 1000.0 / (double)freq.QuadPart;
  }
#else
  #include <time.h>
  static double wall_ms(void) {
      struct timespec ts;
      clock_gettime(CLOCK_MONOTONIC, &ts);
      return (double)ts.tv_sec * 1000.0 + (double)ts.tv_nsec * 1e-6;
  }
#endif

static int read_exact(FILE *f, void *buf, size_t nbytes) {
    return fread(buf, 1, nbytes, f) == nbytes;
}

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "Usage: %s <trace.bin> [inflate_radius_cells]\n", argv[0]);
        return 1;
    }
    const char *trace_path = argv[1];
    int32_t inflate_r = (argc >= 3) ? atoi(argv[2]) : 7;

    FILE *f = fopen(trace_path, "rb");
    if (!f) {
        fprintf(stderr, "Failed to open %s\n", trace_path);
        return 1;
    }

    int32_t width = 0, height = 0, n_steps = 0, n_rays = 0;
    float resolution = 0.0f, origin_x = 0.0f, origin_y = 0.0f;
    if (!read_exact(f, &width, 4) || !read_exact(f, &height, 4) ||
        !read_exact(f, &resolution, 4) || !read_exact(f, &origin_x, 4) ||
        !read_exact(f, &origin_y, 4) || !read_exact(f, &n_steps, 4) ||
        !read_exact(f, &n_rays, 4)) {
        fprintf(stderr, "Malformed trace header\n");
        fclose(f);
        return 1;
    }

    float *angles = (float *)malloc((size_t)n_rays * sizeof(float));
    float *odom_in = (float *)malloc((size_t)n_steps * 3 * sizeof(float));
    float *ranges_all = (float *)malloc((size_t)n_steps * (size_t)n_rays * sizeof(float));
    if (!angles || !odom_in || !ranges_all) {
        fprintf(stderr, "Allocation failure\n");
        fclose(f);
        return 1;
    }
    if (!read_exact(f, angles, (size_t)n_rays * sizeof(float))) {
        fprintf(stderr, "Failed to read angles\n");
        fclose(f);
        return 1;
    }
    for (int32_t k = 0; k < n_steps; ++k) {
        if (!read_exact(f, &odom_in[k * 3], 3 * sizeof(float)) ||
            !read_exact(f, &ranges_all[(size_t)k * (size_t)n_rays], (size_t)n_rays * sizeof(float))) {
            fprintf(stderr, "Failed to read step %d\n", k);
            fclose(f);
            return 1;
        }
    }
    fclose(f);

    BemoSlamConfig cfg = bemo_slam_default_config(width, height, resolution, origin_x, origin_y);
    BemoSlam *slam = bemo_slam_create(&cfg);
    int32_t n_cells = width * height;
    int8_t *occ = (int8_t *)malloc((size_t)n_cells);
    uint8_t *bin = (uint8_t *)malloc((size_t)n_cells);
    uint8_t *desp = (uint8_t *)malloc((size_t)n_cells);
    uint8_t *infl = (uint8_t *)malloc((size_t)n_cells);

    double t_start = wall_ms();
    double sum_match_ms = 0.0, sum_map_ms = 0.0;
    float est_x = odom_in[0], est_y = odom_in[1], est_th = odom_in[2];

    for (int32_t k = 0; k < n_steps; ++k) {
        float px, py, pth;
        if (k == 0) {
            px = est_x;
            py = est_y;
            pth = est_th;
        } else {
            float dx = odom_in[k * 3 + 0];
            float dy = odom_in[k * 3 + 1];
            float dth = odom_in[k * 3 + 2];
            float c = cosf(est_th), s = sinf(est_th);
            px = est_x + dx * c - dy * s;
            py = est_y + dx * s + dy * c;
            pth = est_th + dth;
        }
        BemoStepResult r = bemo_slam_step(
            slam, px, py, pth, angles, &ranges_all[(size_t)k * (size_t)n_rays], n_rays, 1);
        est_x = r.x;
        est_y = r.y;
        est_th = r.theta;
        sum_match_ms += r.match_ms;
        sum_map_ms += r.map_ms;
    }

    double t_post0 = wall_ms();
    bemo_slam_export_occupancy(slam, occ);
    bemo_slam_to_binary(occ, width, height, cfg.occupied_threshold, 1, bin);
    bemo_slam_despeckle(bin, width, height, 2, desp);
    bemo_slam_inflate(desp, width, height, inflate_r, infl);
    BemoMapMetrics met = bemo_slam_compute_metrics(occ, width, height, resolution, cfg.occupied_threshold);
    double post_ms = wall_ms() - t_post0;
    double total_ms = wall_ms() - t_start;

    printf(
        "{\"steps\": %d, \"total_ms\": %.3f, \"match_ms\": %.3f, \"map_ms\": %.3f, "
        "\"post_ms\": %.3f, \"ms_per_scan\": %.4f, \"hz\": %.2f, "
        "\"final_x\": %.4f, \"final_y\": %.4f, \"final_theta\": %.4f, "
        "\"known_cells\": %d, \"free_cells\": %d, \"occupied_cells\": %d, "
        "\"explored_area_m2\": %.3f, \"known_percent\": %.2f}\n",
        n_steps, total_ms, sum_match_ms, sum_map_ms, post_ms,
        total_ms / (double)n_steps, (double)n_steps * 1000.0 / total_ms,
        est_x, est_y, est_th,
        met.known_cells, met.free_cells, met.occupied_cells,
        met.explored_area_m2, met.known_percent);

    free(occ);
    free(bin);
    free(desp);
    free(infl);
    bemo_slam_destroy(slam);
    free(angles);
    free(odom_in);
    free(ranges_all);
    return 0;
}
