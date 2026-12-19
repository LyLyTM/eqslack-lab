"""Benchmarks for eqslack-lab.  Run: python3 benchmarks/bench_eqslack.py

Every worst-case number is exact (Fraction) over the enumerated input
class stated in the table header; the offline optimum is the subset-DP
oracle.  Paper marks (Zhou & Li, arXiv:2612.23689): two lengths 2/3,
three lengths <= 3/5, SRPT 1/2, D-benevolent weights 1/4, equal lengths
<= H with arbitrary weights 1/2, lengths <= 2H benevolent 3/10.
"""
import random
import sys
import time
from fractions import Fraction as F
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eqslack_lab.core import (describe, enumerate_inputs, make_jobs,
                              mean_ratio, opt_value, ratio, simulate,
                              worst_ratios)

NAMES = ["fifo", "spt", "lpt", "edf", "srpt", "spt_preempt"]


def table(title):
    print(f"\n== {title} ==")


def show(res, names=NAMES):
    for n in names:
        w, arg = res[n]
        print(f"  {n:16s} worst {str(w):>6s} = {float(w):.4f}   e.g. {describe(arg)}")


def main():
    t0 = time.time()

    table("1. Two lengths, H=10, n=5, releases 0..10 step 2 (mark: 2/3)")
    for lengths in ([3, 6], [4, 9], [6, 9], [7, 9], [2, 15], [9, 14]):
        inputs = enumerate_inputs(10, lengths, [0, 2, 4, 6, 8, 10], 5)
        res = worst_ratios(inputs, 10, NAMES)
        print(f" lengths {lengths} ({len(inputs)} inputs): " +
              "  ".join(f"{n}={res[n][0]}" for n in NAMES))

    table("2. Paper menu {8,12,39}: H=20 (value 2/3) vs H=25 (value 3/5)")
    for H, grid in [(20, [0, 5, 10, 15]), (25, [0, 5, 10, 15, 20])]:
        inputs = enumerate_inputs(H, [8, 12, 39], grid, 5)
        print(f" H={H}, {len(inputs)} inputs")
        show(worst_ratios(inputs, H, NAMES))

    table("3. Regions P / Y / Z (two short lengths + one long), H=10")
    for label, lengths in [("P x+y>=H", [6, 7, 15]), ("Y x+y<=H,y<=2x", [3, 5, 15]),
                           ("Z x+y<H,y>2x", [2, 7, 15])]:
        inputs = enumerate_inputs(10, lengths, [0, 3, 6, 9], 5)
        res = worst_ratios(inputs, 10, NAMES)
        print(f" {label} {lengths}: " +
              "  ".join(f"{n}={res[n][0]}" for n in NAMES))

    table("4. Single length (mark: FIFO optimal, ratio 1)")
    inputs = enumerate_inputs(7, [4], [0, 2, 4, 6, 8], 6)
    show(worst_ratios(inputs, 7, ["fifo", "spt", "srpt", "lpt"]),
         ["fifo", "spt", "srpt", "lpt"])

    table("5. Equal lengths <= H, arbitrary weights (mark: 1/2 exists)")
    rng = random.Random(7)
    inputs = []
    for _ in range(400):
        specs = [(rng.choice([0, 2, 4, 6, 8]), 6, rng.randint(1, 9))
                 for _ in range(6)]
        inputs.append(make_jobs(sorted(specs)))
    show(worst_ratios(inputs, 10, ["fifo", "weight", "density", "srpt"]),
         ["fifo", "weight", "density", "srpt"])

    table("6. D-benevolent weights w(p) nonincreasing (mark: optimum 1/4)")
    for label, wf in [("w=1/p", lambda p: F(1, p)),
                      ("w=1/sqrt-ish step 4/2/1",
                       lambda p: F(4) if p <= 3 else F(2) if p <= 8 else F(1)),
                      ("w flat-ish 3/2", lambda p: F(3) if p <= 5 else F(2))]:
        inputs = enumerate_inputs(10, [2, 5, 12, 25], [0, 4, 8], 5, weights=wf)
        names6 = ["weight", "weight_preempt", "density_preempt", "srpt", "spt"]
        res = worst_ratios(inputs, 10, names6)
        print(f" {label}: " + "  ".join(
            f"{n}={res[n][0]} ({float(res[n][0]):.3f})" for n in names6))

    table("7. Length cap kappa*H, benevolent step weights (kappa=2 mark 3/10)")
    wf = lambda p: F(4) if p <= 3 else F(2) if p <= 8 else F(1)
    for kappa, lengths in [(F(1, 2), [2, 5]), (1, [2, 5, 10]),
                           (2, [2, 5, 10, 20]), (4, [2, 5, 10, 20, 40])]:
        inputs = enumerate_inputs(10, lengths, [0, 4, 8], 5, weights=wf)
        res = worst_ratios(inputs, 10, ["weight", "weight_preempt", "srpt"])
        print(f" kappa={kappa} lengths={lengths}: " +
              "  ".join(f"{n}={res[n][0]} ({float(res[n][0]):.3f})"
                        for n in ["weight", "weight_preempt", "srpt"]))

    table("8. Deliberate waiting (delay until latest start), H=10, {4,9}")
    inputs = enumerate_inputs(10, [4, 9], [0, 2, 4, 6, 8, 10], 5)
    names = ["fifo", "fifo_delay", "spt", "spt_delay", "lpt_delay"]
    show(worst_ratios(inputs, 10, names), names)

    table("9. Value of preemption/restarts, three lengths H=10 {2,3,12}")
    inputs = enumerate_inputs(10, [2, 3, 12], [0, 3, 6, 9], 5)
    names = ["spt", "spt_preempt", "srpt", "fifo", "fifo_preempt"]
    show(worst_ratios(inputs, 10, names), names)

    table("10. All released at 0 (no online uncertainty, greedy still loses)")
    base = enumerate_inputs(10, [3, 6, 11], [0], 7)
    # canonical enumeration sorts by length, which would flatter FIFO;
    # reverse the arrival order inside the batch instead
    inputs = [make_jobs([(j.r, j.p, j.w) for j in reversed(jobs)])
              for jobs in base]
    show(worst_ratios(inputs, 10, NAMES))

    table("11. Worst ratio vs n, H=10 {4,9}, grid step 2")
    for n in (3, 4, 5, 6):
        grid = [0, 2, 4, 6, 8, 10] if n <= 5 else [0, 3, 6, 9]
        inputs = enumerate_inputs(10, [4, 9], grid, n)
        res = worst_ratios(inputs, 10, ["fifo", "spt", "srpt"])
        print(f" n={n} ({len(inputs)} inputs): " +
              "  ".join(f"{k}={res[k][0]}" for k in res))

    table("12. Release-grid fineness, H=10 {4,9}, n=5")
    for grid in ([0, 5, 10], [0, 2, 4, 6, 8, 10], [0, 1, 3, 5, 7, 9]):
        inputs = enumerate_inputs(10, [4, 9], grid, 5)
        res = worst_ratios(inputs, 10, ["fifo", "spt", "srpt"])
        print(f" grid={grid}: " + "  ".join(f"{k}={res[k][0]}" for k in res))

    table("13. Random inputs: mean ratio (H=10, lengths 2..16, n=8)")
    rng = random.Random(11)
    inputs = []
    for _ in range(600):
        specs = sorted((rng.randint(0, 24), rng.randint(2, 16))
                       for _ in range(8))
        inputs.append(make_jobs(specs))
    for n in NAMES:
        print(f"  {n:16s} mean {float(mean_ratio(inputs, 10, n)):.4f}")

    table("14. Hill-climbing adversary vs each policy (H=10, n=6)")
    for name in ["fifo", "spt", "srpt", "lpt"]:
        rng = random.Random(3)
        best, best_specs = None, None
        for restart in range(60):
            specs = sorted((rng.randint(0, 16), rng.choice([2, 3, 5, 9, 14]))
                           for _ in range(6))
            cur = ratio(make_jobs(specs), 10, name)
            for _ in range(120):
                i = rng.randrange(6)
                cand = list(specs)
                cand[i] = (rng.randint(0, 16), rng.choice([2, 3, 5, 9, 14]))
                cand = sorted(cand)
                r = ratio(make_jobs(cand), 10, name)
                if r is not None and (cur is None or r <= cur):
                    specs, cur = cand, r
            if best is None or cur < best:
                best, best_specs = cur, specs
        print(f"  {name:8s} adversary found ratio {best} on {best_specs}")

    table("15. Slack size: H sweep, lengths {4,9}, n=5")
    for H in (2, 5, 10, 20, 40):
        grid = [0, H // 2, H, 3 * H // 2]
        inputs = enumerate_inputs(H, [4, 9], grid, 5)
        res = worst_ratios(inputs, H, ["fifo", "spt", "srpt"])
        print(f" H={H}: " + "  ".join(f"{k}={res[k][0]}" for k in res))

    print(f"\ntotal {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
