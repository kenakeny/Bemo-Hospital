"""Re-train exactly the two shipped policies and check them against src/bemo_control/models/.

    python results/rl_experiments/retrain_035/train_shipped.py [out_dir]

bemo_ddqn.npz = DDQN 24-sector seed 7, bemo_ppo.npz = PPO 12-sector seed 42, both on 4-connected
"astar" training routes at 0.35 m/s (training is deterministic, so the weights match byte for byte).
"""
import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "shipped_repro"
sys.path.insert(0, str(ROOT / "tools"))
JOBS = (("ddqn", 7), ("ppo", 42))


def one(job):
    algo, seed = job
    import rl_env
    import train_24sector as t
    rl_env.ROUTE_ALGORITHM = "astar"
    t.TUNED_DIR = OUT / ("%s_s%d" % (algo, seed))
    t.TUNED_DIR.mkdir(parents=True, exist_ok=True)
    if algo == "ddqn":
        return t._train_ddqn_24(seed=seed)
    t.FRONT_SECTORS, t.OBS_DIM_24 = 12, 18
    return t._train_ppo_24(seed=seed)


def md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


if __name__ == "__main__":
    with ProcessPoolExecutor(len(JOBS)) as ex:
        results = list(ex.map(one, JOBS))
    ok = True
    for (algo, _), res in zip(JOBS, results):
        same = md5(res["path"]) == md5(ROOT / "src" / "bemo_control" / "models" / ("bemo_%s.npz" % algo))
        ok &= same
        print("%-4s %s  %s" % (algo, "MATCHES shipped" if same else "DIFFERS from shipped", res["path"]), flush=True)
    sys.exit(0 if ok else 1)
