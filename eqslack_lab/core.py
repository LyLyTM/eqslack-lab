"""Equal-slack online throughput scheduling: exact oracle + online policies.

Model (Zhou & Li, arXiv:2612.23689): one machine, every job has the same
slack H.  A job released at r with length p and weight w may start (or
restart from scratch after an interruption) at any time in [r, r+H]; an
attempt started at t succeeds iff it runs uninterrupted on [t, t+p).
Reward is the total weight of completed jobs.  All arithmetic is exact
(fractions.Fraction) so worst-case ratios over enumerated inputs are
exact rationals, not float approximations.
"""
from fractions import Fraction
from itertools import product

F = Fraction


def _num(x):
    """Exact number, kept as int when integral (much faster than Fraction)."""
    f = F(x)
    return f.numerator if f.denominator == 1 else f


class Job:
    __slots__ = ("r", "p", "w", "idx")

    def __init__(self, r, p, w=1, idx=0):
        self.r, self.p, self.w, self.idx = _num(r), _num(p), _num(w), idx

    @property
    def latest(self):
        return self.r  # placeholder, replaced by latest_start(H)

    def latest_start(self, H):
        return self.r + _num(H)

    def __repr__(self):
        return f"Job(r={self.r},p={self.p},w={self.w},#{self.idx})"


def make_jobs(specs):
    """specs: iterable of (r, p) or (r, p, w).  Indices follow input order."""
    jobs = []
    for i, s in enumerate(specs):
        jobs.append(Job(s[0], s[1], s[2] if len(s) > 2 else 1, i))
    return jobs


# ---------------------------------------------------------------- oracle
_OPT_CACHE = {}
_SIM_CACHE = {}


def _spec_key(jobs, H):
    return (_num(H), tuple((j.r, j.p, j.w) for j in jobs))


def opt_value(jobs, H):
    key = _spec_key(jobs, H)
    if key in _OPT_CACHE:
        return _OPT_CACHE[key]
    val = _opt_value_uncached(jobs, H)
    _OPT_CACHE[key] = val
    return val


def _opt_value_uncached(jobs, H):
    """Exact offline optimum via subset DP.

    dp[mask] = earliest finishing time of a feasible schedule completing
    exactly the jobs in mask (successful attempts never need restarts, so
    an optimal schedule is a nonpreemptive order; earliest-start greedy
    is optimal for a fixed order).  Answer: max weight over feasible
    masks.  Exact for n <= ~16.
    """
    H = _num(H)
    n = len(jobs)
    INF = None
    dp = [INF] * (1 << n)
    dp[0] = 0
    weight = [0] * (1 << n)
    for mask in range(1 << n):
        for j in range(n):
            if mask & (1 << j):
                weight[mask] = weight[mask & ~(1 << j)] + jobs[j].w
                break
    best = 0
    for mask in range(1 << n):
        t = dp[mask]
        if t is None:
            continue
        if weight[mask] > best:
            best = weight[mask]
        for j in range(n):
            if mask & (1 << j):
                continue
            start = max(t, jobs[j].r)
            if start <= jobs[j].r + H:
                fin = start + jobs[j].p
                nm = mask | (1 << j)
                if dp[nm] is None or fin < dp[nm]:
                    dp[nm] = fin
    return best


def opt_schedule(jobs, H):
    """One optimal order (list of job indices) via the same DP + parents."""
    H = _num(H)
    n = len(jobs)
    dp = [None] * (1 << n)
    par = [None] * (1 << n)
    dp[0] = 0
    weight = [0] * (1 << n)
    for mask in range(1, 1 << n):
        j = (mask & -mask).bit_length() - 1
        weight[mask] = weight[mask & ~(1 << j)] + jobs[j].w
    for mask in range(1 << n):
        t = dp[mask]
        if t is None:
            continue
        for j in range(n):
            if mask & (1 << j):
                continue
            start = max(t, jobs[j].r)
            if start <= jobs[j].r + H:
                fin = start + jobs[j].p
                nm = mask | (1 << j)
                if dp[nm] is None or fin < dp[nm]:
                    dp[nm] = fin
                    par[nm] = (mask, j)
    best_mask = max((m for m in range(1 << n) if dp[m] is not None),
                    key=lambda m: (weight[m], -dp[m]))
    order = []
    m = best_mask
    while m:
        pm, j = par[m]
        order.append(j)
        m = pm
    return list(reversed(order))


# ------------------------------------------------------------- simulator
# A policy is a priority rule evaluated at decision events (releases and
# completions; plus latest-start expiries for delaying policies).
#   key(job, t, H) -> sort key, smaller = run first
#   preemptive: may interrupt the incumbent when a waiting job wins
#   delay: idle until the chosen job's latest start (or next release)
class Policy:
    def __init__(self, name, key, preemptive=False, delay=False,
                 switch=None):
        self.name, self.key = name, key
        self.preemptive, self.delay, self.switch = preemptive, delay, switch


def _fifo(j, t, H):
    return (j.r, j.idx)


def _spt(j, t, H):
    return (j.p, j.r, j.idx)


def _lpt(j, t, H):
    return (-j.p, j.r, j.idx)


def _edf(j, t, H):  # earliest latest-start (= earliest release, equal slack)
    return (j.r + H, j.p, j.idx)


def _weight(j, t, H):
    return (-j.w, j.r, j.idx)


def _density(j, t, H):
    return (-j.w / j.p, j.r, j.idx)


def _finish(j, t, H):  # earliest projected finish if started now
    return (t + j.p, j.r, j.idx)


POLICIES = {
    "fifo": Policy("fifo", _fifo),
    "spt": Policy("spt", _spt),
    "lpt": Policy("lpt", _lpt),
    "edf": Policy("edf", _edf),
    "weight": Policy("weight", _weight),
    "density": Policy("density", _density),
    "finish": Policy("finish", _finish),
    "fifo_preempt": Policy("fifo_preempt", _fifo, preemptive=True),
    "spt_preempt": Policy("spt_preempt", _spt, preemptive=True),
    "weight_preempt": Policy("weight_preempt", _weight, preemptive=True),
    "density_preempt": Policy("density_preempt", _density, preemptive=True),
    # SRPT as defined in the paper: switch iff a waiting job's full length
    # is < incumbent's remaining work; ties keep the incumbent.
    "srpt": Policy("srpt", _spt, preemptive=True,
                   switch=lambda inc_rem, cand: cand.p < inc_rem),
    "fifo_delay": Policy("fifo_delay", _fifo, delay=True),
    "spt_delay": Policy("spt_delay", _spt, delay=True),
    "lpt_delay": Policy("lpt_delay", _lpt, delay=True),
}


def simulate(jobs, H, policy):
    """Event-driven simulation.  Returns (reward, completed_indices).

    Events: releases, incumbent completion, and (for delay policies)
    latest-start times.  At an event, completions are credited first,
    then the release batch is revealed, then the policy decides -- the
    paper's event order.
    """
    H = _num(H)
    if isinstance(policy, str):
        ckey = (policy,) + _spec_key(jobs, H)
        if ckey in _SIM_CACHE:
            return _SIM_CACHE[ckey]
        policy = POLICIES[policy]
    else:
        ckey = None
    pending = sorted(jobs, key=lambda j: (j.r, j.idx))
    waiting = []          # released, unfinished, not running
    incumbent = None      # (job, start)
    done = []
    t = 0
    pi = 0
    wake = None
    guard = 0
    while True:
        guard += 1
        if guard > 100000:
            raise RuntimeError("simulation did not terminate")
        # next event time
        nxt = []
        if pi < len(pending):
            nxt.append(pending[pi].r)
        if incumbent is not None:
            nxt.append(incumbent[1] + incumbent[0].p)
        if wake is not None:
            nxt.append(wake)
        if not nxt:
            break
        t = max(t, min(x for x in nxt if x >= t) if any(x >= t for x in nxt)
                else t)
        # 1. completion
        if incumbent is not None and incumbent[1] + incumbent[0].p <= t:
            done.append(incumbent[0])
            incumbent = None
        # 2. releases
        while pi < len(pending) and pending[pi].r <= t:
            waiting.append(pending[pi])
            pi += 1
        # drop expired waiting jobs (latest start passed)
        waiting = [j for j in waiting if t <= j.r + H]
        if not waiting and incumbent is None and pi >= len(pending):
            break
        # 3. decide
        if waiting:
            cand = min(waiting, key=lambda j: policy.key(j, t, H))
            if incumbent is None:
                if policy.delay and t < cand.r + H and pi < len(pending):
                    wake = min(pending[pi].r, cand.r + H)
                    if wake > t:
                        continue  # idle until next release / latest start
                wake = None
                waiting.remove(cand)
                incumbent = (cand, t)
            elif policy.preemptive:
                inc_job, inc_start = incumbent
                rem = inc_start + inc_job.p - t
                if policy.switch is not None:
                    do = policy.switch(rem, cand)
                else:
                    do = policy.key(cand, t, H) < policy.key(inc_job, t, H)
                if do:
                    # interrupted job returns to waiting if still startable
                    if t <= inc_job.r + H:
                        waiting.append(inc_job)
                    waiting.remove(cand)
                    incumbent = (cand, t)
        # if idle with only future releases, loop advances t
    out = (sum((j.w for j in done), 0), [j.idx for j in done])
    if ckey is not None:
        _SIM_CACHE[ckey] = out
    return out


def ratio(jobs, H, policy):
    opt = opt_value(jobs, H)
    if opt == 0:
        return None
    got, _ = simulate(jobs, H, policy)
    return F(got) / opt


# ------------------------------------------------------------ enumeration
def enumerate_inputs(H, lengths, release_grid, n, weights=None):
    """All inputs of n jobs, canonicalised (sorted by (r,p,w)), deduped.

    weights: None (unit) or a function p -> w (D-benevolent style).
    """
    types = []
    for r in release_grid:
        for p in lengths:
            w = weights(p) if weights else 1
            types.append((_num(r), _num(p), _num(w)))
    seen = set()
    out = []
    for combo in product(types, repeat=n):
        canon = tuple(sorted(combo))
        if canon in seen:
            continue
        seen.add(canon)
        out.append(make_jobs(canon))
    return out


def worst_ratio(inputs, H, policy):
    """(worst ratio, argmin input) over enumerated inputs with OPT>0."""
    worst, arg = None, None
    for jobs in inputs:
        r = ratio(jobs, H, policy)
        if r is not None and (worst is None or r < worst):
            worst, arg = r, jobs
    return worst, arg


def describe(jobs):
    return " ".join(f"(r={j.r},p={j.p},w={j.w})" for j in jobs)


def worst_ratios(inputs, H, names):
    """Worst ratio per policy, computing each input's OPT only once."""
    opts = [opt_value(jobs, H) for jobs in inputs]
    out = {}
    for name in names:
        worst, arg = None, None
        for jobs, opt in zip(inputs, opts):
            if opt == 0:
                continue
            got, _ = simulate(jobs, H, name)
            r = F(got) / opt
            if worst is None or r < worst:
                worst, arg = r, jobs
        out[name] = (worst, arg)
    return out


def mean_ratio(inputs, H, name):
    opts = [opt_value(jobs, H) for jobs in inputs]
    vals = [F(simulate(jobs, H, name)[0]) / opt
            for jobs, opt in zip(inputs, opts) if opt > 0]
    return sum(vals, F(0)) / len(vals) if vals else None
