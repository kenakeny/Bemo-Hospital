/*
 * bemo_slam.c — Pure C11 2D Environment Mapping & Correlative Scan-Matching SLAM
 */
#ifndef BEMO_SLAM_BUILD_DLL
#define BEMO_SLAM_BUILD_DLL
#endif
#include "bemo_slam.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
  #define WIN32_LEAN_AND_MEAN
  #include <windows.h>
  static double now_ms(void) {
      static LARGE_INTEGER freq;
      static int init = 0;
      if (!init) {
          QueryPerformanceFrequency(&freq);
          init = 1;
      }
      LARGE_INTEGER t;
      QueryPerformanceCounter(&t);
      return (double)t.QuadPart * 1000.0 / (double)freq.QuadPart;
  }
#else
  #include <time.h>
  static double now_ms(void) {
      struct timespec ts;
      clock_gettime(CLOCK_MONOTONIC, &ts);
      return (double)ts.tv_sec * 1000.0 + (double)ts.tv_nsec * 1e-6;
  }
#endif

struct BemoSlam {
    BemoSlamConfig cfg;
    float *log_odds;
    uint8_t *seen;
    int32_t n_cells;
    int32_t scan_count;
};

BemoSlamConfig bemo_slam_default_config(
    int32_t width, int32_t height, float resolution, float origin_x, float origin_y) {
    BemoSlamConfig c;
    c.width = width;
    c.height = height;
    c.resolution = resolution;
    c.origin_x = origin_x;
    c.origin_y = origin_y;

    c.l_occ = 0.85f;
    c.l_free = -0.40f;
    c.l_min = -4.0f;
    c.l_max = 4.0f;
    c.max_range = 8.0f;
    c.min_range = 0.14f;
    c.laser_x = 0.30f;
    c.occupied_threshold = 65;

    c.coarse_xy = 0.20f;
    c.coarse_step_xy = 0.05f;
    c.coarse_theta = 0.12f;
    c.coarse_step_theta = 0.03f;
    c.fine_xy = 0.04f;
    c.fine_step_xy = 0.02f;
    c.fine_theta = 0.02f;
    c.fine_step_theta = 0.01f;
    c.odom_xy_weight = 15.0f;
    c.odom_theta_weight = 25.0f;
    c.scan_stride = 2;
    return c;
}

BemoSlam *bemo_slam_create(const BemoSlamConfig *cfg) {
    if (!cfg || cfg->width <= 0 || cfg->height <= 0 || cfg->resolution <= 0.0f) {
        return NULL;
    }
    BemoSlam *s = (BemoSlam *)calloc(1, sizeof(BemoSlam));
    if (!s) {
        return NULL;
    }
    s->cfg = *cfg;
    s->n_cells = cfg->width * cfg->height;
    s->log_odds = (float *)calloc((size_t)s->n_cells, sizeof(float));
    s->seen = (uint8_t *)calloc((size_t)s->n_cells, sizeof(uint8_t));
    if (!s->log_odds || !s->seen) {
        free(s->log_odds);
        free(s->seen);
        free(s);
        return NULL;
    }
    s->scan_count = 0;
    return s;
}

void bemo_slam_destroy(BemoSlam *slam) {
    if (!slam) {
        return;
    }
    free(slam->log_odds);
    free(slam->seen);
    free(slam);
}

void bemo_slam_reset(BemoSlam *slam) {
    if (!slam) {
        return;
    }
    memset(slam->log_odds, 0, (size_t)slam->n_cells * sizeof(float));
    memset(slam->seen, 0, (size_t)slam->n_cells * sizeof(uint8_t));
    slam->scan_count = 0;
}

static inline int32_t world_to_col(const BemoSlamConfig *c, float x) {
    return (int32_t)floorf((x - c->origin_x) / c->resolution);
}

static inline int32_t world_to_row(const BemoSlamConfig *c, float y) {
    return (int32_t)floorf((y - c->origin_y) / c->resolution);
}

void bemo_world_to_grid(
    const BemoSlam *slam, float x, float y, int32_t *out_row, int32_t *out_col) {
    if (!slam) {
        return;
    }
    if (out_row) {
        *out_row = world_to_row(&slam->cfg, y);
    }
    if (out_col) {
        *out_col = world_to_col(&slam->cfg, x);
    }
}

void bemo_grid_to_world(
    const BemoSlam *slam, int32_t row, int32_t col, float *out_x, float *out_y) {
    if (!slam) {
        return;
    }
    if (out_x) {
        *out_x = slam->cfg.origin_x + ((float)col + 0.5f) * slam->cfg.resolution;
    }
    if (out_y) {
        *out_y = slam->cfg.origin_y + ((float)row + 0.5f) * slam->cfg.resolution;
    }
}

static inline float clampf(float v, float lo, float hi) {
    return v < lo ? lo : (v > hi ? hi : v);
}

/* Bresenham line trace from (r0, c0) to (r1, c1), updating free cells along the
 * ray and optionally marking the endpoint (r1, c1) as occupied. */
static void trace_ray(
    BemoSlam *slam, int32_t r0, int32_t c0, int32_t r1, int32_t c1, int hit) {
    const BemoSlamConfig *cfg = &slam->cfg;
    const int32_t w = cfg->width;
    const int32_t h = cfg->height;
    const float l_free = cfg->l_free;
    const float l_occ = cfg->l_occ;
    const float l_min = cfg->l_min;
    const float l_max = cfg->l_max;
    float *lo = slam->log_odds;
    uint8_t *seen = slam->seen;

    int32_t dr = abs(r1 - r0);
    int32_t dc = abs(c1 - c0);
    int32_t sr = (r0 < r1) ? 1 : -1;
    int32_t sc = (c0 < c1) ? 1 : -1;
    int32_t err = dc - dr;

    int32_t r = r0;
    int32_t c = c0;

    while (1) {
        int is_end = (r == r1 && c == c1);
        if (r >= 0 && r < h && c >= 0 && c < w) {
            int32_t idx = r * w + c;
            if (is_end && hit) {
                lo[idx] = clampf(lo[idx] + l_occ, l_min, l_max);
                seen[idx] = 1;
            } else {
                lo[idx] = clampf(lo[idx] + l_free, l_min, l_max);
                seen[idx] = 1;
            }
        }
        if (is_end) {
            break;
        }
        int32_t e2 = 2 * err;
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

void bemo_slam_integrate_scan(
    BemoSlam *slam,
    float pose_x,
    float pose_y,
    float pose_theta,
    const float *angles,
    const float *ranges,
    int32_t n_rays) {
    if (!slam || !angles || !ranges || n_rays <= 0) {
        return;
    }
    const BemoSlamConfig *cfg = &slam->cfg;
    float ct = cosf(pose_theta);
    float st = sinf(pose_theta);
    float lx = pose_x + cfg->laser_x * ct;
    float ly = pose_y + cfg->laser_x * st;
    int32_t r0 = world_to_row(cfg, ly);
    int32_t c0 = world_to_col(cfg, lx);

    for (int32_t i = 0; i < n_rays; ++i) {
        float rng = ranges[i];
        if (!isfinite(rng) || rng < cfg->min_range) {
            continue;
        }
        int hit = 1;
        if (rng >= cfg->max_range) {
            rng = cfg->max_range;
            hit = 0;
        }
        float a = pose_theta + angles[i];
        float ex = lx + rng * cosf(a);
        float ey = ly + rng * sinf(a);
        int32_t r1 = world_to_row(cfg, ey);
        int32_t c1 = world_to_col(cfg, ex);
        trace_ray(slam, r0, c0, r1, c1, hit);
    }
    slam->scan_count += 1;
}

static float score_candidate(
    const BemoSlam *slam,
    float cx,
    float cy,
    float ctheta,
    float pred_x,
    float pred_y,
    float pred_theta,
    const float *hit_x,
    const float *hit_y,
    int32_t n_hits) {
    const BemoSlamConfig *cfg = &slam->cfg;
    const int32_t w = cfg->width;
    const int32_t h = cfg->height;
    const float inv_res = 1.0f / cfg->resolution;
    const float ox = cfg->origin_x;
    const float oy = cfg->origin_y;
    const float *lo = slam->log_odds;
    const uint8_t *seen = slam->seen;

    float ct = cosf(ctheta);
    float st = sinf(ctheta);
    float lx = cx + cfg->laser_x * ct;
    float ly = cy + cfg->laser_x * st;

    float score = 0.0f;
    for (int32_t i = 0; i < n_hits; ++i) {
        float wx = lx + hit_x[i] * ct - hit_y[i] * st;
        float wy = ly + hit_x[i] * st + hit_y[i] * ct;
        int32_t col = (int32_t)floorf((wx - ox) * inv_res);
        int32_t row = (int32_t)floorf((wy - oy) * inv_res);
        if (row >= 0 && row < h && col >= 0 && col < w) {
            int32_t idx = row * w + col;
            if (seen[idx]) {
                float v = lo[idx];
                if (v > 0.0f) {
                    score += v;
                } else {
                    score += 0.25f * v;
                }
            }
        }
    }

    float dx = cx - pred_x;
    float dy = cy - pred_y;
    float dth = ctheta - pred_theta;
    score -= cfg->odom_xy_weight * (dx * dx + dy * dy)
           + cfg->odom_theta_weight * (dth * dth);
    return score;
}

static void search_window(
    const BemoSlam *slam,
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
    const float *hit_x,
    const float *hit_y,
    int32_t n_hits,
    float *best_x,
    float *best_y,
    float *best_theta,
    float *best_score) {
    int32_t n_xy = (step_xy > 0.0f) ? (int32_t)lroundf(half_xy / step_xy) : 0;
    int32_t n_th = (step_theta > 0.0f) ? (int32_t)lroundf(half_theta / step_theta) : 0;

    for (int32_t it = -n_th; it <= n_th; ++it) {
        float th = center_theta + (float)it * step_theta;
        for (int32_t ix = -n_xy; ix <= n_xy; ++ix) {
            float x = center_x + (float)ix * step_xy;
            for (int32_t iy = -n_xy; iy <= n_xy; ++iy) {
                float y = center_y + (float)iy * step_xy;
                float sc = score_candidate(
                    slam, x, y, th, pred_x, pred_y, pred_theta, hit_x, hit_y, n_hits);
                if (sc > *best_score) {
                    *best_score = sc;
                    *best_x = x;
                    *best_y = y;
                    *best_theta = th;
                }
            }
        }
    }
}

float bemo_slam_match_scan(
    const BemoSlam *slam,
    float pred_x,
    float pred_y,
    float pred_theta,
    const float *angles,
    const float *ranges,
    int32_t n_rays,
    float *out_x,
    float *out_y,
    float *out_theta) {
    if (!slam || !angles || !ranges || n_rays <= 0) {
        if (out_x) *out_x = pred_x;
        if (out_y) *out_y = pred_y;
        if (out_theta) *out_theta = pred_theta;
        return 0.0f;
    }

    const BemoSlamConfig *cfg = &slam->cfg;
    int32_t stride = cfg->scan_stride > 0 ? cfg->scan_stride : 1;

    /* Extract valid laser-frame hit endpoints once (stack buffer for typical scans) */
    float stack_hx[512];
    float stack_hy[512];
    float *hit_x = stack_hx;
    float *hit_y = stack_hy;
    int32_t max_hits = (n_rays + stride - 1) / stride;
    if (max_hits > 512) {
        hit_x = (float *)malloc((size_t)max_hits * sizeof(float));
        hit_y = (float *)malloc((size_t)max_hits * sizeof(float));
        if (!hit_x || !hit_y) {
            free(hit_x);
            free(hit_y);
            if (out_x) *out_x = pred_x;
            if (out_y) *out_y = pred_y;
            if (out_theta) *out_theta = pred_theta;
            return 0.0f;
        }
    }

    int32_t n_hits = 0;
    for (int32_t i = 0; i < n_rays; i += stride) {
        float rng = ranges[i];
        if (!isfinite(rng) || rng < cfg->min_range || rng >= cfg->max_range) {
            continue;
        }
        hit_x[n_hits] = rng * cosf(angles[i]);
        hit_y[n_hits] = rng * sinf(angles[i]);
        n_hits++;
    }

    float bx = pred_x;
    float by = pred_y;
    float bth = pred_theta;
    float bscore = -1e30f;

    if (n_hits > 0) {
        /* Stage 1: Coarse search */
        search_window(
            slam, pred_x, pred_y, pred_theta,
            pred_x, pred_y, pred_theta,
            cfg->coarse_xy, cfg->coarse_step_xy,
            cfg->coarse_theta, cfg->coarse_step_theta,
            hit_x, hit_y, n_hits,
            &bx, &by, &bth, &bscore);

        /* Stage 2: Fine search around coarse optimum */
        float cx = bx, cy = by, cth = bth;
        search_window(
            slam, cx, cy, cth,
            pred_x, pred_y, pred_theta,
            cfg->fine_xy, cfg->fine_step_xy,
            cfg->fine_theta, cfg->fine_step_theta,
            hit_x, hit_y, n_hits,
            &bx, &by, &bth, &bscore);
    } else {
        bscore = 0.0f;
    }

    if (hit_x != stack_hx) {
        free(hit_x);
        free(hit_y);
    }
    if (out_x) *out_x = bx;
    if (out_y) *out_y = by;
    if (out_theta) *out_theta = bth;
    return bscore;
}

BemoStepResult bemo_slam_step(
    BemoSlam *slam,
    float pred_x,
    float pred_y,
    float pred_theta,
    const float *angles,
    const float *ranges,
    int32_t n_rays,
    int32_t do_match) {
    BemoStepResult res;
    res.x = pred_x;
    res.y = pred_y;
    res.theta = pred_theta;
    res.match_score = 0.0f;
    res.match_ms = 0.0;
    res.map_ms = 0.0;
    if (!slam) {
        return res;
    }

    if (do_match && slam->scan_count > 0) {
        double t0 = now_ms();
        res.match_score = bemo_slam_match_scan(
            slam, pred_x, pred_y, pred_theta, angles, ranges, n_rays,
            &res.x, &res.y, &res.theta);
        res.match_ms = now_ms() - t0;
    }

    double t1 = now_ms();
    bemo_slam_integrate_scan(slam, res.x, res.y, res.theta, angles, ranges, n_rays);
    res.map_ms = now_ms() - t1;
    return res;
}

void bemo_slam_export_occupancy(const BemoSlam *slam, int8_t *out_occ) {
    if (!slam || !out_occ) {
        return;
    }
    const int32_t n = slam->n_cells;
    const float *lo = slam->log_odds;
    const uint8_t *seen = slam->seen;
    for (int32_t i = 0; i < n; ++i) {
        if (!seen[i]) {
            out_occ[i] = -1;
        } else {
            float prob = 1.0f / (1.0f + expf(-lo[i]));
            int32_t val = (int32_t)lroundf(prob * 100.0f);
            if (val < 0) val = 0;
            if (val > 100) val = 100;
            out_occ[i] = (int8_t)val;
        }
    }
}

void bemo_slam_to_binary(
    const int8_t *occ, int32_t width, int32_t height,
    int32_t occupied_threshold, int32_t unknown_is_obstacle, uint8_t *out_bin) {
    if (!occ || !out_bin || width <= 0 || height <= 0) {
        return;
    }
    int32_t n = width * height;
    for (int32_t i = 0; i < n; ++i) {
        int8_t v = occ[i];
        out_bin[i] = (v >= occupied_threshold || (unknown_is_obstacle && v == -1)) ? 1 : 0;
    }
}

void bemo_slam_despeckle(
    const uint8_t *in_bin, int32_t width, int32_t height,
    int32_t min_neighbors, uint8_t *out_bin) {
    if (!in_bin || !out_bin || width <= 0 || height <= 0) {
        return;
    }
    for (int32_t r = 0; r < height; ++r) {
        for (int32_t c = 0; c < width; ++c) {
            int32_t idx = r * width + c;
            if (!in_bin[idx]) {
                out_bin[idx] = 0;
                continue;
            }
            int32_t cnt = 0;
            for (int32_t dr = -1; dr <= 1; ++dr) {
                int32_t nr = r + dr;
                if (nr < 0 || nr >= height) continue;
                for (int32_t dc = -1; dc <= 1; ++dc) {
                    if (dr == 0 && dc == 0) continue;
                    int32_t nc = c + dc;
                    if (nc < 0 || nc >= width) continue;
                    cnt += in_bin[nr * width + nc] ? 1 : 0;
                }
            }
            out_bin[idx] = (cnt >= min_neighbors) ? 1 : 0;
        }
    }
}

void bemo_slam_inflate(
    const uint8_t *in_bin, int32_t width, int32_t height,
    int32_t radius_cells, uint8_t *out_bin) {
    if (!in_bin || !out_bin || width <= 0 || height <= 0) {
        return;
    }
    size_t n = (size_t)width * (size_t)height;
    memcpy(out_bin, in_bin, n);
    if (radius_cells <= 0) {
        return;
    }
    int32_t r2 = radius_cells * radius_cells;
    for (int32_t r = 0; r < height; ++r) {
        for (int32_t c = 0; c < width; ++c) {
            if (!in_bin[r * width + c]) {
                continue;
            }
            int32_t r_lo = (r - radius_cells < 0) ? 0 : (r - radius_cells);
            int32_t r_hi = (r + radius_cells >= height) ? (height - 1) : (r + radius_cells);
            for (int32_t nr = r_lo; nr <= r_hi; ++nr) {
                int32_t dr = nr - r;
                int32_t rem = r2 - dr * dr;
                int32_t max_dc = (int32_t)sqrtf((float)rem);
                int32_t c_lo = (c - max_dc < 0) ? 0 : (c - max_dc);
                int32_t c_hi = (c + max_dc >= width) ? (width - 1) : (c + max_dc);
                memset(&out_bin[nr * width + c_lo], 1, (size_t)(c_hi - c_lo + 1));
            }
        }
    }
}

BemoMapMetrics bemo_slam_compute_metrics(
    const int8_t *occ, int32_t width, int32_t height,
    float resolution, int32_t occupied_threshold) {
    BemoMapMetrics m;
    memset(&m, 0, sizeof(m));
    if (!occ || width <= 0 || height <= 0) {
        return m;
    }
    int32_t n = width * height;
    int32_t known = 0, free_c = 0, occ_c = 0;
    for (int32_t i = 0; i < n; ++i) {
        int8_t v = occ[i];
        if (v >= 0) {
            known++;
            if (v >= occupied_threshold) {
                occ_c++;
            } else {
                free_c++;
            }
        }
    }
    m.known_cells = known;
    m.free_cells = free_c;
    m.occupied_cells = occ_c;
    m.explored_area_m2 = (float)known * resolution * resolution;
    m.known_percent = (n > 0) ? (100.0f * (float)known / (float)n) : 0.0f;
    return m;
}

const float *bemo_slam_log_odds_ptr(const BemoSlam *slam) {
    return slam ? slam->log_odds : NULL;
}

int32_t bemo_slam_scan_count(const BemoSlam *slam) {
    return slam ? slam->scan_count : 0;
}
