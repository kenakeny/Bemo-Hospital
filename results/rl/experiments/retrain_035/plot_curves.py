"""Training curves for the retrain_035 runs (needs <algo>_s<seed>/*_episodes.csv and *_val.csv).

    python results/rl_experiments/retrain_035/plot_curves.py [run_dir]
Writes results/rl_training_curves_035.png: per algorithm, the rolling return and the rolling success /
collision rate over environment steps, with the validation checks as dots.  Shipped seeds are drawn bold.
"""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
RUN = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE
OUT = HERE.parents[1] / "rl_training_curves_035.png"
SHIPPED = {"ddqn": 7, "ppo": 42}
WIN = 50


def read(p):
    with open(p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def roll(x, n=WIN):
    x = np.asarray(x, dtype=float)
    c = np.cumsum(np.insert(x, 0, 0.0))
    return np.array([(c[i + 1] - c[max(0, i + 1 - n)]) / (i + 1 - max(0, i + 1 - n)) for i in range(len(x))])


fig, axes = plt.subplots(2, 3, figsize=(16, 8))
for row, algo in enumerate(("ddqn", "ppo")):
    ax_r, ax_s, ax_v = axes[row]
    for d in sorted(RUN.glob(algo + "_s*")):
        seed = int(d.name.split("_s")[1])
        ep = read(next(d.glob("*_episodes.csv")))
        val = read(next(d.glob("*_val.csv")))
        step = np.array([float(r["step"]) for r in ep])
        ret = [float(r["return"]) for r in ep]
        succ = [r["outcome"] == "success" for r in ep]
        col = [r["outcome"] == "collision" for r in ep]
        bold = seed == SHIPPED[algo]
        kw = dict(lw=2.2 if bold else 0.9, alpha=1.0 if bold else 0.6,
                  label="seed %d%s" % (seed, " (shipped)" if bold else ""))
        ax_r.plot(step, roll(ret), **kw)
        line, = ax_s.plot(step, 100 * roll(succ), **kw)
        ax_s.plot(step, 100 * roll(col), ls="--", color=line.get_color(), lw=kw["lw"] * 0.7, alpha=kw["alpha"])
        ax_v.plot([float(r["step"]) for r in val], [float(r["succ_pct"]) for r in val], "o-", **kw)
    name = "DDQN" if algo == "ddqn" else "PPO"
    ax_r.set_title("%s: episode return (rolling %d)" % (name, WIN))
    ax_s.set_title("%s: success — / collision -- %% (rolling %d)" % (name, WIN))
    ax_v.set_title("%s: validation success %% (30 episodes)" % name)
    for ax in (ax_r, ax_s, ax_v):
        ax.set_xlabel("environment steps")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
fig.suptitle("BEMO RL training at 0.35 m/s: DDQN 24 LiDAR sectors, PPO 12 sectors (fixed 0.60 m lookahead, slew-limited commands)")
fig.tight_layout()
fig.savefig(OUT, dpi=110)
print("wrote", OUT)
