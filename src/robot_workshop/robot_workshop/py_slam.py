"""Python reference 2D Environment Mapping & Correlative Scan-Matching SLAM + C++17 ctypes bridge.

Provides:
1. ``PySlam`` — Pure-Python + NumPy 1-to-1 reference implementation of the exact algorithm in
   ``src/bemo_control/cpp_slam/bemo_slam.cpp``:
   - Log-odds 2D occupancy grid with Bresenham raycasting
   - Two-stage coarse-to-fine 2D correlative scan matching (odometry drift correction)
   - OccupancyGrid int8 export, binary thresholding, despeckle, circular inflation, and metrics
2. ``CSlamBridge`` — Zero-overhead ``ctypes`` interface to the compiled C++17 shared library
   (``cpp_slam/bemo_slam.cpp`` exposed via ``extern "C"`` ABI as ``libbemo_slam.so`` on Linux /
   ``bemo_slam.dll`` on Windows) with identical API.
"""

from __future__ import annotations

import ctypes
import math
import os
import platform
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass
class SlamConfig:
    width: int
    height: int
    resolution: float
    origin_x: float
    origin_y: float

    l_occ: float = 0.85
    l_free: float = -0.40
    l_min: float = -4.0
    l_max: float = 4.0
    max_range: float = 8.0
    min_range: float = 0.14
    laser_x: float = 0.30
    occupied_threshold: int = 65

    coarse_xy: float = 0.20
    coarse_step_xy: float = 0.05
    coarse_theta: float = 0.12
    coarse_step_theta: float = 0.03
    fine_xy: float = 0.04
    fine_step_xy: float = 0.02
    fine_theta: float = 0.02
    fine_step_theta: float = 0.01
    odom_xy_weight: float = 15.0
    odom_theta_weight: float = 25.0
    scan_stride: int = 2


@dataclass
class MapMetrics:
    known_cells: int
    free_cells: int
    occupied_cells: int
    explored_area_m2: float
    known_percent: float


@dataclass
class StepResult:
    x: float
    y: float
    theta: float
    match_score: float
    match_ms: float
    map_ms: float


# ===================================================================== Python reference
class PySlam:
    """1-to-1 Python reference implementation of BEMO 2D Mapping & Scan-Matching SLAM."""

    def __init__(self, cfg: SlamConfig) -> None:
        if cfg.width <= 0 or cfg.height <= 0 or cfg.resolution <= 0.0:
            raise ValueError("Invalid grid dimensions or resolution")
        self.cfg = cfg
        self.log_odds = np.zeros((cfg.height, cfg.width), dtype=np.float32)
        self.seen = np.zeros((cfg.height, cfg.width), dtype=np.uint8)
        self.scan_count = 0

    def reset(self) -> None:
        self.log_odds.fill(0.0)
        self.seen.fill(0)
        self.scan_count = 0

    def world_to_grid(self, x: float, y: float) -> tuple[int, int]:
        col = int(math.floor((x - self.cfg.origin_x) / self.cfg.resolution))
        row = int(math.floor((y - self.cfg.origin_y) / self.cfg.resolution))
        return row, col

    def grid_to_world(self, row: int, col: int) -> tuple[float, float]:
        x = self.cfg.origin_x + (col + 0.5) * self.cfg.resolution
        y = self.cfg.origin_y + (row + 0.5) * self.cfg.resolution
        return x, y

    def _trace_ray(self, r0: int, c0: int, r1: int, c1: int, hit: bool) -> None:
        cfg = self.cfg
        w, h = cfg.width, cfg.height
        lo = self.log_odds
        seen = self.seen
        l_free = cfg.l_free
        l_occ = cfg.l_occ
        l_min = cfg.l_min
        l_max = cfg.l_max

        dr = abs(r1 - r0)
        dc = abs(c1 - c0)
        sr = 1 if r0 < r1 else -1
        sc = 1 if c0 < c1 else -1
        err = dc - dr
        r, c = r0, c0

        while True:
            is_end = (r == r1 and c == c1)
            if 0 <= r < h and 0 <= c < w:
                delta = l_occ if (is_end and hit) else l_free
                v = float(lo[r, c]) + delta
                if v < l_min:
                    v = l_min
                elif v > l_max:
                    v = l_max
                lo[r, c] = v
                seen[r, c] = 1
            if is_end:
                break
            e2 = 2 * err
            if e2 > -dr:
                err -= dr
                c += sc
            if e2 < dc:
                err += dc
                r += sr

    def integrate_scan(
        self, pose_x: float, pose_y: float, pose_theta: float,
        angles: np.ndarray, ranges: np.ndarray,
    ) -> None:
        cfg = self.cfg
        ct = math.cos(pose_theta)
        st = math.sin(pose_theta)
        lx = pose_x + cfg.laser_x * ct
        ly = pose_y + cfg.laser_x * st
        r0, c0 = self.world_to_grid(lx, ly)

        for a_rel, rng in zip(angles, ranges):
            rng_f = float(rng)
            if not math.isfinite(rng_f) or rng_f < cfg.min_range:
                continue
            hit = True
            if rng_f >= cfg.max_range:
                rng_f = cfg.max_range
                hit = False
            a = pose_theta + float(a_rel)
            ex = lx + rng_f * math.cos(a)
            ey = ly + rng_f * math.sin(a)
            r1, c1 = self.world_to_grid(ex, ey)
            self._trace_ray(r0, c0, r1, c1, hit)
        self.scan_count += 1

    def _score_candidate(
        self, cx: float, cy: float, ctheta: float,
        pred_x: float, pred_y: float, pred_theta: float,
        hit_x: list[float], hit_y: list[float],
    ) -> float:
        cfg = self.cfg
        w, h = cfg.width, cfg.height
        inv_res = 1.0 / cfg.resolution
        ox, oy = cfg.origin_x, cfg.origin_y
        lo = self.log_odds
        seen = self.seen

        ct = math.cos(ctheta)
        st = math.sin(ctheta)
        lx = cx + cfg.laser_x * ct
        ly = cy + cfg.laser_x * st

        score = 0.0
        for hx, hy in zip(hit_x, hit_y):
            wx = lx + hx * ct - hy * st
            wy = ly + hx * st + hy * ct
            col = int(math.floor((wx - ox) * inv_res))
            row = int(math.floor((wy - oy) * inv_res))
            if 0 <= row < h and 0 <= col < w and seen[row, col]:
                v = float(lo[row, col])
                score += v if v > 0.0 else 0.25 * v

        dx = cx - pred_x
        dy = cy - pred_y
        dth = ctheta - pred_theta
        score -= cfg.odom_xy_weight * (dx * dx + dy * dy) + cfg.odom_theta_weight * (dth * dth)
        return score

    def _search_window(
        self, center_x: float, center_y: float, center_theta: float,
        pred_x: float, pred_y: float, pred_theta: float,
        half_xy: float, step_xy: float, half_theta: float, step_theta: float,
        hit_x: list[float], hit_y: list[float],
        bx: float, by: float, bth: float, bscore: float,
    ) -> tuple[float, float, float, float]:
        n_xy = int(round(half_xy / step_xy)) if step_xy > 0.0 else 0
        n_th = int(round(half_theta / step_theta)) if step_theta > 0.0 else 0
        for it in range(-n_th, n_th + 1):
            th = center_theta + it * step_theta
            for ix in range(-n_xy, n_xy + 1):
                x = center_x + ix * step_xy
                for iy in range(-n_xy, n_xy + 1):
                    y = center_y + iy * step_xy
                    sc = self._score_candidate(x, y, th, pred_x, pred_y, pred_theta, hit_x, hit_y)
                    if sc > bscore:
                        bscore, bx, by, bth = sc, x, y, th
        return bx, by, bth, bscore

    def match_scan(
        self, pred_x: float, pred_y: float, pred_theta: float,
        angles: np.ndarray, ranges: np.ndarray,
    ) -> tuple[float, float, float, float]:
        cfg = self.cfg
        stride = max(1, int(cfg.scan_stride))
        hit_x: list[float] = []
        hit_y: list[float] = []
        for i in range(0, len(ranges), stride):
            rng = float(ranges[i])
            if not math.isfinite(rng) or rng < cfg.min_range or rng >= cfg.max_range:
                continue
            a = float(angles[i])
            hit_x.append(rng * math.cos(a))
            hit_y.append(rng * math.sin(a))

        if not hit_x:
            return pred_x, pred_y, pred_theta, 0.0

        bx, by, bth, bscore = self._search_window(
            pred_x, pred_y, pred_theta, pred_x, pred_y, pred_theta,
            cfg.coarse_xy, cfg.coarse_step_xy, cfg.coarse_theta, cfg.coarse_step_theta,
            hit_x, hit_y, pred_x, pred_y, pred_theta, -1e30,
        )
        bx, by, bth, bscore = self._search_window(
            bx, by, bth, pred_x, pred_y, pred_theta,
            cfg.fine_xy, cfg.fine_step_xy, cfg.fine_theta, cfg.fine_step_theta,
            hit_x, hit_y, bx, by, bth, bscore,
        )
        return bx, by, bth, bscore

    def step(
        self, pred_x: float, pred_y: float, pred_theta: float,
        angles: np.ndarray, ranges: np.ndarray, do_match: bool = True,
    ) -> StepResult:
        ex, ey, eth, score = pred_x, pred_y, pred_theta, 0.0
        match_ms = 0.0
        if do_match and self.scan_count > 0:
            t0 = time.perf_counter()
            ex, ey, eth, score = self.match_scan(pred_x, pred_y, pred_theta, angles, ranges)
            match_ms = (time.perf_counter() - t0) * 1000.0
        t1 = time.perf_counter()
        self.integrate_scan(ex, ey, eth, angles, ranges)
        map_ms = (time.perf_counter() - t1) * 1000.0
        return StepResult(ex, ey, eth, score, match_ms, map_ms)

    def export_occupancy(self) -> np.ndarray:
        occ = np.full((self.cfg.height, self.cfg.width), -1, dtype=np.int8)
        mask = self.seen != 0
        prob = 1.0 / (1.0 + np.exp(-self.log_odds[mask].astype(np.float64)))
        occ[mask] = np.clip(np.rint(prob * 100.0), 0, 100).astype(np.int8)
        return occ

    @staticmethod
    def to_binary(occ: np.ndarray, occupied_threshold: int = 65, unknown_is_obstacle: bool = True) -> np.ndarray:
        out = occ >= occupied_threshold
        if unknown_is_obstacle:
            out = out | (occ == -1)
        return out.astype(np.uint8)

    @staticmethod
    def despeckle(binary: np.ndarray, min_neighbors: int = 2) -> np.ndarray:
        b = binary.astype(np.uint8)
        pad = np.pad(b, 1, mode="constant", constant_values=0)
        nbrs = (
            pad[:-2, :-2] + pad[:-2, 1:-1] + pad[:-2, 2:]
            + pad[1:-1, :-2] + pad[1:-1, 2:]
            + pad[2:, :-2] + pad[2:, 1:-1] + pad[2:, 2:]
        )
        return ((b != 0) & (nbrs >= min_neighbors)).astype(np.uint8)

    @staticmethod
    def inflate(binary: np.ndarray, radius_cells: int) -> np.ndarray:
        if radius_cells <= 0:
            return binary.copy()
        h, w = binary.shape
        r = int(radius_cells)
        offsets = [(dy, dx) for dy in range(-r, r + 1) for dx in range(-r, r + 1) if dy * dy + dx * dx <= r * r]
        rows, cols = np.nonzero(binary)
        out = binary.copy()
        for dy, dx in offsets:
            nr = rows + dy
            nc = cols + dx
            ok = (nr >= 0) & (nr < h) & (nc >= 0) & (nc < w)
            out[nr[ok], nc[ok]] = 1
        return out

    @staticmethod
    def compute_metrics(occ: np.ndarray, resolution: float, occupied_threshold: int = 65) -> MapMetrics:
        known = int(np.count_nonzero(occ >= 0))
        occ_c = int(np.count_nonzero(occ >= occupied_threshold))
        free_c = known - occ_c
        total = int(occ.size)
        return MapMetrics(
            known_cells=known,
            free_cells=free_c,
            occupied_cells=occ_c,
            explored_area_m2=known * resolution * resolution,
            known_percent=(100.0 * known / total) if total else 0.0,
        )


# ===================================================================== C++17 extern "C" ctypes bridge
class _CBemoSlamConfig(ctypes.Structure):
    _fields_ = [
        ("width", ctypes.c_int32),
        ("height", ctypes.c_int32),
        ("resolution", ctypes.c_float),
        ("origin_x", ctypes.c_float),
        ("origin_y", ctypes.c_float),
        ("l_occ", ctypes.c_float),
        ("l_free", ctypes.c_float),
        ("l_min", ctypes.c_float),
        ("l_max", ctypes.c_float),
        ("max_range", ctypes.c_float),
        ("min_range", ctypes.c_float),
        ("laser_x", ctypes.c_float),
        ("occupied_threshold", ctypes.c_int32),
        ("coarse_xy", ctypes.c_float),
        ("coarse_step_xy", ctypes.c_float),
        ("coarse_theta", ctypes.c_float),
        ("coarse_step_theta", ctypes.c_float),
        ("fine_xy", ctypes.c_float),
        ("fine_step_xy", ctypes.c_float),
        ("fine_theta", ctypes.c_float),
        ("fine_step_theta", ctypes.c_float),
        ("odom_xy_weight", ctypes.c_float),
        ("odom_theta_weight", ctypes.c_float),
        ("scan_stride", ctypes.c_int32),
    ]


class _CBemoMapMetrics(ctypes.Structure):
    _fields_ = [
        ("known_cells", ctypes.c_int32),
        ("free_cells", ctypes.c_int32),
        ("occupied_cells", ctypes.c_int32),
        ("explored_area_m2", ctypes.c_float),
        ("known_percent", ctypes.c_float),
    ]


class _CBemoStepResult(ctypes.Structure):
    _fields_ = [
        ("x", ctypes.c_float),
        ("y", ctypes.c_float),
        ("theta", ctypes.c_float),
        ("match_score", ctypes.c_float),
        ("match_ms", ctypes.c_double),
        ("map_ms", ctypes.c_double),
    ]


def find_c_slam_library() -> Path | None:
    """Locate compiled libbemo_slam.so (Linux) or bemo_slam.dll (Windows)."""
    env_p = os.environ.get("BEMO_SLAM_LIB")
    if env_p:
        p = Path(env_p)
        if p.is_file():
            return p
    is_win = platform.system() == "Windows"
    names = ("bemo_slam.dll", "libbemo_slam.dll") if is_win else ("libbemo_slam.so",)
    here = Path(__file__).resolve()
    for parent in here.parents:
        for rel in (
            Path("build/cpp_slam"),
            Path("install/bemo_control/lib"),
            Path("build/bemo_control"),
            Path("build/c_slam"),
        ):
            for name in names:
                cand = parent / rel / name
                if cand.is_file():
                    return cand
    return None


def _bind_lib(lib: ctypes.CDLL) -> ctypes.CDLL:
    c_f_p = ctypes.POINTER(ctypes.c_float)
    c_i8_p = ctypes.POINTER(ctypes.c_int8)
    c_u8_p = ctypes.POINTER(ctypes.c_uint8)
    c_vp = ctypes.c_void_p

    lib.bemo_slam_create.argtypes = [ctypes.POINTER(_CBemoSlamConfig)]
    lib.bemo_slam_create.restype = c_vp
    lib.bemo_slam_destroy.argtypes = [c_vp]
    lib.bemo_slam_destroy.restype = None
    lib.bemo_slam_reset.argtypes = [c_vp]
    lib.bemo_slam_reset.restype = None
    lib.bemo_slam_integrate_scan.argtypes = [
        c_vp, ctypes.c_float, ctypes.c_float, ctypes.c_float, c_f_p, c_f_p, ctypes.c_int32,
    ]
    lib.bemo_slam_integrate_scan.restype = None
    lib.bemo_slam_step.argtypes = [
        c_vp, ctypes.c_float, ctypes.c_float, ctypes.c_float,
        c_f_p, c_f_p, ctypes.c_int32, ctypes.c_int32,
    ]
    lib.bemo_slam_step.restype = _CBemoStepResult
    lib.bemo_slam_export_occupancy.argtypes = [c_vp, c_i8_p]
    lib.bemo_slam_export_occupancy.restype = None
    lib.bemo_slam_to_binary.argtypes = [
        c_i8_p, ctypes.c_int32, ctypes.c_int32, ctypes.c_int32, ctypes.c_int32, c_u8_p,
    ]
    lib.bemo_slam_to_binary.restype = None
    lib.bemo_slam_despeckle.argtypes = [
        c_u8_p, ctypes.c_int32, ctypes.c_int32, ctypes.c_int32, c_u8_p,
    ]
    lib.bemo_slam_despeckle.restype = None
    lib.bemo_slam_inflate.argtypes = [
        c_u8_p, ctypes.c_int32, ctypes.c_int32, ctypes.c_int32, c_u8_p,
    ]
    lib.bemo_slam_inflate.restype = None
    lib.bemo_slam_compute_metrics.argtypes = [
        c_i8_p, ctypes.c_int32, ctypes.c_int32, ctypes.c_float, ctypes.c_int32,
    ]
    lib.bemo_slam_compute_metrics.restype = _CBemoMapMetrics
    lib.bemo_slam_scan_count.argtypes = [c_vp]
    lib.bemo_slam_scan_count.restype = ctypes.c_int32
    return lib


class CSlamBridge:
    """ctypes wrapper around the C++17 (cpp_slam/bemo_slam.cpp, extern "C" ABI) BEMO Mapping & SLAM library."""

    def __init__(self, cfg: SlamConfig, lib_path: str | Path | None = None) -> None:
        resolved = Path(lib_path) if lib_path else find_c_slam_library()
        if resolved is None or not resolved.is_file():
            raise FileNotFoundError(
                "Compiled C++17 SLAM library not found. Build with:\n"
                "  WSL/Linux: colcon build --packages-select bemo_control\n"
                "  Windows:   g++ -O3 -std=c++17 -shared -o build/cpp_slam/bemo_slam.dll "
                "src/bemo_control/cpp_slam/bemo_slam.cpp"
            )
        self.lib_path = resolved
        self._lib = _bind_lib(ctypes.CDLL(str(resolved)))
        self.cfg = cfg
        c_cfg = _CBemoSlamConfig(
            width=cfg.width, height=cfg.height, resolution=cfg.resolution,
            origin_x=cfg.origin_x, origin_y=cfg.origin_y,
            l_occ=cfg.l_occ, l_free=cfg.l_free, l_min=cfg.l_min, l_max=cfg.l_max,
            max_range=cfg.max_range, min_range=cfg.min_range, laser_x=cfg.laser_x,
            occupied_threshold=cfg.occupied_threshold,
            coarse_xy=cfg.coarse_xy, coarse_step_xy=cfg.coarse_step_xy,
            coarse_theta=cfg.coarse_theta, coarse_step_theta=cfg.coarse_step_theta,
            fine_xy=cfg.fine_xy, fine_step_xy=cfg.fine_step_xy,
            fine_theta=cfg.fine_theta, fine_step_theta=cfg.fine_step_theta,
            odom_xy_weight=cfg.odom_xy_weight, odom_theta_weight=cfg.odom_theta_weight,
            scan_stride=cfg.scan_stride,
        )
        self._handle = self._lib.bemo_slam_create(ctypes.byref(c_cfg))
        if not self._handle:
            raise RuntimeError("bemo_slam_create returned NULL")

    def close(self) -> None:
        if getattr(self, "_handle", None):
            self._lib.bemo_slam_destroy(self._handle)
            self._handle = None

    def __del__(self) -> None:
        self.close()

    def reset(self) -> None:
        self._lib.bemo_slam_reset(self._handle)

    @property
    def scan_count(self) -> int:
        return int(self._lib.bemo_slam_scan_count(self._handle))

    def integrate_scan(
        self, pose_x: float, pose_y: float, pose_theta: float,
        angles: np.ndarray, ranges: np.ndarray,
    ) -> None:
        a = np.ascontiguousarray(angles, dtype=np.float32)
        r = np.ascontiguousarray(ranges, dtype=np.float32)
        self._lib.bemo_slam_integrate_scan(
            self._handle, float(pose_x), float(pose_y), float(pose_theta),
            a.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            r.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            int(len(r)),
        )

    def step(
        self, pred_x: float, pred_y: float, pred_theta: float,
        angles: np.ndarray, ranges: np.ndarray, do_match: bool = True,
    ) -> StepResult:
        a = np.ascontiguousarray(angles, dtype=np.float32)
        r = np.ascontiguousarray(ranges, dtype=np.float32)
        res = self._lib.bemo_slam_step(
            self._handle, float(pred_x), float(pred_y), float(pred_theta),
            a.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            r.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            int(len(r)), 1 if do_match else 0,
        )
        return StepResult(
            float(res.x), float(res.y), float(res.theta),
            float(res.match_score), float(res.match_ms), float(res.map_ms),
        )

    def export_occupancy(self) -> np.ndarray:
        occ = np.empty((self.cfg.height, self.cfg.width), dtype=np.int8)
        self._lib.bemo_slam_export_occupancy(
            self._handle, occ.ctypes.data_as(ctypes.POINTER(ctypes.c_int8)),
        )
        return occ

    def to_binary(self, occ: np.ndarray, occupied_threshold: int = 65, unknown_is_obstacle: bool = True) -> np.ndarray:
        occ_c = np.ascontiguousarray(occ, dtype=np.int8)
        out = np.empty_like(occ_c, dtype=np.uint8)
        self._lib.bemo_slam_to_binary(
            occ_c.ctypes.data_as(ctypes.POINTER(ctypes.c_int8)),
            int(occ_c.shape[1]), int(occ_c.shape[0]),
            int(occupied_threshold), 1 if unknown_is_obstacle else 0,
            out.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        )
        return out

    def despeckle(self, binary: np.ndarray, min_neighbors: int = 2) -> np.ndarray:
        b = np.ascontiguousarray(binary, dtype=np.uint8)
        out = np.empty_like(b, dtype=np.uint8)
        self._lib.bemo_slam_despeckle(
            b.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            int(b.shape[1]), int(b.shape[0]), int(min_neighbors),
            out.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        )
        return out

    def inflate(self, binary: np.ndarray, radius_cells: int) -> np.ndarray:
        b = np.ascontiguousarray(binary, dtype=np.uint8)
        out = np.empty_like(b, dtype=np.uint8)
        self._lib.bemo_slam_inflate(
            b.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
            int(b.shape[1]), int(b.shape[0]), int(radius_cells),
            out.ctypes.data_as(ctypes.POINTER(ctypes.c_uint8)),
        )
        return out

    def compute_metrics(self, occ: np.ndarray, occupied_threshold: int = 65) -> MapMetrics:
        occ_c = np.ascontiguousarray(occ, dtype=np.int8)
        m = self._lib.bemo_slam_compute_metrics(
            occ_c.ctypes.data_as(ctypes.POINTER(ctypes.c_int8)),
            int(occ_c.shape[1]), int(occ_c.shape[0]),
            float(self.cfg.resolution), int(occupied_threshold),
        )
        return MapMetrics(
            int(m.known_cells), int(m.free_cells), int(m.occupied_cells),
            float(m.explored_area_m2), float(m.known_percent),
        )
