"""Power estimate and sizing rule for the experiment's analysis plan.

Tables:  uv run --no-project --with numpy --with scipy experiment/procedure/power.py
Pilot:   ... experiment/procedure/power.py pilot SCORES.csv
         (columns condition,product,task,trial,score; prints the noise
         estimates and the sizes they give; see experiment-protocol.md,
         Analysis plan)
Sizing:  ... experiment/procedure/power.py size SIGMA_U SIGMA_V SIGMA_E

Simulates task scores on a 0-1 scale and reports, for each design, the
chance the plan's win rule is met when the model's true advantage over
Anchors is delta. Every number below is an assumption until the pilot
replaces it (experiment-protocol.md, Analysis plan).

Score of one trial, for condition c, product p, task instance t:

    y = mu_c + u[p, c] + v[p, t, c] + e

u: how well condition c's material suits product p (one preparation per
   product, so a bad write-up moves every task on it). SD sigma_u.
v: how well it suits this task on this product. SD sigma_v.
e: trial-to-trial noise of the task agent. SD sigma_e.

Product and task main effects cancel in a paired comparison and are left out.
Every Model arm has its own u and v; the arms share the Anchors baseline.
"""

import csv
import itertools
import sys
from collections import defaultdict

import numpy as np
from scipy import stats

ALPHA = 0.05  # one-sided, per arm; all K arms must win (intersection-union)
K = 3
SIMS = 4000


def simulate(n_products, tasks, trials, delta, su, sv, se, k=K, cross_share=0.5,
             delta_interaction=0.0, rng=None):
    """Return (P[all K arms win], P[one arm wins], P[interaction > 0 wins])."""
    rng = rng or np.random.default_rng(0)
    n_cross = int(round(tasks * cross_share))
    # Anchors baseline, shared by every arm.
    ua = rng.normal(0, su, (SIMS, n_products, 1))
    va = rng.normal(0, sv, (SIMS, n_products, tasks))
    ea = rng.normal(0, se, (SIMS, n_products, tasks, trials)).mean(-1)
    anchors = ua + va + ea
    # The model's advantage, larger on cross-discipline tasks by delta_interaction,
    # with delta its mean over the suite.
    shift = np.full(tasks, delta - delta_interaction * (1 - cross_share))
    shift[:n_cross] += delta_interaction
    wins = np.ones(SIMS, bool)
    one = None
    inter = None
    for arm in range(k):
        um = rng.normal(0, su, (SIMS, n_products, 1))
        vm = rng.normal(0, sv, (SIMS, n_products, tasks))
        em = rng.normal(0, se, (SIMS, n_products, tasks, trials)).mean(-1)
        d = shift + um + vm + em - anchors          # (sims, products, tasks)
        dp = d.mean(-1)                              # product-level difference
        p = stats.ttest_1samp(dp, 0, axis=1, alternative="greater").pvalue
        w = p < ALPHA
        wins &= w
        if arm == 0:
            one = w.mean()
            di = d[:, :, :n_cross].mean(-1) - d[:, :, n_cross:].mean(-1)
            inter = (stats.ttest_1samp(di, 0, axis=1, alternative="greater").pvalue < ALPHA).mean()
    return wins.mean(), one, inter


def selection(n_products, tasks, trials, gap, su, sv, se, k=K, rng=None):
    """P[the arm chosen on the selection set is the truly best one],
    when one arm is better than the other k-1 by gap."""
    rng = rng or np.random.default_rng(1)
    true = np.zeros(k)
    true[0] = gap
    u = rng.normal(0, su, (SIMS, k, n_products, 1))
    v = rng.normal(0, sv, (SIMS, k, n_products, tasks))
    e = rng.normal(0, se, (SIMS, k, n_products, tasks, trials)).mean(-1)
    score = (true[None, :, None, None] + u + v + e).mean((-1, -2))
    return (score.argmax(1) == 0).mean()


# The plan's fixed numbers (experiment-protocol.md, Analysis plan).
DELTA = 0.10          # smallest advantage worth detecting
TASKS = 12            # tasks per product
TRIALS = 2            # trials per task
TARGET = 0.80         # power that every arm wins
ASSUMED = (0.08, 0.15, 0.15)
FLOOR, CAP, STEP = 20, 40, 4
SELECTION = 8


def size(su, sv, se):
    """The sizing rule: noise is the larger of the assumed and the pilot's,
    and the test set is the smallest multiple of STEP from FLOOR to CAP whose
    power reaches TARGET, or CAP."""
    su, sv, se = (max(a, b) for a, b in zip(ASSUMED, (su, sv, se)))
    for n in range(FLOOR, CAP + 1, STEP):
        power = simulate(n, TASKS, TRIALS, DELTA, su, sv, se)[0]
        if power >= TARGET:
            return n, power, (su, sv, se)
    return CAP, power, (su, sv, se)


def estimate(path):
    """Noise from the pilot's scores, by moments of paired differences.

    For each pair of conditions, d = difference of trial means per task:
    sigma_e from the spread of trials within a task, sigma_v from the
    spread of d across tasks within a product, sigma_u from the spread of
    product means of d. Averaged over the pairs; a negative variance is 0.
    """
    y = defaultdict(list)
    for row in csv.DictReader(open(path)):
        y[row["condition"], row["product"], row["task"]].append(float(row["score"]))
    conds = sorted({c for c, _, _ in y})
    cells = sorted({(p, t) for _, p, t in y})
    products = sorted({p for p, _ in cells})
    r = min(len(v) for v in y.values())
    ve = np.mean([np.var(v, ddof=1) for v in y.values()])
    vu, vv = [], []
    for a, b in itertools.combinations(conds, 2):
        d = {pt: np.mean(y[(a, *pt)]) - np.mean(y[(b, *pt)]) for pt in cells}
        within = [np.var([d[pt] for pt in cells if pt[0] == p], ddof=1) for p in products]
        t = np.mean([sum(pt[0] == p for pt in cells) for p in products])
        v2 = np.mean(within) - 2 * ve / r
        u2 = np.var([np.mean([d[pt] for pt in cells if pt[0] == p]) for p in products], ddof=1) \
            - np.mean(within) / t
        vv.append(max(v2, 0) / 2)
        vu.append(max(u2, 0) / 2)
    return float(np.sqrt(np.mean(vu))), float(np.sqrt(np.mean(vv))), float(np.sqrt(ve))


def calls(n_products, tasks, trials, k=K):
    task_calls = n_products * tasks * trials * (3 + k)
    prep_calls = n_products * (1 + 14 + k)
    return task_calls, prep_calls


SCENARIOS = {
    # name: (sigma_u, sigma_v, sigma_e)
    "low noise": (0.05, 0.10, 0.10),
    "assumed": ASSUMED,
    "high noise": (0.12, 0.20, 0.20),
}


def main():
    if sys.argv[1:2] in (["size"], ["pilot"]):
        if sys.argv[1] == "pilot":
            sigmas = estimate(sys.argv[2])
            print("pilot estimate: sigma_u=%.3f sigma_v=%.3f sigma_e=%.3f" % sigmas)
        else:
            sigmas = tuple(map(float, sys.argv[2:5]))
        n, power, used = size(*sigmas)
        print("noise used: sigma_u=%.3f sigma_v=%.3f sigma_e=%.3f" % used)
        print(f"test set: {n} products (power that all {K} arms win: {power:.2f})")
        print(f"selection set: {SELECTION} products")
        print(f"task calls on the test set: {calls(n, TASKS, TRIALS)[0]}")
        return
    print("Power that all K=3 arms beat Anchors (one-sided t, alpha 0.05 each)\n")
    for name, (su, sv, se) in SCENARIOS.items():
        print(f"## {name}: sigma_u={su} sigma_v={sv} sigma_e={se}")
        print("delta  products tasks trials  P(all 3)  P(one arm)  task calls")
        for delta, n, t, r in itertools.product((0.05, 0.10), (8, 12, 16, 20, 24, 32, 40), (TASKS,), (TRIALS,)):
            allk, one, _ = simulate(n, t, r, delta, su, sv, se)
            tc, _ = calls(n, t, r)
            print(f"{delta:5.2f}  {n:8d} {t:5d} {r:6d}  {allk:8.2f}  {one:10.2f}  {tc:10d}")
        print()

    su, sv, se = SCENARIOS["assumed"]
    print("## Where to spend calls (assumed noise, delta 0.10, about 2,900 task calls)")
    print("products tasks trials  P(all 3)")
    for n, t, r in ((8, 20, 3), (12, 20, 2), (16, 15, 2), (16, 10, 3), (20, 12, 2), (24, 10, 2), (40, 12, 1)):
        allk, _, _ = simulate(n, t, r, 0.10, su, sv, se)
        print(f"{n:8d} {t:5d} {r:6d}  {allk:8.2f}   calls {calls(n, t, r)[0]}")
    print()

    print("## Cross- vs single-discipline (assumed noise, delta 0.10, 12 tasks, half cross)")
    print("products  interaction  P(interaction test wins, one arm)")
    for n in (16, 24, 40):
        for di in (0.05, 0.10):
            _, _, inter = simulate(n, 12, 2, 0.10, su, sv, se, delta_interaction=di)
            print(f"{n:8d}  {di:11.2f}  {inter:.2f}")
    print()

    print("## Selection set: P(choose the truly best of 3 arms), 12 tasks, 2 trials")
    print("products  gap   P(correct)")
    for n in (4, 8, 12):
        for gap in (0.05, 0.10):
            print(f"{n:8d}  {gap:4.2f}  {selection(n, 12, 2, gap, su, sv, se):.2f}")


if __name__ == "__main__":
    main()
