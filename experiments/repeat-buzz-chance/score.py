"""T-368. How often would chance pass the repeat-buzz forecast? See plan.md."""
import argparse
import contextlib
import io
import math
import os
import runpy
from collections import Counter
from dataclasses import replace
from itertools import groupby, product
from multiprocessing import Pool
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

HERE = Path(__file__).resolve().parent
S = runpy.run_path(str(HERE.parent / "recheck-repeat-search-history/score.py"))
EPS = 1e-10
BETA = math.log(1.5)
FLAGS = slice(18, 22)  # A's four flags before the cue, among the features of "both"
OBSERVED = .006497115


# ---- published roster, marks and features ----

def load(archive):
    with TemporaryDirectory() as work, contextlib.redirect_stdout(io.StringIO()):
        p = S["parent"](work)
        original, repaired, excluded = p["read"](archive)
        rc, _ = S["sounds"](repaired.keys())
    return p, dict(original=original, repaired=repaired, excluded=excluded), rc


class Rows:
    """The scored minutes of one direction in one encounter, in order."""

    def __init__(self, pair, rows, mark, gates, search):
        self.pair, self.mark, self.gates = pair, mark, gates
        self.j = np.array([r.j for r in rows], int)
        self.x = np.array([r.x for r in rows], float)
        self.y = np.array([r.y for r in rows], int)
        self.f = np.array([(*r.both, *search[r.ra, r.rb]) for r in rows], float)


def prepare(p, tags, rc, shift=0):
    tags = tags.copy()
    moved = {}
    for left, right in p["PAIRS"].values():
        tags[right] = replace(tags[right], t=tags[right].t + 10 * shift)
        moved[left], moved[right] = 0, 1000 * shift
    out = []
    for pair, (left, right) in p["PAIRS"].items():
        for a, b in ((left, right), (right, left)):
            rows, gates = p["screen"](a, b, tags, Counter())
            sound = [(s + moved[b], e + moved[b]) for s, e in rc[b]]
            start = dict(zip(map(int, tags[a].row), map(int, tags[a].t * 100)))
            search = {(r.ra, r.rb): S["history"](sound, start[r.ra]) for r in rows}
            if rows:
                out.append(Rows(pair, rows, tags[a].mark, gates, search))
    return out


# ---- the published model, on arrays ----

def fit(x, y):
    """Newton steps for summed log loss plus 5 times squared slopes."""
    center, sd = x.mean(axis=0), x.std(axis=0)
    sd = np.where(sd < 1e-10, 1., sd)
    d = np.column_stack((np.ones(len(x)), (x - center) / sd))
    w = np.zeros(d.shape[1])
    pen = np.r_[0., np.full(len(w) - 1, 10.)]
    for _ in range(50):
        prob = 1 / (1 + np.exp(-(d @ w)))
        step = np.linalg.solve((d * (prob * (1 - prob))[:, None]).T @ d + np.diag(pen),
                               d.T @ (prob - y) + pen * w)
        w -= step
        if abs(step).max() < 1e-10:
            return lambda z: w[0] + ((z - center) / sd) @ w[1:]
    raise ArithmeticError("no convergence")


def sigmoid(v):
    return np.exp(-np.logaddexp(0., -v))


def loss(y, logit):
    return np.logaddexp(0., (1 - 2 * y) * logit)


# ---- retained rotations ----

class Placements:
    """All retained offsets of each run and every history they can give a minute."""

    def __init__(self, d):
        mark = d.mark
        blocks = [[k for _, k in g] for _, g in
                  groupby(((j - i, i) for i, j in enumerate(d.j)), lambda v: v[0])]
        self.sizes, choices, owner = [], [], {}
        self.rejected = self.mixed = 0
        for n, block in enumerate(blocks):
            start, stop = d.j[block[0]], d.j[block[-1]] + 1
            actual, kept = mark[start:stop], []
            self.mixed += len(set(actual)) > 1
            for offset in range(len(block)):
                proposal = mark[max(start - 2, 0):stop + 2].copy()
                at = start - max(start - 2, 0)
                proposal[at:at + len(block)] = np.roll(actual, -offset)
                ok = all(proposal[j - 2 - start + at:j - start + at].any() == d.gates[j]
                         for j in range(start + 1, stop + 2) if j in d.gates)
                if ok:
                    kept.append(np.roll(actual, -offset))
                self.rejected += not ok
            choices.append(kept)
            self.sizes.append(len(kept))
            owner.update({d.j[k]: (n, i) for i, k in enumerate(block)})
        self.owner = {j: o[0] for j, o in owner.items()}
        self.first, self.keys, self.strides, bits = [], [], [], []
        total = 0
        for j in d.j:
            window = [owner.get(k) for k in range(j - 4, j + 1)]
            runs = sorted({o[0] for o in window if o})
            size = [self.sizes[r] for r in runs]
            stride = [int(np.prod(size[i + 1:])) for i in range(len(size))]
            self.first.append(total)
            self.keys.append(runs)
            self.strides.append(stride)
            for combo in product(*(range(s) for s in size)):
                pick = dict(zip(runs, combo))
                bits.append([choices[o[0]][pick[o[0]]][o[1]] if o else mark[k]
                             for k, o in zip(range(j - 4, j + 1), window)])
            total = len(bits)
        self.bits = np.array(bits, float)
        self.count = np.diff(np.r_[self.first, total])
        self.first = np.array(self.first)
        self.row = np.repeat(np.arange(len(d.j)), self.count)

    def draw(self, rng, n):
        """Index of the variant of every minute (columns) in n joint placements."""
        off = np.column_stack([rng.integers(0, s, n) for s in self.sizes])
        idx = np.tile(self.first, (n, 1))
        for i, (runs, stride) in enumerate(zip(self.keys, self.strides)):
            for r, s in zip(runs, stride):
                idx[:, i] += off[:, r] * s
        return idx


# ---- one panel: recorded or drawn ----

def evaluate(data, places, wide=True):
    """Per pair: gains of all variants, plus recorded and mean rotated scores."""
    pairs = list(dict.fromkeys(d.pair for d in data))
    use = slice(None) if wide else slice(0, 24)
    out = {}
    for pair in pairs:
        train = [d for d in data if d.pair != pair]
        x = np.concatenate([d.f[:, use] for d in train])
        base = fit(x, np.concatenate([d.y for d in train]))
        rate = fit(x, np.concatenate([d.x for d in train]))
        entries = []
        for d, pl in zip(data, places):
            if d.pair != pair:
                continue
            f = d.f[pl.row][:, use]
            f[:, FLAGS] = pl.bits[:, :4]
            c = base(f)
            y = d.y[pl.row]
            lc = loss(y, c)
            lf = loss(y, c + BETA * (pl.bits[:, 4] - sigmoid(rate(f))))
            g = lc - lf
            entries.append((lc[pl.first], g[pl.first],
                            np.add.reduceat(g, pl.first) / pl.count, g, pl))
        out[pair] = entries
    return out


def table(result):
    """Rows are pairs; columns are C, G, mean rotated G, D."""
    m = [[np.concatenate([e[k] for e in entries]).mean() for k in range(3)]
         for entries in result.values()]
    m = np.array(m)
    return np.column_stack((m, m[:, 1] - m[:, 2]))


def gates(t):
    c, g, _, d = t.mean(axis=0)
    drop = (t.sum(axis=0) - t) / 3
    return (bool(g >= .01 * c - EPS), bool(drop[3, 1] > EPS),
            bool((t[:, 3] > EPS).sum() >= 3 and (drop[:, 3] > EPS).all()))


def placed(result, rng, n):
    """Mean gain of each pair (columns) in n joint placements."""
    cols = []
    for entries in result.values():
        total = np.zeros(n)
        size = 0
        for _, g0, _, g, pl in entries:
            for lo in range(0, n, 5000):
                k = min(5000, n - lo)
                total[lo:lo + k] += g[pl.draw(rng, k)].sum(axis=1)
            size += len(g0)
        cols.append(total / size)
    return np.column_stack(cols)


def tail(null, value):
    return (1 + int((null >= value - EPS).sum())) / (len(null) + 1)


# ---- worlds ----

def world(data, logit, rng, stop, copies=1):
    out = []
    for _ in range(copies):
        for d, v in zip(data, logit):
            y = (rng.random(len(v)) < sigmoid(v)).astype(int)
            keep = np.ones(len(y), bool)
            if stop:
                over = False
                for i in range(len(y)):
                    if i and d.j[i] != d.j[i - 1] + 1:
                        over = False
                    keep[i] = not over
                    over |= bool(y[i])
            n = object.__new__(Rows)
            n.pair, n.mark = d.pair, d.mark
            gone = set(d.j[~keep])
            n.gates = {j: v for j, v in d.gates.items() if j not in gone}
            n.j, n.x, n.y, n.f = d.j[keep], d.x[keep], y[keep], d.f[keep]
            out.append(n)
    return out


CONTEXT = {}


def one(job):
    seed, i, ratio, stop, copies = job
    rng = np.random.default_rng([seed, i])
    data = CONTEXT["data"]
    logit = [c + math.log(ratio) * (d.x - q) for d, c, q in zip(data, *CONTEXT["truth"])]
    w = world(data, logit, rng, stop, copies)
    n, starts = sum(len(d.y) for d in w), sum(int(d.y.sum()) for d in w)
    for pair in {d.pair for d in w}:
        x = np.concatenate([d.x for d in w if d.pair == pair])
        if not any(d.y.any() for d in w if d.pair == pair) or len(set(x)) < 2:
            return n, starts, np.nan, 0, 0, 0, np.nan, 1
    places = [Placements(d) for d in w] if stop else CONTEXT["places"] * copies
    try:
        res = evaluate(w, places)
    except (ArithmeticError, np.linalg.LinAlgError):
        return n, starts, np.nan, 0, 0, 0, np.nan, 2
    t = table(res)
    g = t[:, 1].mean()
    p = tail(placed(res, rng, 999).mean(axis=1), g)
    return n, starts, g, *gates(t), p, 0


def setup(archive):
    p, panels, rc = load(archive)
    data = prepare(p, panels["repaired"], rc)
    x = np.concatenate([d.f for d in data])
    c = fit(x, np.concatenate([d.y for d in data]))
    q = fit(x, np.concatenate([d.x for d in data]))
    CONTEXT.update(data=data, places=[Placements(d) for d in data],
                   truth=([c(d.f) for d in data], [sigmoid(q(d.f)) for d in data]))
    return p, panels, rc


def wilson(k, n, z=1.959964):
    m = (k + z * z / 2) / (n + z * z)
    h = z * math.sqrt(k * (n - k) / n + z * z / 4) / (n + z * z)
    return f"{k}/{n} = {100 * k / n:.1f}% ({100 * (m - h):.1f} to {100 * (m + h):.1f})"


def report(label, pool, count, seed, ratio, stop, copies=1):
    r = np.array(pool.map(one, [(seed, i, ratio, stop, copies) for i in range(count)],
                          chunksize=10), float)
    print(f"{label}: minutes {r[:, 0].mean():.1f} returns {r[:, 1].mean():.1f} "
          f"unsupported {int((r[:, 7] == 1).sum())} fit failures {int((r[:, 7] == 2).sum())}")
    print("   all three gates ", wilson(int(r[:, 3:6].all(axis=1).sum()), count))
    print("   gain, omit 259, rotations alone",
          " ".join(f"{100 * r[:, k].mean():.1f}%" for k in (3, 4, 5)))
    print("   placement p<=.05", wilson(int((r[:, 6] <= .05).sum()), count))
    print("   gates and placement", wilson(int((r[:, 3:6].all(axis=1) & (r[:, 6] <= .05)).sum()), count))
    print("   G+ >= recorded  ", wilson(int((r[:, 2] >= OBSERVED - EPS).sum()), count),
          f"mean G+ {np.nanmean(r[:, 2]):+.6f}", flush=True)


def placement(label, data, seed, n, wide=True, show=False):
    places = [Placements(d) for d in data]
    res = evaluate(data, places, wide)
    t = table(res)
    g = t[:, 1]
    null = placed(res, np.random.default_rng(seed), n)
    assert np.allclose(null.mean(axis=0), t[:, 2], atol=6 * null.std() / math.sqrt(n) + 1e-12)
    mean = null.mean(axis=1)
    print(f"{label}: minutes {sum(len(d.y) for d in data)} returns {sum(d.y.sum() for d in data)}"
          f" G {g.mean():+.9f} rotated mean {t[:, 2].mean():+.9f} p {tail(mean, g.mean()):.5f}"
          f" gates {gates(t)}")
    if show:
        print("   runs", sum(len(p.sizes) for p in places), "mixed", sum(p.mixed for p in places),
              "rejected", sum(p.rejected for p in places), "runs with a choice of cue order",
              sum(len(seen) > 1 for d, pl in zip(data, places) for seen in orders(d, pl)))
        print("   placements 5, 50, 95, 99%:", *(f"{v:+.6f}" for v in np.quantile(mean, [.05, .5, .95, .99])),
              "max", f"{mean.max():+.6f}", "share above zero", f"{(mean > 0).mean():.3f}")
        for k, pair in enumerate(res):
            rest = [i for i in range(len(g)) if i != k]
            print(f"   {pair}: G {g[k]:+.6f} p {tail(null[:, k], g[k]):.4f}   without it: "
                  f"G {g[rest].mean():+.6f} p {tail(null[:, rest].mean(axis=1), g[rest].mean()):.4f}")
    return t


def orders(d, pl):
    """Distinct retained cue strings of each run."""
    out = []
    for n, size in enumerate(pl.sizes):
        block = [i for i, j in enumerate(d.j) if pl.owner.get(j) == n]
        step = [dict(zip(pl.keys[i], pl.strides[i]))[n] for i in block]
        out.append({tuple(pl.bits[pl.first[i] + o * s, 4] for i, s in zip(block, step))
                    for o in range(size)})
    return out


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("--reproduce", action="store_true", help="stop after the published numbers")
    args = cli.parse_args()
    p, panels, rc = setup(args.archive)
    data = CONTEXT["data"]
    res = evaluate(data, CONTEXT["places"])
    t = table(res)
    print("pair C+ G+ rotated D+")
    for pair, row in zip(res, t):
        print(pair, *(f"{v:+.9f}" for v in row))
    print("mean", *(f"{v:+.9f}" for v in t.mean(axis=0)), "gates", gates(t))
    assert sum(len(d.y) for d in data) == 392 and sum(d.y.sum() for d in data) == 60
    assert abs(t[:, 1].mean() - .006497) < 1e-6 and abs(t[:, 2].mean() - .003069) < 1e-6
    if args.reproduce:
        return
    print("\nTest 1. Placements of the recorded marks")
    placement("with search history (votes)", data, 20261231, 99999, show=True)
    placement("#5063 model", data, 20261231, 99999, wide=False, show=True)
    for name in ("original", "excluded"):
        placement(name + " marks", prepare(p, panels[name], rc), 20261231, 99999)
    for shift in (-15, 15):
        placement(f"right tags {shift:+d} s", prepare(p, panels["repaired"], rc, shift), 20261231, 99999)
    with Pool(os.cpu_count()) as pool:
        print("\nTest 2. The cue does nothing")
        report("stopping worlds (vote)", pool, 2000, 1, 1, True)
        report("frozen worlds (vote)", pool, 2000, 2, 1, False)
        print("\nTest 3. The cue multiplies the odds")
        for seed, ratio in ((3, 1.5), (4, 2), (5, 3)):
            report(f"odds x{ratio}", pool, 1000, seed, ratio, True)
        for seed, k in ((6, 2), (7, 4), (8, 8), (9, 16)):
            report(f"odds x1.5, {k} times the encounters", pool, 300, seed, 1.5, True, k)


if __name__ == "__main__":
    main()
