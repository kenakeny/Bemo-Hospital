/*
 * bemo_slam_cli.cpp — Standalone C++17 driver for benchmarking BEMO Mapping & SLAM
 * with zero Python / ctypes overhead.
 *
 * Binary trace format (little-endian):
 *   Header: int32 width, int32 height, float resolution, float origin_x, float origin_y,
 *           int32 n_steps, int32 n_rays
 *   Angles: float[n_rays]
 *   Steps:  for each step: float odom_dx, float odom_dy, float odom_dtheta, float[n_rays] ranges
 *           (step 0 carries initial pose x0, y0, theta0 instead of delta)
 */
#include "bemo_slam.hpp"

#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <vector>

namespace
{

using Clock = std::chrono::steady_clock;

template<typename T>
bool read_exact(std::ifstream & f, T * buf, std::size_t count)
{
  const auto nbytes = static_cast<std::streamsize>(count * sizeof(T));
  f.read(reinterpret_cast<char *>(buf), nbytes);
  return f.gcount() == nbytes;
}

double elapsed_ms(Clock::time_point start, Clock::time_point end) noexcept
{
  return std::chrono::duration<double, std::milli>(end - start).count();
}

}  // namespace

int main(int argc, char ** argv)
{
  if (argc < 2) {
    std::cerr << "Usage: " << argv[0] << " <trace.bin> [inflate_radius_cells]\n";
    return 1;
  }
  const char * trace_path = argv[1];
  const int32_t inflate_r = (argc >= 3) ? std::atoi(argv[2]) : 7;

  std::ifstream f(trace_path, std::ios::binary);
  if (!f.is_open()) {
    std::cerr << "Failed to open " << trace_path << "\n";
    return 1;
  }

  int32_t width = 0;
  int32_t height = 0;
  int32_t n_steps = 0;
  int32_t n_rays = 0;
  float resolution = 0.0f;
  float origin_x = 0.0f;
  float origin_y = 0.0f;

  if (!read_exact(f, &width, 1) || !read_exact(f, &height, 1) ||
    !read_exact(f, &resolution, 1) || !read_exact(f, &origin_x, 1) ||
    !read_exact(f, &origin_y, 1) || !read_exact(f, &n_steps, 1) ||
    !read_exact(f, &n_rays, 1))
  {
    std::cerr << "Malformed trace header\n";
    return 1;
  }

  if (width <= 0 || height <= 0 || n_steps <= 0 || n_rays <= 0 || resolution <= 0.0f) {
    std::cerr << "Invalid trace dimensions\n";
    return 1;
  }

  std::vector<float> angles(static_cast<std::size_t>(n_rays));
  std::vector<float> odom_in(static_cast<std::size_t>(n_steps) * 3U);
  std::vector<float> ranges_all(
    static_cast<std::size_t>(n_steps) * static_cast<std::size_t>(n_rays));

  if (!read_exact(f, angles.data(), angles.size())) {
    std::cerr << "Failed to read angles\n";
    return 1;
  }
  for (int32_t k = 0; k < n_steps; ++k) {
    const auto k_idx = static_cast<std::size_t>(k);
    if (!read_exact(f, &odom_in[k_idx * 3U], 3U) ||
      !read_exact(f, &ranges_all[k_idx * static_cast<std::size_t>(n_rays)],
        static_cast<std::size_t>(n_rays)))
    {
      std::cerr << "Failed to read step " << k << "\n";
      return 1;
    }
  }
  f.close();

  const bemo::SlamConfig cfg =
    bemo::SlamConfig::make_default(width, height, resolution, origin_x, origin_y);
  bemo::SlamEngine slam(cfg);

  const auto n_cells = static_cast<std::size_t>(width) * static_cast<std::size_t>(height);
  std::vector<int8_t> occ(n_cells);
  std::vector<uint8_t> bin(n_cells);
  std::vector<uint8_t> desp(n_cells);
  std::vector<uint8_t> infl(n_cells);

  const auto t_start = Clock::now();
  double sum_match_ms = 0.0;
  double sum_map_ms = 0.0;
  float est_x = odom_in[0];
  float est_y = odom_in[1];
  float est_th = odom_in[2];

  for (int32_t k = 0; k < n_steps; ++k) {
    const auto k_idx = static_cast<std::size_t>(k);
    float px = 0.0f;
    float py = 0.0f;
    float pth = 0.0f;
    if (k == 0) {
      px = est_x;
      py = est_y;
      pth = est_th;
    } else {
      const float dx = odom_in[k_idx * 3U + 0U];
      const float dy = odom_in[k_idx * 3U + 1U];
      const float dth = odom_in[k_idx * 3U + 2U];
      const float c = std::cos(est_th);
      const float s = std::sin(est_th);
      px = est_x + dx * c - dy * s;
      py = est_y + dx * s + dy * c;
      pth = est_th + dth;
    }
    const bemo::StepResult r = slam.step(
      px, py, pth,
      angles.data(),
      &ranges_all[k_idx * static_cast<std::size_t>(n_rays)],
      n_rays,
      true);
    est_x = r.x;
    est_y = r.y;
    est_th = r.theta;
    sum_match_ms += r.match_ms;
    sum_map_ms += r.map_ms;
  }

  const auto t_post0 = Clock::now();
  slam.export_occupancy(occ.data());
  bemo::to_binary(occ.data(), width, height, cfg.occupied_threshold, true, bin.data());
  bemo::despeckle(bin.data(), width, height, 2, desp.data());
  bemo::inflate(desp.data(), width, height, inflate_r, infl.data());
  const bemo::MapMetrics met =
    bemo::compute_metrics(occ.data(), width, height, resolution, cfg.occupied_threshold);
  const auto t_end = Clock::now();

  const double post_ms = elapsed_ms(t_post0, t_end);
  const double total_ms = elapsed_ms(t_start, t_end);

  std::printf(
    "{\"steps\": %d, \"total_ms\": %.3f, \"match_ms\": %.3f, \"map_ms\": %.3f, "
    "\"post_ms\": %.3f, \"ms_per_scan\": %.4f, \"hz\": %.2f, "
    "\"final_x\": %.4f, \"final_y\": %.4f, \"final_theta\": %.4f, "
    "\"known_cells\": %d, \"free_cells\": %d, \"occupied_cells\": %d, "
    "\"explored_area_m2\": %.3f, \"known_percent\": %.2f}\n",
    n_steps, total_ms, sum_match_ms, sum_map_ms, post_ms,
    total_ms / static_cast<double>(n_steps),
    static_cast<double>(n_steps) * 1000.0 / total_ms,
    est_x, est_y, est_th,
    met.known_cells, met.free_cells, met.occupied_cells,
    met.explored_area_m2, met.known_percent);

  return 0;
}
