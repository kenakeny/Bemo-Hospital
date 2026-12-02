/*
 * bemo_slam.cpp — Idiomatic C++17 2D Environment Mapping & Correlative Scan-Matching SLAM
 */
#ifndef BEMO_SLAM_BUILD_DLL
#define BEMO_SLAM_BUILD_DLL
#endif
#include "bemo_slam.hpp"

#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <stdexcept>
#include <type_traits>

namespace bemo
{

static_assert(std::is_standard_layout_v<SlamConfig>, "SlamConfig must be C-ABI standard layout");
static_assert(std::is_standard_layout_v<MapMetrics>, "MapMetrics must be C-ABI standard layout");
static_assert(std::is_standard_layout_v<StepResult>, "StepResult must be C-ABI standard layout");

namespace
{

using Clock = std::chrono::steady_clock;

inline double elapsed_ms(Clock::time_point start, Clock::time_point end) noexcept
{
  return std::chrono::duration<double, std::milli>(end - start).count();
}

}  // namespace

SlamEngine::SlamEngine(const SlamConfig & cfg)
: cfg_(cfg),
  n_cells_(0),
  scan_count_(0)
{
  if (cfg_.width <= 0 || cfg_.height <= 0 || cfg_.resolution <= 0.0f) {
    throw std::invalid_argument(
      "SlamConfig requires positive width, height, and resolution");
  }
  n_cells_ = cfg_.width * cfg_.height;
  log_odds_.assign(static_cast<std::size_t>(n_cells_), 0.0f);
  seen_.assign(static_cast<std::size_t>(n_cells_), static_cast<uint8_t>(0));
}

void SlamEngine::reset() noexcept
{
  std::fill(log_odds_.begin(), log_odds_.end(), 0.0f);
  std::fill(seen_.begin(), seen_.end(), static_cast<uint8_t>(0));
  scan_count_ = 0;
}

int32_t SlamEngine::world_to_col(float x) const noexcept
{
  return static_cast<int32_t>(std::floor((x - cfg_.origin_x) / cfg_.resolution));
}

int32_t SlamEngine::world_to_row(float y) const noexcept
{
  return static_cast<int32_t>(std::floor((y - cfg_.origin_y) / cfg_.resolution));
}

std::pair<int32_t, int32_t> SlamEngine::world_to_grid(float x, float y) const noexcept
{
  return {world_to_row(y), world_to_col(x)};
}

std::pair<float, float> SlamEngine::grid_to_world(int32_t row, int32_t col) const noexcept
{
  const float x = cfg_.origin_x + (static_cast<float>(col) + 0.5f) * cfg_.resolution;
  const float y = cfg_.origin_y + (static_cast<float>(row) + 0.5f) * cfg_.resolution;
  return {x, y};
}

void SlamEngine::trace_ray(int32_t r0, int32_t c0, int32_t r1, int32_t c1, bool hit)
{
  const int32_t w = cfg_.width;
  const int32_t h = cfg_.height;
  const float l_free = cfg_.l_free;
  const float l_occ = cfg_.l_occ;
  const float l_min = cfg_.l_min;
  const float l_max = cfg_.l_max;
  float * lo = log_odds_.data();
  uint8_t * seen = seen_.data();

  const int32_t dr = std::abs(r1 - r0);
  const int32_t dc = std::abs(c1 - c0);
  const int32_t sr = (r0 < r1) ? 1 : -1;
  const int32_t sc = (c0 < c1) ? 1 : -1;
  int32_t err = dc - dr;

  int32_t r = r0;
  int32_t c = c0;

  while (true) {
    const bool is_end = (r == r1 && c == c1);
    if (r >= 0 && r < h && c >= 0 && c < w) {
      const int32_t idx = r * w + c;
      if (is_end && hit) {
        lo[idx] = std::clamp(lo[idx] + l_occ, l_min, l_max);
        seen[idx] = 1;
      } else {
        lo[idx] = std::clamp(lo[idx] + l_free, l_min, l_max);
        seen[idx] = 1;
      }
    }
    if (is_end) {
      break;
    }
    const int32_t e2 = 2 * err;
    if (e2 > -dr) {
      err -= dr;
      c += sc;
    }
    if (e2 < dc) {
      err += dc;
      r += sr;
    }
  }
}

void SlamEngine::integrate_scan(
  float pose_x,
  float pose_y,
  float pose_theta,
  const float * angles,
  const float * ranges,
  int32_t n_rays)
{
  if (!angles || !ranges || n_rays <= 0) {
    return;
  }

  const float ct = std::cos(pose_theta);
  const float st = std::sin(pose_theta);
  const float lx = pose_x + cfg_.laser_x * ct;
  const float ly = pose_y + cfg_.laser_x * st;
  const int32_t r0 = world_to_row(ly);
  const int32_t c0 = world_to_col(lx);

  for (int32_t i = 0; i < n_rays; ++i) {
    float rng = ranges[i];
    if (!std::isfinite(rng) || rng < cfg_.min_range) {
      continue;
    }
    bool hit = true;
    if (rng >= cfg_.max_range) {
      rng = cfg_.max_range;
      hit = false;
    }
    const float a = pose_theta + angles[i];
    const float ex = lx + rng * std::cos(a);
    const float ey = ly + rng * std::sin(a);
    const int32_t r1 = world_to_row(ey);
    const int32_t c1 = world_to_col(ex);
    trace_ray(r0, c0, r1, c1, hit);
  }
  scan_count_ += 1;
}

float SlamEngine::score_candidate(
  float cx,
  float cy,
  float ctheta,
  float pred_x,
  float pred_y,
  float pred_theta,
  const float * hit_x,
  const float * hit_y,
  int32_t n_hits) const noexcept
{
  const int32_t w = cfg_.width;
  const int32_t h = cfg_.height;
  const float inv_res = 1.0f / cfg_.resolution;
  const float ox = cfg_.origin_x;
  const float oy = cfg_.origin_y;
  const float * lo = log_odds_.data();
  const uint8_t * seen = seen_.data();

  const float ct = std::cos(ctheta);
  const float st = std::sin(ctheta);
  const float lx = cx + cfg_.laser_x * ct;
  const float ly = cy + cfg_.laser_x * st;

  float score = 0.0f;
  for (int32_t i = 0; i < n_hits; ++i) {
    const float wx = lx + hit_x[i] * ct - hit_y[i] * st;
    const float wy = ly + hit_x[i] * st + hit_y[i] * ct;
    const int32_t col = static_cast<int32_t>(std::floor((wx - ox) * inv_res));
    const int32_t row = static_cast<int32_t>(std::floor((wy - oy) * inv_res));
    if (row >= 0 && row < h && col >= 0 && col < w) {
      const int32_t idx = row * w + col;
      if (seen[idx]) {
        const float v = lo[idx];
        if (v > 0.0f) {
          score += v;
        } else {
          score += 0.25f * v;
        }
      }
    }
  }

  const float dx = cx - pred_x;
  const float dy = cy - pred_y;
  const float dth = ctheta - pred_theta;
  score -= cfg_.odom_xy_weight * (dx * dx + dy * dy) +
    cfg_.odom_theta_weight * (dth * dth);
  return score;
}

void SlamEngine::search_window(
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
  float & best_score) const noexcept
{
  const int32_t n_xy =
    (step_xy > 0.0f) ? static_cast<int32_t>(std::lround(half_xy / step_xy)) : 0;
  const int32_t n_th =
    (step_theta > 0.0f) ? static_cast<int32_t>(std::lround(half_theta / step_theta)) : 0;

  for (int32_t it = -n_th; it <= n_th; ++it) {
    const float th = center_theta + static_cast<float>(it) * step_theta;
    for (int32_t ix = -n_xy; ix <= n_xy; ++ix) {
      const float x = center_x + static_cast<float>(ix) * step_xy;
      for (int32_t iy = -n_xy; iy <= n_xy; ++iy) {
        const float y = center_y + static_cast<float>(iy) * step_xy;
        const float sc = score_candidate(
          x, y, th, pred_x, pred_y, pred_theta, hit_x, hit_y, n_hits);
        if (sc > best_score) {
          best_score = sc;
          best_x = x;
          best_y = y;
          best_theta = th;
        }
      }
    }
  }
}

float SlamEngine::match_scan(
  float pred_x,
  float pred_y,
  float pred_theta,
  const float * angles,
  const float * ranges,
  int32_t n_rays,
  float & out_x,
  float & out_y,
  float & out_theta) const
{
  if (!angles || !ranges || n_rays <= 0) {
    out_x = pred_x;
    out_y = pred_y;
    out_theta = pred_theta;
    return 0.0f;
  }

  const int32_t stride = (cfg_.scan_stride > 0) ? cfg_.scan_stride : 1;
  const int32_t max_hits = (n_rays + stride - 1) / stride;

  /* Stack buffer for typical 2D LiDAR scans; RAII std::vector fallback for large scans */
  constexpr int32_t kStackCap = 512;
  std::array<float, kStackCap> stack_hx{};
  std::array<float, kStackCap> stack_hy{};
  std::vector<float> heap_hx;
  std::vector<float> heap_hy;

  float * hit_x = stack_hx.data();
  float * hit_y = stack_hy.data();
  if (max_hits > kStackCap) {
    heap_hx.resize(static_cast<std::size_t>(max_hits));
    heap_hy.resize(static_cast<std::size_t>(max_hits));
    hit_x = heap_hx.data();
    hit_y = heap_hy.data();
  }

  int32_t n_hits = 0;
  for (int32_t i = 0; i < n_rays; i += stride) {
    const float rng = ranges[i];
    if (!std::isfinite(rng) || rng < cfg_.min_range || rng >= cfg_.max_range) {
      continue;
    }
    hit_x[n_hits] = rng * std::cos(angles[i]);
    hit_y[n_hits] = rng * std::sin(angles[i]);
    ++n_hits;
  }

  float bx = pred_x;
  float by = pred_y;
  float bth = pred_theta;
  float bscore = -1e30f;

  if (n_hits > 0) {
    /* Stage 1: Coarse search */
    search_window(
      pred_x, pred_y, pred_theta,
      pred_x, pred_y, pred_theta,
      cfg_.coarse_xy, cfg_.coarse_step_xy,
      cfg_.coarse_theta, cfg_.coarse_step_theta,
      hit_x, hit_y, n_hits,
      bx, by, bth, bscore);

    /* Stage 2: Fine search around coarse optimum */
    const float cx = bx;
    const float cy = by;
    const float cth = bth;
    search_window(
      cx, cy, cth,
      pred_x, pred_y, pred_theta,
      cfg_.fine_xy, cfg_.fine_step_xy,
      cfg_.fine_theta, cfg_.fine_step_theta,
      hit_x, hit_y, n_hits,
      bx, by, bth, bscore);
  } else {
    bscore = 0.0f;
  }

  out_x = bx;
  out_y = by;
  out_theta = bth;
  return bscore;
}

StepResult SlamEngine::step(
  float pred_x,
  float pred_y,
  float pred_theta,
  const float * angles,
  const float * ranges,
  int32_t n_rays,
  bool do_match)
{
  StepResult res;
  res.x = pred_x;
  res.y = pred_y;
  res.theta = pred_theta;

  if (do_match && scan_count_ > 0) {
    const auto t0 = Clock::now();
    res.match_score = match_scan(
      pred_x, pred_y, pred_theta, angles, ranges, n_rays,
      res.x, res.y, res.theta);
    res.match_ms = elapsed_ms(t0, Clock::now());
  }

  const auto t1 = Clock::now();
  integrate_scan(res.x, res.y, res.theta, angles, ranges, n_rays);
  res.map_ms = elapsed_ms(t1, Clock::now());
  return res;
}

void SlamEngine::export_occupancy(int8_t * out_occ) const
{
  if (!out_occ) {
    return;
  }
  const float * lo = log_odds_.data();
  const uint8_t * seen = seen_.data();
  for (int32_t i = 0; i < n_cells_; ++i) {
    if (!seen[i]) {
      out_occ[i] = -1;
    } else {
      const float prob = 1.0f / (1.0f + std::exp(-lo[i]));
      const int32_t val = std::clamp(
        static_cast<int32_t>(std::lround(prob * 100.0f)),
        int32_t{0},
        int32_t{100});
      out_occ[i] = static_cast<int8_t>(val);
    }
  }
}

std::vector<int8_t> SlamEngine::export_occupancy() const
{
  std::vector<int8_t> occ(static_cast<std::size_t>(n_cells_), static_cast<int8_t>(-1));
  export_occupancy(occ.data());
  return occ;
}

void to_binary(
  const int8_t * occ,
  int32_t width,
  int32_t height,
  int32_t occupied_threshold,
  bool unknown_is_obstacle,
  uint8_t * out_bin)
{
  if (!occ || !out_bin || width <= 0 || height <= 0) {
    return;
  }
  const int32_t n = width * height;
  for (int32_t i = 0; i < n; ++i) {
    const int8_t v = occ[i];
    out_bin[i] =
      (v >= occupied_threshold || (unknown_is_obstacle && v == -1)) ? 1 : 0;
  }
}

void despeckle(
  const uint8_t * in_bin,
  int32_t width,
  int32_t height,
  int32_t min_neighbors,
  uint8_t * out_bin)
{
  if (!in_bin || !out_bin || width <= 0 || height <= 0) {
    return;
  }
  for (int32_t r = 0; r < height; ++r) {
    for (int32_t c = 0; c < width; ++c) {
      const int32_t idx = r * width + c;
      if (!in_bin[idx]) {
        out_bin[idx] = 0;
        continue;
      }
      int32_t cnt = 0;
      for (int32_t dr = -1; dr <= 1; ++dr) {
        const int32_t nr = r + dr;
        if (nr < 0 || nr >= height) {
          continue;
        }
        for (int32_t dc = -1; dc <= 1; ++dc) {
          if (dr == 0 && dc == 0) {
            continue;
          }
          const int32_t nc = c + dc;
          if (nc < 0 || nc >= width) {
            continue;
          }
          cnt += in_bin[nr * width + nc] ? 1 : 0;
        }
      }
      out_bin[idx] = (cnt >= min_neighbors) ? 1 : 0;
    }
  }
}

void inflate(
  const uint8_t * in_bin,
  int32_t width,
  int32_t height,
  int32_t radius_cells,
  uint8_t * out_bin)
{
  if (!in_bin || !out_bin || width <= 0 || height <= 0) {
    return;
  }
  const std::size_t n = static_cast<std::size_t>(width) * static_cast<std::size_t>(height);
  std::copy_n(in_bin, n, out_bin);
  if (radius_cells <= 0) {
    return;
  }
  const int32_t r2 = radius_cells * radius_cells;
  for (int32_t r = 0; r < height; ++r) {
    for (int32_t c = 0; c < width; ++c) {
      if (!in_bin[r * width + c]) {
        continue;
      }
      const int32_t r_lo = std::max(int32_t{0}, r - radius_cells);
      const int32_t r_hi = std::min(height - 1, r + radius_cells);
      for (int32_t nr = r_lo; nr <= r_hi; ++nr) {
        const int32_t dr = nr - r;
        const int32_t rem = r2 - dr * dr;
        const int32_t max_dc = static_cast<int32_t>(std::sqrt(static_cast<float>(rem)));
        const int32_t c_lo = std::max(int32_t{0}, c - max_dc);
        const int32_t c_hi = std::min(width - 1, c + max_dc);
        std::fill_n(
          out_bin + nr * width + c_lo,
          static_cast<std::size_t>(c_hi - c_lo + 1),
          static_cast<uint8_t>(1));
      }
    }
  }
}

MapMetrics compute_metrics(
  const int8_t * occ,
  int32_t width,
  int32_t height,
  float resolution,
  int32_t occupied_threshold)
{
  MapMetrics m{};
  if (!occ || width <= 0 || height <= 0) {
    return m;
  }
  const int32_t n = width * height;
  int32_t known = 0;
  int32_t free_c = 0;
  int32_t occ_c = 0;
  for (int32_t i = 0; i < n; ++i) {
    const int8_t v = occ[i];
    if (v >= 0) {
      ++known;
      if (v >= occupied_threshold) {
        ++occ_c;
      } else {
        ++free_c;
      }
    }
  }
  m.known_cells = known;
  m.free_cells = free_c;
  m.occupied_cells = occ_c;
  m.explored_area_m2 = static_cast<float>(known) * resolution * resolution;
  m.known_percent = (n > 0) ? (100.0f * static_cast<float>(known) / static_cast<float>(n)) : 0.0f;
  return m;
}

}  // namespace bemo

/* ============================================================================
 * extern "C" C-ABI shims
 * ============================================================================ */
extern "C" {

BemoSlamConfig bemo_slam_default_config(
  int32_t width, int32_t height, float resolution, float origin_x, float origin_y)
{
  return bemo::SlamConfig::make_default(width, height, resolution, origin_x, origin_y);
}

BemoSlam * bemo_slam_create(const BemoSlamConfig * cfg)
{
  if (!cfg) {
    return nullptr;
  }
  try {
    return new bemo::SlamEngine(*cfg);
  } catch (...) {
    return nullptr;
  }
}

void bemo_slam_destroy(BemoSlam * slam)
{
  delete slam;
}

void bemo_slam_reset(BemoSlam * slam)
{
  if (slam) {
    slam->reset();
  }
}

void bemo_world_to_grid(
  const BemoSlam * slam, float x, float y, int32_t * out_row, int32_t * out_col)
{
  if (!slam) {
    return;
  }
  const auto [row, col] = slam->world_to_grid(x, y);
  if (out_row) {
    *out_row = row;
  }
  if (out_col) {
    *out_col = col;
  }
}

void bemo_grid_to_world(
  const BemoSlam * slam, int32_t row, int32_t col, float * out_x, float * out_y)
{
  if (!slam) {
    return;
  }
  const auto [wx, wy] = slam->grid_to_world(row, col);
  if (out_x) {
    *out_x = wx;
  }
  if (out_y) {
    *out_y = wy;
  }
}

void bemo_slam_integrate_scan(
  BemoSlam * slam,
  float pose_x,
  float pose_y,
  float pose_theta,
  const float * angles,
  const float * ranges,
  int32_t n_rays)
{
  if (!slam) {
    return;
  }
  slam->integrate_scan(pose_x, pose_y, pose_theta, angles, ranges, n_rays);
}

float bemo_slam_match_scan(
  const BemoSlam * slam,
  float pred_x,
  float pred_y,
  float pred_theta,
  const float * angles,
  const float * ranges,
  int32_t n_rays,
  float * out_x,
  float * out_y,
  float * out_theta)
{
  if (!slam) {
    if (out_x) {
      *out_x = pred_x;
    }
    if (out_y) {
      *out_y = pred_y;
    }
    if (out_theta) {
      *out_theta = pred_theta;
    }
    return 0.0f;
  }
  float bx = pred_x;
  float by = pred_y;
  float bth = pred_theta;
  const float score = slam->match_scan(
    pred_x, pred_y, pred_theta, angles, ranges, n_rays, bx, by, bth);
  if (out_x) {
    *out_x = bx;
  }
  if (out_y) {
    *out_y = by;
  }
  if (out_theta) {
    *out_theta = bth;
  }
  return score;
}

BemoStepResult bemo_slam_step(
  BemoSlam * slam,
  float pred_x,
  float pred_y,
  float pred_theta,
  const float * angles,
  const float * ranges,
  int32_t n_rays,
  int32_t do_match)
{
  if (!slam) {
    BemoStepResult res{};
    res.x = pred_x;
    res.y = pred_y;
    res.theta = pred_theta;
    return res;
  }
  return slam->step(pred_x, pred_y, pred_theta, angles, ranges, n_rays, do_match != 0);
}

void bemo_slam_export_occupancy(const BemoSlam * slam, int8_t * out_occ)
{
  if (!slam) {
    return;
  }
  slam->export_occupancy(out_occ);
}

void bemo_slam_to_binary(
  const int8_t * occ,
  int32_t width,
  int32_t height,
  int32_t occupied_threshold,
  int32_t unknown_is_obstacle,
  uint8_t * out_bin)
{
  bemo::to_binary(occ, width, height, occupied_threshold, unknown_is_obstacle != 0, out_bin);
}

void bemo_slam_despeckle(
  const uint8_t * in_bin,
  int32_t width,
  int32_t height,
  int32_t min_neighbors,
  uint8_t * out_bin)
{
  bemo::despeckle(in_bin, width, height, min_neighbors, out_bin);
}

void bemo_slam_inflate(
  const uint8_t * in_bin,
  int32_t width,
  int32_t height,
  int32_t radius_cells,
  uint8_t * out_bin)
{
  bemo::inflate(in_bin, width, height, radius_cells, out_bin);
}

BemoMapMetrics bemo_slam_compute_metrics(
  const int8_t * occ,
  int32_t width,
  int32_t height,
  float resolution,
  int32_t occupied_threshold)
{
  return bemo::compute_metrics(occ, width, height, resolution, occupied_threshold);
}

const float * bemo_slam_log_odds_ptr(const BemoSlam * slam)
{
  return slam ? slam->log_odds_data() : nullptr;
}

int32_t bemo_slam_scan_count(const BemoSlam * slam)
{
  return slam ? slam->scan_count() : 0;
}

}  // extern "C"
