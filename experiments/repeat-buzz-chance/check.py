"""Second calculation for T-368. Written from plan.md, does not import score.py.

It shares only the R decoder and repair of #5063 and the sound table of #3107.
Minutes are found from A, fits use SciPy, and histories are counted as weights of
the 32 possible five-minute strings instead of a list of rotated rows.
"""
import csv
import gzip
import io
import contextlib
import math
import runpy
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

EXP = Path(__file__).resolve().parents[1]
PAIRS = {"241": ("241a", "241b"), "245": ("244a", "245a"),
         "255": ("255b", "255c"), "259": ("259a", "259b")}
LOG15 = math.log(1.5)


def whole(tag, edge):
    span = range(edge - 5, edge)
    return (5 <= edge < len(tag.t) and all(tag.base[k] for k in span)
            and all(math.isfinite(tag.stroke[k]) and math.isfinite(tag.mark[k]) for k in span)
            and all(math.isfinite(tag.z[k]) for k in range(edge - 5, edge + 1)))


def motion(tag, edge):
    z = [float(tag.z[k]) for k in range(edge - 5, edge + 1)]
    s = [float(tag.stroke[k]) for k in range(edge - 5, edge)]
    step = [b - a for a, b in zip(z, z[1:])]
    return [z[-1], math.log(1 + max(z[-1], 0)), step[-1], abs(step[-1]), z[-1] - z[0],
            sum(map(abs, step)), s[-1], sum(s) / 5]


def search(rc, edge):
    lo = edge - 180000
    before = [(a, b) for a, b in rc if a < edge]
    starts = {a for a, _ in before if a >= lo}
    # Union of the marked time as the measure of elementary intervals.
    cuts = sorted({lo, edge} | {min(max(v, lo), edge) for ab in before for v in ab})
    live = sum(hi - at for at, hi in zip(cuts, cuts[1:])
               if any(a <= at and b >= hi for a, b in before if b > lo))
    return [len(starts), (edge - max(starts, default=lo)) / 1000, live / 1000]


def minutes(A, B, rc):
    """From each A minute find the B boundary that has it as its latest source."""
    rows, gate = [], {}
    tb = list(B.t)
    for j in range(len(A.t)):
        end = A.t[j] + 600
        i = bisect_left(tb, end + 300)
        if i >= len(tb) or tb[i] >= end + 900:
            continue
        if not (whole(B, i) and B.z[i] >= 20 and not any(B.mark[i - 3:i])
                and whole(A, j + 1) and B.base[i] and math.isfinite(B.mark[i])):
            continue
        gate[j] = bool(A.mark[j - 1] or A.mark[j - 2])
        if gate[j]:
            mb, ma = motion(B, i), motion(A, j + 1)
            lag = (tb[i] - end) / 10
            fixed = mb + [B.mark[i - 5], B.mark[i - 4]] + ma
            rest = [abs(mb[0] - ma[0]), lag] + search(rc, int(A.t[j]) * 100)
            rows.append((j, int(B.mark[i]), fixed, rest))
    return rows, gate


def strings(js, gate, mark):
    """Weight of each five-minute string of A at each scored minute, and run data."""
    runs, last = [], None
    for j in js:
        if last is None or j != last + 1:
            runs.append([])
        runs[-1].append(j)
        last = j
    allowed, home = [], {}
    for n, run in enumerate(runs):
        good = []
        for k in range(len(run)):
            new = {j: mark[run[(i + k) % len(run)]] for i, j in enumerate(run)}
            look = lambda v: new.get(v, mark[v])
            if all(bool(look(j - 1) or look(j - 2)) == g for j, g in gate.items()
                   if run[0] < j <= run[-1] + 2):
                good.append(new)
        allowed.append(good)
        home.update(dict.fromkeys(run, n))
    weights = []
    for j in js:
        window = range(j - 4, j + 1)
        touch = sorted({home[v] for v in window if v in home})
        tally = Counter()
        for pick in product(*(allowed[n] for n in touch)):
            chosen = dict(zip(touch, pick))
            tally[tuple(int(chosen[home[v]][v] if v in home else mark[v]) for v in window)] += 1
        total = sum(tally.values())
        weights.append({s: c / total for s, c in tally.items()})
    return weights, allowed


def ridge(x, y):
    mean, sd = x.mean(0), x.std(0)
    sd[sd < 1e-10] = 1
    d = np.column_stack(((x - mean) / sd, np.ones(len(x))))
    pen = np.r_[np.full(x.shape[1], 5.), 0]

    def f(w):
        v = d @ w
        return (np.logaddexp(0, v) - y * v).sum() + pen @ w ** 2

    def df(w):
        return d.T @ (1 / (1 + np.exp(-d @ w)) - y) + 2 * pen * w

    def ddf(w):
        m = 1 / (1 + np.exp(-d @ w))
        return d.T @ ((m * (1 - m))[:, None] * d) + np.diag(2 * pen)

    r = minimize(f, np.zeros(d.shape[1]), jac=df, hess=ddf, method="trust-exact",
                 options={"gtol": 1e-9, "maxiter": 200})
    assert abs(df(r.x)).max() < 1e-6
    return lambda z: np.column_stack(((z - mean) / sd, np.ones(len(z)))) @ r.x


def vector(row, bits):
    return row[2] + list(bits[:4]) + row[3]


def score(data):
    """data: list of (pair, mark, rows, gate). Returns table and everything to redraw."""
    full = {}
    for pair in PAIRS:
        train = [(r, m) for q, m, rows, _ in data if q != pair for r in rows]
        x = np.array([vector(r, m[r[0] - 4:r[0] + 1]) for r, m in train], float)
        fc = ridge(x, np.array([r[1] for r, _ in train], float))
        fq = ridge(x, np.array([m[r[0]] for r, m in train], float))
        got, base, avg, keep = [], [], [], []
        for q, mark, rows, gate in data:
            if q != pair:
                continue
            weights, allowed = strings([r[0] for r in rows], gate, mark)
            flat = [(k, s) for k, w in enumerate(weights) for s in w]
            z = np.array([vector(rows[k], s) for k, s in flat], float)
            v, p = fc(z), 1 / (1 + np.exp(-fq(z)))
            sign = np.array([1 - 2 * rows[k][1] for k, _ in flat])
            x1 = np.array([s[4] for _, s in flat])
            c = np.logaddexp(0, sign * v)
            g = dict(zip(flat, c - np.logaddexp(0, sign * (v + LOG15 * (x1 - p)))))
            c = dict(zip(flat, c))
            for k, r in enumerate(rows):
                real = tuple(int(b) for b in mark[r[0] - 4:r[0] + 1])
                got.append(g[k, real])
                base.append(c[k, real])
                avg.append(sum(w * g[k, s] for s, w in weights[k].items()))
            keep.append((mark, [r[0] for r in rows], allowed, g))
        full[pair] = (np.mean(base), np.mean(got), np.mean(avg), keep, len(got))
    return full


def passes(full):
    c, g, m = (np.array([v[k] for v in full.values()]) for k in range(3))
    d = g - m
    without = [(d.sum() - v) / 3 for v in d]
    return (g.mean() >= .01 * c.mean() - 1e-10 and g[:3].mean() > 1e-10
            and (d > 1e-10).sum() >= 3 and min(without) > 1e-10)


def main():
    archive = Path(sys.argv[1])
    old = runpy.run_path(str(EXP / "repeat-eligibility/score.py"))
    with contextlib.redirect_stdout(io.StringIO()):
        tags = old["read"](archive)[1]
    rc = defaultdict(list)
    with gzip.open(EXP / "dc-blackfish-audit/extract/s2648r_audit_rc_buzz.csv.gz", "rt") as f:
        for r in csv.DictReader(f):
            if r["label"] == "RC":
                try:
                    at = round(float(r["GMTtime"]) * 1000)
                except ValueError:
                    continue
                try:
                    size = max(round(float(r["duration"]) * 1000), 0)
                except ValueError:
                    size = 0
                rc[r["ind"][5:]].append((at, at + size))
    data = []
    for pair, (l, r) in PAIRS.items():
        for a, b in ((l, r), (r, l)):
            rows, gate = minutes(tags[a], tags[b], rc[b])
            data.append((pair, tags[a].mark, rows, gate))
    n = sum(len(d[2]) for d in data)
    full = score(data)
    g = np.mean([v[1] for v in full.values()])
    print("minutes", n, "returns", sum(r[1] for d in data for r in d[2]),
          "G+", f"{g:+.9f}", "rotated", f"{np.mean([v[2] for v in full.values()]):+.9f}",
          "gates", bool(passes(full)))
    assert n == 392 and abs(g - .006497115) < 1e-8

    rng = np.random.default_rng(777)
    draws, hit = 20000, 0
    for _ in range(draws):
        value = 0
        for *_, keep, size in full.values():
            total = 0
            for mark, js, allowed, gain in keep:
                new = {}
                for good in allowed:
                    new.update(good[rng.integers(len(good))])
                for k, j in enumerate(js):
                    total += gain[k, tuple(int(new.get(v, mark[v])) for v in range(j - 4, j + 1))]
            value += total / size / 4
        hit += value >= g - 1e-10
    p = (1 + hit) / (1 + draws)
    print("placement p", f"{p:.5f}", "standard error", f"{math.sqrt(p * (1 - p) / draws):.5f}")

    x = np.array([vector(r, m[r[0] - 4:r[0] + 1]) for _, m, rows, _ in data for r in rows], float)
    truth = 1 / (1 + np.exp(-ridge(x, np.array([r[1] for d in data for r in d[2]], float))(x)))
    rng, yes, bad = np.random.default_rng(778), 0, 0
    for _ in range(500):
        at, w = 0, []
        for pair, mark, rows, gate in data:
            kept, blocked, last = [], False, None
            gate = dict(gate)
            for r in rows:
                if last is None or r[0] != last + 1:
                    blocked = False
                last = r[0]
                y = int(rng.random() < truth[at])
                at += 1
                if blocked:
                    del gate[r[0]]
                    continue
                kept.append((r[0], y, r[2], r[3]))
                blocked = bool(y)
            w.append((pair, mark, kept, gate))
        if any(not any(r[1] for d in w if d[0] == q for r in d[2])
               or len({d[1][r[0]] for d in w if d[0] == q for r in d[2]}) < 2 for q in PAIRS):
            bad += 1
            continue
        yes += passes(score(w))
    print("stopping worlds that pass the gates", f"{yes}/500", "unsupported", bad)


if __name__ == "__main__":
    main()
