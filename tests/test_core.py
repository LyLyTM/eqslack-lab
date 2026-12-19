import unittest
from fractions import Fraction as F
from itertools import permutations

from eqslack_lab.core import (POLICIES, describe, enumerate_inputs,
                              make_jobs, opt_schedule, opt_value, ratio,
                              simulate, worst_ratio, worst_ratios)


def brute_opt(jobs, H):
    best = F(0)
    for order in permutations(range(len(jobs))):
        t, val = F(0), F(0)
        for j in order:
            start = max(t, jobs[j].r)
            if start <= jobs[j].r + H:
                t = start + jobs[j].p
                val += jobs[j].w
        best = max(best, val)
    return best


class TestOracle(unittest.TestCase):
    def test_paper_example(self):
        jobs = make_jobs([(0, 6), (2, 3)])
        self.assertEqual(opt_value(jobs, 5), 2)
        self.assertEqual(opt_schedule(jobs, 5), [0, 1])

    def test_empty_and_single(self):
        self.assertEqual(opt_value([], 5), 0)
        self.assertEqual(opt_value(make_jobs([(3, 100)]), 5), 1)

    def test_latest_start_boundary(self):
        # second job must start by r+H = 5; first finishes exactly at 5
        jobs = make_jobs([(0, 5), (0, 5)])
        self.assertEqual(opt_value(jobs, 5), 2)
        jobs = make_jobs([(0, 6), (0, 6)])
        self.assertEqual(opt_value(jobs, 5), 1)

    def test_dp_matches_brute_force(self):
        inputs = enumerate_inputs(6, [2, 5, 9], [0, 3], 5)
        for jobs in inputs[::37]:
            self.assertEqual(opt_value(jobs, 6), brute_opt(jobs, 6))

    def test_weighted_dp_matches_brute_force(self):
        inputs = enumerate_inputs(6, [2, 5, 9], [0, 3], 5,
                                  weights=lambda p: F(10, 1) / p)
        for jobs in inputs[::41]:
            self.assertEqual(opt_value(jobs, 6), brute_opt(jobs, 6))

    def test_schedule_achieves_value(self):
        inputs = enumerate_inputs(8, [3, 7], [0, 2, 4], 6)
        for jobs in inputs[::53]:
            order = opt_schedule(jobs, 8)
            t, val = F(0), F(0)
            for j in order:
                start = max(t, jobs[j].r)
                self.assertLessEqual(start, jobs[j].r + 8)
                t = start + jobs[j].p
                val += jobs[j].w
            self.assertEqual(val, opt_value(jobs, 8))


class TestSimulator(unittest.TestCase):
    def test_completion_before_release_same_time(self):
        jobs = make_jobs([(0, 5), (5, 5)])
        got, done = simulate(jobs, 5, "fifo")
        self.assertEqual((got, done), (F(2), [0, 1]))

    def test_restart_after_interruption(self):
        # SRPT interrupts the long job for the short one, then restarts it
        jobs = make_jobs([(0, 6), (2, 3)])
        got, done = simulate(jobs, 5, "srpt")
        self.assertEqual(got, 2)
        self.assertEqual(done, [1, 0])

    def test_expired_job_never_runs(self):
        jobs = make_jobs([(0, 20), (1, 2), (2, 2)])
        got, _ = simulate(jobs, 3, "fifo")  # stuck on the long job
        self.assertEqual(got, 1)
        got, _ = simulate(jobs, 3, "srpt")  # abandons it, does both shorts
        self.assertEqual(got, 2)

    def test_delay_policy_terminates_and_can_lose(self):
        jobs = make_jobs([(0, 6), (2, 3)])
        got, _ = simulate(jobs, 5, "fifo_delay")
        self.assertEqual(got, 1)  # waited, then the short job expired

    def test_no_policy_beats_opt(self):
        inputs = enumerate_inputs(10, [4, 9], [0, 2, 4], 5)
        for jobs in inputs[::29]:
            opt = opt_value(jobs, 10)
            for name in POLICIES:
                self.assertLessEqual(simulate(jobs, 10, name)[0], opt)


class TestPaperMarks(unittest.TestCase):
    def test_single_length_fifo_optimal(self):
        # Lemma 8 of the paper: rho*_1 = 1, FIFO attains it
        inputs = enumerate_inputs(7, [4], [0, 2, 4, 6], 6)
        worst, _ = worst_ratio(inputs, 7, "fifo")
        self.assertEqual(worst, 1)

    def test_srpt_at_least_half_everywhere(self):
        # SRPT guarantees 1/2 for unit weights (paper, citing [11])
        for H, lengths, grid in [(10, [2, 3, 12], [0, 3, 6, 9]),
                                 (25, [8, 12, 39], [0, 5, 10, 15]),
                                 (10, [4, 9], [0, 2, 4, 6])]:
            inputs = enumerate_inputs(H, lengths, grid, 5)
            worst, arg = worst_ratio(inputs, H, "srpt")
            self.assertGreaterEqual(worst, F(1, 2), describe(arg))

    def test_two_lengths_spt_srpt_hit_two_thirds_floor(self):
        # optimal ratio for two lengths is exactly 2/3 (Theorem 1);
        # on this grid SPT/SRPT never drop below it
        inputs = enumerate_inputs(10, [4, 9], [0, 2, 4, 6, 8, 10], 5)
        res = worst_ratios(inputs, 10, ["spt", "srpt", "fifo"])
        self.assertEqual(res["spt"][0], F(2, 3))
        self.assertEqual(res["srpt"][0], F(2, 3))
        self.assertEqual(res["fifo"][0], F(1, 2))  # FIFO is not enough

    def test_nonpreemptive_collapse_three_lengths(self):
        # starting the only visible long job is a trap: 1/4 on the
        # paper's {8,12,39} menu at H=25, SRPT keeps 1/2
        inputs = enumerate_inputs(25, [8, 12, 39], [0, 5, 10, 15, 20], 5)
        res = worst_ratios(inputs, 25, ["fifo", "spt", "srpt"])
        self.assertEqual(res["fifo"][0], F(1, 4))
        self.assertEqual(res["spt"][0], F(1, 4))
        self.assertEqual(res["srpt"][0], F(1, 2))

    def test_scale_invariance(self):
        a = make_jobs([(0, 4), (2, 9), (4, 4), (4, 4)])
        b = make_jobs([(0, 12), (6, 27), (12, 12), (12, 12)])
        for name in POLICIES:
            self.assertEqual(ratio(a, 10, name), ratio(b, 30, name))


if __name__ == "__main__":
    unittest.main()
