"""Train the RL policies on 8-connected A* (astar8) routes at the test speed (RL_MAX_SPEED = 0.35 m/s) in HospitalRLEnv
(fixed 0.60 m lookahead + delivery_manager slew limiter).  Candidates, selected on validation:
  DDQN 24-sector (30-dim, 2x128) seeds 42, 7   |   PPO 12-sector (18-dim, 2x64, Optuna params) seeds 42, 7, 123

    python results/rl_experiments/retrain_astar8/train_all.py [out_dir]
Each run writes <algo>_s<seed>/<trainer file name>.{npz,pt} plus *_episodes.csv / *_val.csv; the trainer's own name says "24sector" for both.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE
sys.path.insert(0, str(HERE.parents[2] / "tools"))


def one(job):
    algo, seed = job
    import train_24sector as t
    t.TUNED_DIR = OUT / ("%s_s%d" % (algo, seed))
    t.TUNED_DIR.mkdir(parents=True, exist_ok=True)
    if algo == "ddqn":
        return job, t._train_ddqn_24(seed=seed)
    t.FRONT_SECTORS, t.OBS_DIM_24 = 12, 18           # the PPO trainer at the shipped 12-sector resolution
    return job, t._train_ppo_24(seed=seed)


if __name__ == "__main__":
    jobs = [("ddqn", 42), ("ddqn", 7), ("ppo", 42), ("ppo", 7), ("ppo", 123)]
    with ProcessPoolExecutor(len(jobs)) as ex:
        for job, res in ex.map(one, jobs):
            print(job, res, flush=True)
