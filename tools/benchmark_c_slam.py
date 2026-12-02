#!/usr/bin/env python3
"""Head-to-head performance & accuracy benchmark: Pure C++17 vs Python Environment Mapping & SLAM.

Generates a deterministic hospital exploration trajectory over the real BEMO hospital map
(``src/bemo_control/maps/hospital_map.yaml``), simulates 180-ray 2D LiDAR scans plus realistic
odometry drift, and runs:
  1. Python reference (``PySlam``)
  2. C++17 shared library via ctypes (``CSlamBridge``)
  3. Standalone Pure C++17 CLI (``bemo_slam_cli``, zero Python overhead)

Outputs:
  - ``results/CPP_SLAM_BENCHMARK.md``
  - ``results/cpp_slam_benchmark.csv``
  - ``results/cpp_slam_comparison.png``
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import platform
import struct
import subprocess
import sys
import tempfile
import time
import tracemalloc
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src" / "robot_workshop"))
sys.path.insert(0, str(ROOT / "tools"))

import run_scenarios as rs  # noqa: E402
from robot_workshop.hospital_nav_core import PLACES, plan_route  # noqa: E402
from robot_workshop.py_slam import CSlamBridge, PySlam, SlamConfig  # noqa: E402

RESULTS_DIR = ROOT / "results"
TOUR_PLACES = ("Dock", "Pharmacy", "Ward", "Laboratory", "Reception", "Emergency", "Dock")


def _find_cli_binary() -> Path | None:
    names = ("bemo_slam_cli.exe",) if platform.system() == "Windows" else ("bemo_slam_cli",)
    for rel in (
        Path("build/cpp_slam"),
        Path("install/bemo_control/lib/bemo_control"),
        Path("build/bemo_control"),
        Path("build/c_slam"),
    ):
        for name in names:
            cand = ROOT / rel / name
            if cand.is_file():
                return cand
    return None


def _build_hospital_trace(
    grid: np.ndarray,
    info,
    step_spacing_m: float = 0.25,
    n_rays: int = 180,
    max_range: float = 8.0,
    laser_x: float = 0.30,
    seed: int = 42,
) -> dict:
    """Build ground-truth trajectory, drifted odometry deltas, and 2D LiDAR scans."""
    rng = np.random.default_rng(seed)
    occ_gt = (grid >= 65) | (grid == -1)
    waypoints: list[np.ndarray] = []

    for a, b in zip(TOUR_PLACES[:-1], TOUR_PLACES[1:]):
        res = plan_route(
            grid, info, PLACES[a], PLACES[b],
            radius_m=0.40, unknown_is_obstacle=True,
            authorization=1, smooth=False, algorithm="astar",
        )
        if not res["ok"]:
            raise RuntimeError(f"Failed to plan exploration leg {a} -> {b}: {res.get('reason')}")
        pts = np.asarray(res["path_xy"], dtype=np.float64)
        if waypoints:
            pts = pts[1:]
        waypoints.append(pts)

    full_path = np.vstack(waypoints)
    # Resample at uniform arc-length spacing
    seg_lens = np.hypot(*np.diff(full_path, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg_lens)])
    s_samples = np.arange(0.0, cum[-1], step_spacing_m)
    xs = np.interp(s_samples, cum, full_path[:, 0])
    ys = np.interp(s_samples, cum, full_path[:, 1])
    thetas = np.zeros_like(xs)
    for i in range(len(xs)):
        j = min(i + 1, len(xs) - 1)
        k = max(0, i - 1)
        thetas[i] = math.atan2(ys[j] - ys[k], xs[j] - xs[k])

    gt_poses = np.column_stack([xs, ys, thetas]).astype(np.float32)

    # Simulate 180-ray 2D LiDAR scans over ground-truth hospital occupancy grid
    angles = np.linspace(-math.pi, math.pi, n_rays, endpoint=False, dtype=np.float32)
    samples = np.arange(0.14, max_range + 0.04, 0.04, dtype=np.float32)
    ranges_all = np.empty((len(gt_poses), n_rays), dtype=np.float32)

    h, w = occ_gt.shape
    res_m = float(info.resolution)
    ox, oy = float(info.origin_x), float(info.origin_y)

    for idx, (px, py, pth) in enumerate(gt_poses):
        lx = float(px) + laser_x * math.cos(float(pth))
        ly = float(py) + laser_x * math.sin(float(pth))
        ang = angles + float(pth)
        pts_x = lx + samples[None, :] * np.cos(ang)[:, None]
        pts_y = ly + samples[None, :] * np.sin(ang)[:, None]
        c = np.floor((pts_x - ox) / res_m).astype(np.int32)
        r = np.floor((pts_y - oy) / res_m).astype(np.int32)
        ok = (r >= 0) & (r < h) & (c >= 0) & (c < w)
        hit = np.ones(pts_x.shape, dtype=bool)
        hit[ok] = occ_gt[r[ok], c[ok]]
        any_hit = hit.any(axis=1)
        first = np.where(any_hit, hit.argmax(axis=1), -1)
        rngs = np.where(first >= 0, samples[np.maximum(first, 0)], max_range + 1.0)
        # Small realistic LiDAR range noise (1 cm std) on valid hits
        noise = rng.normal(0.0, 0.01, size=n_rays).astype(np.float32)
        ranges_all[idx] = np.where(rngs < max_range, np.clip(rngs + noise, 0.14, max_range - 0.01), max_range + 1.0)

    # Generate realistic drifted local odometry deltas (systematic + random wheel slip)
    odom_in = np.zeros((len(gt_poses), 3), dtype=np.float32)
    odom_in[0] = gt_poses[0]
    odom_poses = np.zeros_like(gt_poses)
    odom_poses[0] = gt_poses[0]

    for k in range(1, len(gt_poses)):
        dx_w = float(gt_poses[k, 0] - gt_poses[k - 1, 0])
        dy_w = float(gt_poses[k, 1] - gt_poses[k - 1, 1])
        dth = math.atan2(
            math.sin(float(gt_poses[k, 2] - gt_poses[k - 1, 2])),
            math.cos(float(gt_poses[k, 2] - gt_poses[k - 1, 2])),
        )
        c0 = math.cos(float(gt_poses[k - 1, 2]))
        s0 = math.sin(float(gt_poses[k - 1, 2]))
        # Local body-frame delta + realistic odometry drift (1.5% scale bias + small noise)
        dx_loc = (dx_w * c0 + dy_w * s0) * 1.015 + float(rng.normal(0.0, 0.008))
        dy_loc = (-dx_w * s0 + dy_w * c0) + float(rng.normal(0.0, 0.005))
        dth_noisy = dth + 0.0025 + float(rng.normal(0.0, 0.004))
        odom_in[k] = (dx_loc, dy_loc, dth_noisy)

        # Integrate raw odometry for baseline comparison
        cp = math.cos(float(odom_poses[k - 1, 2]))
        sp = math.sin(float(odom_poses[k - 1, 2]))
        odom_poses[k, 0] = odom_poses[k - 1, 0] + dx_loc * cp - dy_loc * sp
        odom_poses[k, 1] = odom_poses[k - 1, 1] + dx_loc * sp + dy_loc * cp
        odom_poses[k, 2] = odom_poses[k - 1, 2] + dth_noisy

    return {
        "gt_poses": gt_poses,
        "odom_in": odom_in,
        "odom_poses": odom_poses,
        "angles": angles,
        "ranges": ranges_all,
        "occ_gt": occ_gt,
    }


def _write_trace_bin(path: Path, cfg: SlamConfig, trace: dict) -> None:
    angles = np.ascontiguousarray(trace["angles"], dtype=np.float32)
    odom_in = np.ascontiguousarray(trace["odom_in"], dtype=np.float32)
    ranges = np.ascontiguousarray(trace["ranges"], dtype=np.float32)
    n_steps, n_rays = ranges.shape
    with open(path, "wb") as f:
        f.write(struct.pack("<iifffii", cfg.width, cfg.height, cfg.resolution, cfg.origin_x, cfg.origin_y, n_steps, n_rays))
        f.write(angles.tobytes())
        for k in range(n_steps):
            f.write(odom_in[k].tobytes())
            f.write(ranges[k].tobytes())


def _pose_rmse(est: np.ndarray, gt: np.ndarray) -> tuple[float, float]:
    pos_err = np.hypot(est[:, 0] - gt[:, 0], est[:, 1] - gt[:, 1])
    ang_err = np.arctan2(np.sin(est[:, 2] - gt[:, 2]), np.cos(est[:, 2] - gt[:, 2]))
    return float(np.sqrt(np.mean(pos_err ** 2))), float(math.degrees(np.sqrt(np.mean(ang_err ** 2))))


def _map_accuracy(occ: np.ndarray, occ_gt: np.ndarray, threshold: int = 65) -> dict:
    known = occ >= 0
    pred_occ = occ >= threshold
    gt_occ = occ_gt & known
    pred_k = pred_occ & known
    tp = int(np.count_nonzero(pred_k & gt_occ))
    fp = int(np.count_nonzero(pred_k & ~gt_occ))
    fn = int(np.count_nonzero(~pred_k & gt_occ))
    tn = int(np.count_nonzero(~pred_k & ~gt_occ & known))
    iou = tp / (tp + fp + fn) if (tp + fp + fn) else 0.0
    f1 = (2 * tp) / (2 * tp + fp + fn) if (2 * tp + fp + fn) else 0.0
    acc = (tp + tn) / (tp + tn + fp + fn) if (tp + tn + fp + fn) else 0.0
    return {"iou": iou, "f1": f1, "cell_acc": acc}


def _run_engine(engine, trace: dict, inflate_r: int = 7) -> dict:
    angles = trace["angles"]
    ranges = trace["ranges"]
    odom_in = trace["odom_in"]
    n_steps = len(odom_in)
    est_poses = np.zeros((n_steps, 3), dtype=np.float32)

    tracemalloc.start()
    t0 = time.perf_counter()
    sum_match_ms = 0.0
    sum_map_ms = 0.0
    est_x, est_y, est_th = float(odom_in[0, 0]), float(odom_in[0, 1]), float(odom_in[0, 2])

    for k in range(n_steps):
        if k == 0:
            px, py, pth = est_x, est_y, est_th
        else:
            dx, dy, dth = float(odom_in[k, 0]), float(odom_in[k, 1]), float(odom_in[k, 2])
            c, s = math.cos(est_th), math.sin(est_th)
            px = est_x + dx * c - dy * s
            py = est_y + dx * s + dy * c
            pth = est_th + dth
        r = engine.step(px, py, pth, angles, ranges[k], do_match=True)
        est_x, est_y, est_th = r.x, r.y, r.theta
        est_poses[k] = (est_x, est_y, est_th)
        sum_match_ms += r.match_ms
        sum_map_ms += r.map_ms

    t_post0 = time.perf_counter()
    occ = engine.export_occupancy()
    if isinstance(engine, PySlam):
        bin_map = PySlam.to_binary(occ, engine.cfg.occupied_threshold, True)
        desp = PySlam.despeckle(bin_map, 2)
        infl = PySlam.inflate(desp, inflate_r)
        met = PySlam.compute_metrics(occ, engine.cfg.resolution, engine.cfg.occupied_threshold)
    else:
        bin_map = engine.to_binary(occ, engine.cfg.occupied_threshold, True)
        desp = engine.despeckle(bin_map, 2)
        infl = engine.inflate(desp, inflate_r)
        met = engine.compute_metrics(occ, engine.cfg.occupied_threshold)
    post_ms = (time.perf_counter() - t_post0) * 1000.0
    total_ms = (time.perf_counter() - t0) * 1000.0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return {
        "steps": n_steps,
        "total_ms": total_ms,
        "match_ms": sum_match_ms,
        "map_ms": sum_map_ms,
        "post_ms": post_ms,
        "ms_per_scan": total_ms / n_steps,
        "hz": n_steps * 1000.0 / total_ms,
        "peak_py_mb": peak_bytes / (1024.0 * 1024.0),
        "est_poses": est_poses,
        "occ": occ,
        "infl": infl,
        "metrics": met,
    }


def _plot_comparison(trace: dict, py_res: dict, c_res: dict, cli_res: dict | None, out_png: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 3, figsize=(16, 5.0))

    # Panel 1: Ground-truth map + trajectories (GT vs Odometry Drift vs C SLAM)
    ax = axes[0]
    gt_img = np.where(trace["occ_gt"], 0.15, 0.92)
    ax.imshow(gt_img, origin="lower", cmap="gray", vmin=0, vmax=1)
    # Convert world poses to grid coords for overlay
    grid_h, grid_w = trace["occ_gt"].shape
    info = trace["info"]
    def _to_rc(poses):
        c = (poses[:, 0] - info.origin_x) / info.resolution
        r = (poses[:, 1] - info.origin_y) / info.resolution
        return c, r
    c_gt, r_gt = _to_rc(trace["gt_poses"])
    c_od, r_od = _to_rc(trace["odom_poses"])
    c_sl, r_sl = _to_rc(c_res["est_poses"])
    ax.plot(c_gt, r_gt, "k--", lw=1.6, label="Ground Truth")
    ax.plot(c_od, r_od, color="#dc2626", lw=1.3, alpha=0.8, label="Raw Odometry (drifted)")
    ax.plot(c_sl, r_sl, color="#0d9488", lw=1.8, label="C++17 (ctypes)")
    ax.set_title("Hospital Trajectory: Odometry Drift vs C++17 SLAM")
    ax.legend(loc="lower right", fontsize=8)
    ax.set_xlim(0, grid_w)
    ax.set_ylim(0, grid_h)

    # Panel 2: Built C++17 Occupancy Grid
    ax2 = axes[1]
    occ = c_res["occ"]
    vis = np.full(occ.shape, 0.55, dtype=np.float32)
    vis[occ >= 0] = 1.0 - (occ[occ >= 0] / 100.0)
    ax2.imshow(vis, origin="lower", cmap="gray", vmin=0, vmax=1)
    ax2.set_title(f"C++17 Occupancy Map ({c_res['metrics'].explored_area_m2:.1f} m² explored)")
    ax2.set_xlim(0, grid_w)
    ax2.set_ylim(0, grid_h)

    # Panel 3: Runtime comparison bar chart (log scale)
    ax3 = axes[2]
    labels = ["Python\n(PySlam)", "C++17\n(ctypes)"]
    vals = [py_res["ms_per_scan"], c_res["ms_per_scan"]]
    colors = ["#ea580c", "#0d9488"]
    if cli_res is not None:
        labels.append("Pure C++17\n(standalone CLI)")
        vals.append(cli_res["ms_per_scan"])
        colors.append("#2563eb")
    bars = ax3.bar(labels, vals, color=colors, width=0.55)
    ax3.set_yscale("log")
    ax3.set_ylabel("Latency per Scan (ms, log scale)")
    ax3.set_title("Per-Scan Mapping + SLAM Latency")
    ax3.grid(True, axis="y", alpha=0.3)
    for bar, v in zip(bars, vals):
        ax3.text(bar.get_x() + bar.get_width() / 2.0, v * 1.15, f"{v:.2f} ms", ha="center", va="bottom", fontsize=9, fontweight="bold")

    fig.suptitle("BEMO Bonus: Pure C++17 vs Python Environment Mapping & Correlative Scan-Matching SLAM", fontsize=12, fontweight="bold")
    fig.tight_layout()
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=140)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description="Benchmark C++17 vs Python Mapping & SLAM on BEMO hospital map.")
    ap.add_argument("--step-spacing", type=float, default=0.35, help="Metres between scans along exploration tour.")
    ap.add_argument("--n-rays", type=int, default=180, help="LiDAR rays per scan.")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    grid, info = rs.read_map(rs.MAP_YAML)
    cfg = SlamConfig(
        width=int(info.width),
        height=int(info.height),
        resolution=float(info.resolution),
        origin_x=float(info.origin_x),
        origin_y=float(info.origin_y),
    )

    print("Building hospital exploration trace...", flush=True)
    trace = _build_hospital_trace(grid, info, step_spacing_m=args.step_spacing, n_rays=args.n_rays, seed=args.seed)
    trace["info"] = info
    n_steps = len(trace["gt_poses"])
    print(f"Trace ready: {n_steps} scans x {args.n_rays} rays over {cfg.width}x{cfg.height} grid ({cfg.resolution} m/cell).", flush=True)

    # 1. Python reference
    py_slam = PySlam(cfg)
    py_res = _run_engine(py_slam, trace)
    print(f"[Python (PySlam)] total={py_res['total_ms']:.1f} ms | {py_res['ms_per_scan']:.2f} ms/scan ({py_res['hz']:.1f} Hz)", flush=True)

    # 2. C++17 via ctypes
    c_slam = CSlamBridge(cfg)
    c_res = _run_engine(c_slam, trace)
    c_slam.close()
    print(f"[C++17 (ctypes)] total={c_res['total_ms']:.1f} ms | {c_res['ms_per_scan']:.2f} ms/scan ({c_res['hz']:.1f} Hz) | speedup={py_res['total_ms']/c_res['total_ms']:.1f}x", flush=True)

    # 3. Standalone Pure C++17 CLI (optional if built)
    cli_res = None
    cli_bin = _find_cli_binary()
    if cli_bin is not None:
        with tempfile.TemporaryDirectory() as td:
            bin_path = Path(td) / "trace.bin"
            _write_trace_bin(bin_path, cfg, trace)
            out = subprocess.check_output([str(cli_bin), str(bin_path), "7"], text=True)
            cli_res = json.loads(out.strip())
            print(f"[Pure C++17 (standalone CLI)] total={cli_res['total_ms']:.1f} ms | {cli_res['ms_per_scan']:.2f} ms/scan ({cli_res['hz']:.1f} Hz) | speedup={py_res['total_ms']/cli_res['total_ms']:.1f}x", flush=True)

    # Accuracy & parity metrics
    odom_pos_rmse, odom_ang_rmse = _pose_rmse(trace["odom_poses"], trace["gt_poses"])
    py_pos_rmse, py_ang_rmse = _pose_rmse(py_res["est_poses"], trace["gt_poses"])
    c_pos_rmse, c_ang_rmse = _pose_rmse(c_res["est_poses"], trace["gt_poses"])
    py_map_acc = _map_accuracy(py_res["occ"], trace["occ_gt"], cfg.occupied_threshold)
    c_map_acc = _map_accuracy(c_res["occ"], trace["occ_gt"], cfg.occupied_threshold)

    pose_diff_m = float(np.max(np.hypot(
        py_res["est_poses"][:, 0] - c_res["est_poses"][:, 0],
        py_res["est_poses"][:, 1] - c_res["est_poses"][:, 1],
    )))
    cell_agree_pct = 100.0 * float(np.mean(py_res["occ"] == c_res["occ"]))

    rows = [
        dict(
            impl="Python (PySlam)",
            steps=n_steps,
            total_ms=round(py_res["total_ms"], 2),
            match_ms=round(py_res["match_ms"], 2),
            map_ms=round(py_res["map_ms"], 2),
            post_ms=round(py_res["post_ms"], 2),
            ms_per_scan=round(py_res["ms_per_scan"], 3),
            hz=round(py_res["hz"], 1),
            speedup_vs_py=1.0,
            pos_rmse_m=round(py_pos_rmse, 4),
            ang_rmse_deg=round(py_ang_rmse, 2),
            map_cell_acc_pct=round(py_map_acc["cell_acc"] * 100.0, 2),
            map_f1=round(py_map_acc["f1"], 4),
            explored_m2=round(py_res["metrics"].explored_area_m2, 2),
        ),
        dict(
            impl="C++17 (ctypes)",
            steps=n_steps,
            total_ms=round(c_res["total_ms"], 2),
            match_ms=round(c_res["match_ms"], 2),
            map_ms=round(c_res["map_ms"], 2),
            post_ms=round(c_res["post_ms"], 2),
            ms_per_scan=round(c_res["ms_per_scan"], 3),
            hz=round(c_res["hz"], 1),
            speedup_vs_py=round(py_res["total_ms"] / c_res["total_ms"], 1),
            pos_rmse_m=round(c_pos_rmse, 4),
            ang_rmse_deg=round(c_ang_rmse, 2),
            map_cell_acc_pct=round(c_map_acc["cell_acc"] * 100.0, 2),
            map_f1=round(c_map_acc["f1"], 4),
            explored_m2=round(c_res["metrics"].explored_area_m2, 2),
        ),
    ]
    if cli_res is not None:
        rows.append(
            dict(
                impl="Pure C++17 (standalone CLI)",
                steps=n_steps,
                total_ms=round(cli_res["total_ms"], 2),
                match_ms=round(cli_res["match_ms"], 2),
                map_ms=round(cli_res["map_ms"], 2),
                post_ms=round(cli_res["post_ms"], 2),
                ms_per_scan=round(cli_res["ms_per_scan"], 3),
                hz=round(cli_res["hz"], 1),
                speedup_vs_py=round(py_res["total_ms"] / cli_res["total_ms"], 1),
                pos_rmse_m=round(c_pos_rmse, 4),
                ang_rmse_deg=round(c_ang_rmse, 2),
                map_cell_acc_pct=round(c_map_acc["cell_acc"] * 100.0, 2),
                map_f1=round(c_map_acc["f1"], 4),
                explored_m2=round(cli_res["explored_area_m2"], 2),
            )
        )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / "cpp_slam_benchmark.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    _plot_comparison(trace, py_res, c_res, cli_res, RESULTS_DIR / "cpp_slam_comparison.png")

    md = [
        "# Bonus: Pure C++17 vs Python Environment Mapping & SLAM Benchmark",
        "",
        f"> **Testbed:** Full hospital exploration tour (`{' → '.join(TOUR_PLACES)}`), `{n_steps}` scans × `{args.n_rays}` rays over `{cfg.width}×{cfg.height}` grid (`{cfg.resolution:.2f} m/cell`), with synthetic odometry drift + 1 cm LiDAR noise. Both implementations execute the exact same log-odds Bresenham raycaster, 2-stage coarse-to-fine correlative scan matcher, `int8` OccupancyGrid export, despeckle, and 7-cell obstacle inflation.",
        "",
        "## 1. Performance Comparison",
        "",
        "| Implementation | Total (ms) | Scan Match (ms) | Raycast Map (ms) | Post-Process (ms) | ms / Scan | Throughput (Hz) | Speedup vs Python |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        md.append(
            f"| `{r['impl']}` | {r['total_ms']:.2f} | {r['match_ms']:.2f} | {r['map_ms']:.2f} | "
            f"{r['post_ms']:.2f} | {r['ms_per_scan']:.3f} | {r['hz']:.1f} | **{r['speedup_vs_py']:.1f}×** |"
        )
    md.extend([
        "",
        "## 2. Localization & Mapping Accuracy (vs Ground-Truth `hospital_map.yaml`)",
        "",
        "| Method | Position RMSE (m) | Heading RMSE (°) | Explored Area (m²) | Cell Accuracy (%) | Obstacle F1 |",
        "|---|---:|---:|---:|---:|---:|",
        f"| `Raw Odometry (no SLAM)` | {odom_pos_rmse:.4f} | {odom_ang_rmse:.2f} | — | — | — |",
        f"| `Python (PySlam)` | {py_pos_rmse:.4f} | {py_ang_rmse:.2f} | {py_res['metrics'].explored_area_m2:.2f} | {py_map_acc['cell_acc']*100:.2f}% | {py_map_acc['f1']:.4f} |",
        f"| `C++17 (ctypes)` | {c_pos_rmse:.4f} | {c_ang_rmse:.2f} | {c_res['metrics'].explored_area_m2:.2f} | {c_map_acc['cell_acc']*100:.2f}% | {c_map_acc['f1']:.4f} |",
        "",
        "## 3. Numerical Parity (C++17 vs Python)",
        "",
        f"- **Exact OccupancyGrid cell agreement:** `{cell_agree_pct:.2f}%`",
        f"- **Max trajectory divergence across all {n_steps} poses:** `{pose_diff_m*100:.2f} cm` (float32 vs float64 rounding in tie-breaking)",
        f"- **Odometry drift reduction:** Position RMSE dropped from `{odom_pos_rmse:.3f} m` (raw odometry) to `{c_pos_rmse:.3f} m` (`{(1.0 - c_pos_rmse/max(odom_pos_rmse, 1e-6))*100:.1f}%` reduction).",
        "",
        "![C++17 vs Python Mapping & SLAM Comparison](cpp_slam_comparison.png)",
        "",
    ])
    (RESULTS_DIR / "CPP_SLAM_BENCHMARK.md").write_text("\n".join(md), encoding="utf-8")
    print(f"Saved {RESULTS_DIR / 'CPP_SLAM_BENCHMARK.md'} and {RESULTS_DIR / 'cpp_slam_comparison.png'}", flush=True)


if __name__ == "__main__":
    main()
