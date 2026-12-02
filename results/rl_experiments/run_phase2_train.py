"""Phase 2 training runner: trains DDQN 24-sector and PPO 24-sector into results/rl_experiments/ only."""
from __future__ import annotations

import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "results" / "rl_experiments"


def _add_paths() -> None:
    for p in (
        str(ROOT / "src" / "robot_workshop"),
        str(ROOT / "src" / "hospital_obstacles"),
        str(ROOT / "tools"),
    ):
        if p not in sys.path:
            sys.path.insert(0, p)


def _train_worker(algo: str) -> dict:
    _add_paths()
    import train_24sector

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # Override inside each spawned worker so outputs NEVER touch src/bemo_control/models/tuned/
    train_24sector.TUNED_DIR = OUT_DIR
    assert train_24sector.TUNED_DIR.resolve() == OUT_DIR.resolve()
    if algo == "ddqn":
        res = train_24sector._train_ddqn_24()
    elif algo == "ppo":
        res = train_24sector._train_ppo_24()
    else:
        raise ValueError(f"Unknown algo: {algo}")
    return res


def main() -> None:
    _add_paths()
    import torch

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    print(
        f"Phase 2 training start | output={OUT_DIR} | torch={torch.__version__} | "
        f"cuda_avail={torch.cuda.is_available()} | train_device=cpu (train_24sector hardcoded cpu, 4 threads/worker)",
        flush=True,
    )
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(_train_worker, ["ddqn", "ppo"]))
    wall_total = round(time.time() - t0, 1)
    summary = {
        "device": "cpu",
        "cuda_available": bool(torch.cuda.is_available()),
        "wall_total_s": wall_total,
        "results": {r["algo"]: r for r in results},
    }
    (OUT_DIR / "train_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Phase 2 training complete in {wall_total:.1f}s -> {OUT_DIR / 'train_summary.json'}", flush=True)


if __name__ == "__main__":
    main()
