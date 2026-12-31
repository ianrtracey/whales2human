"""Checks chosen after the score of T-368. They have no vote. See README.md."""
import os
import runpy
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

S = runpy.run_path(str(Path(__file__).with_name("score.py")))
one, wilson, setup = S["one"], S["wilson"], S["setup"]


def job(args):
    return one(args)


def means(args):
    """Gain and mean rotated gain of one world where the cue does nothing."""
    seed, i, stop = args
    c = S["CONTEXT"]
    w = S["world"](c["data"], c["truth"][0], np.random.default_rng([seed, i]), stop)
    if any(not any(d.y.any() for d in w if d.pair == p) for p in {d.pair for d in w}):
        return np.nan, np.nan
    t = S["table"](S["evaluate"](w, [S["Placements"](d) for d in w]))
    return t[:, 1].mean(), t[:, 2].mean()


def run(pool, label, count, seed, ratio, copies, stop=True):
    r = np.array(pool.map(job, [(seed, i, ratio, stop, copies) for i in range(count)], chunksize=10), float)
    print(label, "returns", f"{r[:, 1].mean():.1f}")
    print("   all three gates", wilson(int(r[:, 3:6].all(axis=1).sum()), count))
    for cut in (.05, .0705):
        print(f"   placement p<={cut}", wilson(int((r[:, 6] <= cut).sum()), count))
    print("   p needed for 5% false alarms", f"{np.nanquantile(r[:, 6], .05):.3f}", flush=True)
    return r


def main():
    setup(Path(sys.argv[1]))
    with Pool(os.cpu_count()) as pool:
        null = run(pool, "cue does nothing", 6000, 101, 1, 1)
        for seed, ratio in ((102, 1.5), (103, 3)):
            r = run(pool, f"odds x{ratio}", 1000, seed, ratio, 1)
            cut = np.nanquantile(null[:, 6], .05)
            print("   found at that p", wilson(int((r[:, 6] <= cut).sum()), 1000))
        for seed, k in ((104, 4), (106, 8), (108, 16)):
            null = run(pool, f"cue does nothing, {k} times the encounters", 400, seed, 1, k)
            r = run(pool, f"odds x1.5, {k} times the encounters", 400, seed + 1, 1.5, k)
            cut = np.nanquantile(null[:, 6], .05)
            print("   found at that p", wilson(int((r[:, 6] <= cut).sum()), 400))
        run(pool, "cue does nothing, roster frozen, 8 times the encounters", 400, 110, 1, 8, False)
        for label, seed, stop in (("stopping", 111, True), ("frozen", 112, False)):
            m = np.array(pool.map(means, [(seed, i, stop) for i in range(4000)], chunksize=20))
            m = m[np.isfinite(m[:, 0])]
            d = m[:, 0] - m[:, 1]
            print(f"cue does nothing, {label}: mean gain {m[:, 0].mean():+.6f} rotated {m[:, 1].mean():+.6f} "
                  f"advantage {d.mean():+.6f} (standard error {d.std() / len(d) ** .5:.6f})")
            print("   advantage >= .003428", wilson(int((d >= .003427737).sum()), len(d)),
                  "  rotated gain >= .003069", wilson(int((m[:, 1] >= .003069378).sum()), len(d)))


if __name__ == "__main__":
    main()
