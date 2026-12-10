#!/usr/bin/env python3
"""Record live C++17 SLAM (bemo_slam_node) in Gazebo + RViz with real CPU & RAM metrics.

Launches bemo_control/cpp_slam_mapping.launch.py, optionally drives the hospital tour
automatically via tools/auto_map_tour.py, and samples live per-process CPU % and RSS
memory (MB) for bemo_slam_node (and total system CPU %) every second from /proc.

Saves:
  - results/cpp_slam_live_metrics.csv
  - results/CPP_SLAM_LIVE_METRICS.md
  (plus map coverage / trajectory metrics from slam_metrics under slam_results/)

Usage in WSL:
  source /opt/ros/jazzy/setup.bash && source install/setup.bash
  python3 tools/record_cpp_slam.py
  python3 tools/record_cpp_slam.py --no-tour          # manual teleop instead of auto_map_tour
  python3 tools/record_cpp_slam.py --duration 120     # stop automatically after 120 s
"""

from __future__ import annotations

import argparse
import csv
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("FASTDDS_BUILTIN_TRANSPORTS", "UDPv4")

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results" / "slam"
CLK_TCK = os.sysconf("SC_CLK_TCK") if hasattr(os, "sysconf") else 100


def _find_pid(substr: str) -> int | None:
    """Find the first Linux PID whose /proc/<pid>/cmdline contains substr."""
    proc = Path("/proc")
    if not proc.is_dir():
        return None
    for entry in proc.iterdir():
        if not entry.name.isdigit():
            continue
        try:
            cmd = (entry / "cmdline").read_bytes().replace(b"\x00", b" ").decode("utf-8", "ignore")
            if substr in cmd and "record_cpp_slam.py" not in cmd:
                return int(entry.name)
        except OSError:
            continue
    return None


def _read_proc_cpu_rss(pid: int) -> tuple[float, float] | None:
    """Return (cpu_seconds, rss_mb) for pid from /proc, or None if exited."""
    try:
        stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
        # comm in parens can contain spaces, so split after the last ')'
        fields = stat[stat.rfind(")") + 2 :].split()
        utime = int(fields[11])
        stime = int(fields[12])
        cpu_s = (utime + stime) / float(CLK_TCK)

        rss_mb = 0.0
        for line in Path(f"/proc/{pid}/status").read_text(encoding="utf-8").splitlines():
            if line.startswith("VmRSS:"):
                rss_mb = int(line.split()[1]) / 1024.0
                break
        return cpu_s, rss_mb
    except (OSError, IndexError, ValueError):
        return None


def _read_sys_cpu() -> tuple[int, int] | None:
    """Return (idle_jiffies, total_jiffies) from /proc/stat."""
    try:
        line = Path("/proc/stat").read_text(encoding="utf-8").splitlines()[0]
        nums = [int(x) for x in line.split()[1:]]
        idle = nums[3] + (nums[4] if len(nums) > 4 else 0)
        return idle, sum(nums)
    except (OSError, IndexError, ValueError):
        return None


def _kill_group(proc: subprocess.Popen | None) -> None:
    if proc is None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGINT)
        proc.wait(timeout=8)
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            proc.wait(timeout=3)
        except Exception:
            pass


def _write_report(samples: list[dict], slam_mode: str, proc_name: str) -> tuple[Path, Path]:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    prefix = "cpp_slam" if slam_mode == "cpp" else "og_slam"
    title = "C++17 SLAM (`bemo_slam_node`)" if slam_mode == "cpp" else "OG SLAM (`slam_toolbox`)"
    csv_path = RESULTS_DIR / f"{prefix}_live_metrics.csv"
    md_path = RESULTS_DIR / f"{prefix.upper()}_LIVE_METRICS.md"

    cols = ["elapsed_s", "slam_cpu_pct", "slam_rss_mb", "sys_cpu_pct"]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(samples)

    if samples:
        cpus = [s["slam_cpu_pct"] for s in samples]
        rams = [s["slam_rss_mb"] for s in samples]
        syss = [s["sys_cpu_pct"] for s in samples]
        dur = samples[-1]["elapsed_s"]
        md = [
            f"# Live {title} Runtime Performance Metrics",
            "",
            f"Sampled at 1 Hz from `/proc` during live Gazebo Harmonic + RViz2 mapping (`{len(samples)}` samples over `{dur:.1f} s`).",
            "",
            "| Metric | Mean | Peak (Max) | Min |",
            "|---|---:|---:|---:|",
            f"| `{proc_name}` CPU (%) | **{sum(cpus)/len(cpus):.2f}%** | {max(cpus):.2f}% | {min(cpus):.2f}% |",
            f"| `{proc_name}` RAM (RSS, MB) | **{sum(rams)/len(rams):.1f} MB** | {max(rams):.1f} MB | {min(rams):.1f} MB |",
            f"| Total System CPU (%) | {sum(syss)/len(syss):.1f}% | {max(syss):.1f}% | {min(syss):.1f}% |",
            "",
            f"Raw time series: `results/{csv_path.name}` (map coverage/trajectory logs in `slam_results/`).",
        ]
    else:
        md = [f"# Live {title} Runtime Performance Metrics", "", f"No samples captured ({proc_name} never started)."]

    md_path.write_text("\n".join(md) + "\n", encoding="utf-8")
    return csv_path, md_path


def main() -> int:
    ap = argparse.ArgumentParser(description="Launch C++17 or OG SLAM Toolbox in Gazebo + RViz and log live CPU/RAM metrics.")
    ap.add_argument("--slam", choices=["cpp", "og"], default="cpp",
                    help="Which SLAM backend to record: cpp (bemo_slam_node) or og (slam_toolbox)")
    ap.add_argument("--scenario", choices=["static", "dynamic", "high_traffic"], default="static")
    ap.add_argument("--no-tour", action="store_true", help="Do not launch tools/auto_map_tour.py (drive manually)")
    ap.add_argument("--no-rviz", action="store_true", help="Disable RViz2")
    ap.add_argument("--headless", action="store_true", help="Run Gazebo headless")
    ap.add_argument("--duration", type=float, default=0.0,
                    help="Max recording duration in seconds (0 = until tour finishes or Ctrl+C)")
    ap.add_argument("--tour-delay", type=float, default=14.0, help="Seconds to wait before starting auto_map_tour")
    ap.add_argument("--dry-run", action="store_true", help="Print commands and exit without launching")
    args = ap.parse_args()

    if args.slam == "cpp":
        pkg, launch_file, proc_name = "bemo_control", "cpp_slam_mapping.launch.py", "bemo_slam_node"
    else:
        pkg, launch_file, proc_name = "robot_workshop", "hospital_mapping.launch.py", "slam_toolbox"

    launch_cmd = [
        "ros2", "launch", pkg, launch_file,
        f"obstacle_scenario:={args.scenario}",
        f"headless:={'true' if args.headless else 'false'}",
        f"rviz:={'false' if (args.no_rviz or args.headless) else 'true'}",
    ]
    tour_cmd = [sys.executable, str(ROOT / "tools" / "auto_map_tour.py")]

    if args.dry_run:
        print("Launch:", " ".join(launch_cmd))
        print("Monitor proc:", proc_name)
        if not args.no_tour:
            print(f"Tour (after {args.tour_delay:.0f}s):", " ".join(tour_cmd))
        return 0

    out_md_name = "CPP_SLAM_LIVE_METRICS.md" if args.slam == "cpp" else "OG_SLAM_LIVE_METRICS.md"
    print("=" * 72)
    print(f"  LIVE SLAM RECORDING & CPU/RAM MONITOR ({args.slam.upper()}: {proc_name})")
    print("  Launch:", " ".join(launch_cmd))
    print(f"  Press Ctrl+C anytime to stop and save results/{out_md_name}")
    print("=" * 72, flush=True)

    launch_proc = subprocess.Popen(launch_cmd, preexec_fn=os.setsid)
    tour_proc: subprocess.Popen | None = None
    samples: list[dict] = []
    t0 = time.time()
    prev_proc_cpu: float | None = None
    prev_sys: tuple[int, int] | None = _read_sys_cpu()
    prev_t = t0

    try:
        while True:
            time.sleep(1.0)
            now = time.time()
            elapsed = now - t0

            if launch_proc.poll() is not None:
                print("\n[info] launch exited.", flush=True)
                break
            if not args.no_tour and tour_proc is None and elapsed >= args.tour_delay:
                print(f"\n[t={elapsed:5.1f}s] starting auto_map_tour.py...", flush=True)
                tour_proc = subprocess.Popen(tour_cmd, preexec_fn=os.setsid)
            if tour_proc is not None and tour_proc.poll() is not None:
                print(f"\n[t={elapsed:5.1f}s] auto_map_tour finished (rc={tour_proc.returncode}).", flush=True)
                break
            if args.duration > 0 and elapsed >= args.duration:
                print(f"\n[t={elapsed:5.1f}s] reached --duration limit.", flush=True)
                break

            pid = _find_pid(proc_name)
            cur_sys = _read_sys_cpu()
            dt = max(1e-3, now - prev_t)
            sys_pct = 0.0
            if cur_sys is not None and prev_sys is not None:
                d_tot = max(1, cur_sys[1] - prev_sys[1])
                d_idle = max(0, cur_sys[0] - prev_sys[0])
                sys_pct = 100.0 * (1.0 - d_idle / d_tot)
            prev_sys = cur_sys
            prev_t = now

            if pid is None:
                prev_proc_cpu = None
                continue
            pr = _read_proc_cpu_rss(pid)
            if pr is None:
                prev_proc_cpu = None
                continue
            cpu_s, rss_mb = pr
            if prev_proc_cpu is not None:
                # single-core normalized % (100% = 1 full core), matching top/htop
                slam_cpu_pct = max(0.0, 100.0 * (cpu_s - prev_proc_cpu) / dt)
                row = {
                    "elapsed_s": round(elapsed, 1),
                    "slam_cpu_pct": round(slam_cpu_pct, 2),
                    "slam_rss_mb": round(rss_mb, 1),
                    "sys_cpu_pct": round(sys_pct, 1),
                }
                samples.append(row)
                print(
                    f"[t={row['elapsed_s']:5.1f}s] {proc_name} (pid {pid}): "
                    f"CPU {row['slam_cpu_pct']:5.2f}% | RAM {row['slam_rss_mb']:5.1f} MB | "
                    f"sys CPU {row['sys_cpu_pct']:4.1f}%",
                    flush=True,
                )
            prev_proc_cpu = cpu_s
    except KeyboardInterrupt:
        print("\n[info] stopping recording...", flush=True)
    finally:
        _kill_group(tour_proc)
        _kill_group(launch_proc)

    csv_path, md_path = _write_report(samples, args.slam, proc_name)
    print("\n" + md_path.read_text(encoding="utf-8"))
    print(f"Saved: {csv_path} & {md_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
