import asyncio
import unittest

from hedging import FakeProvider, HedgePolicy, Request, Step, hedged_complete
from hedging.budget import HedgeBudget
from hedging.latency import MIN_SAMPLES, LatencyTracker

REQUEST = Request(prompt="ping")
FAST = 0.01
SLOW = 0.4
STATIC_DELAY = 5.0
LEARNED_DELAY = 0.05


def run(provider, policy, **kwargs):
    return asyncio.run(hedged_complete(provider, REQUEST, policy, **kwargs))


class TrackerWiringTest(unittest.TestCase):
    def test_winner_latency_is_recorded(self):
        tracker = LatencyTracker(fallback_delay=STATIC_DELAY, window=MIN_SAMPLES)
        for _ in range(MIN_SAMPLES - 1):
            tracker.record(1.0)
        run(FakeProvider([Step(FAST)]), HedgePolicy(hedge_delay=STATIC_DELAY), tracker=tracker)
        # The 20th sample unlocks the percentile; one recorded sample was ~FAST.
        self.assertLess(tracker.hedge_delay(), STATIC_DELAY)

    def test_hedge_winner_records_its_own_duration(self):
        tracker = LatencyTracker(fallback_delay=LEARNED_DELAY, window=MIN_SAMPLES)
        for _ in range(MIN_SAMPLES - 1):
            tracker.record(0.0)
        provider = FakeProvider([Step(SLOW), Step(FAST)])
        run(provider, HedgePolicy(hedge_delay=LEARNED_DELAY), tracker=tracker)
        # p95 of 19 zeros and one sample is that sample: the hedge's duration,
        # well under the primary's SLOW.
        self.assertLess(tracker.hedge_delay(), SLOW / 2)

    def test_learned_delay_replaces_policy_delay(self):
        tracker = LatencyTracker(fallback_delay=LEARNED_DELAY)
        provider = FakeProvider([Step(SLOW), Step(FAST)])
        result = run(provider, HedgePolicy(hedge_delay=STATIC_DELAY, deadline=3.0), tracker=tracker)
        self.assertEqual(result.winner, 1)


class BudgetWiringTest(unittest.TestCase):
    def test_exhausted_budget_blocks_hedge(self):
        budget = HedgeBudget(0)
        provider = FakeProvider([Step(0.15), Step(FAST)])
        result = run(provider, HedgePolicy(hedge_delay=0.05), budget=budget)
        self.assertEqual(result.winner, 0)
        self.assertEqual(provider.calls, 1)

    def test_allowed_hedge_is_counted(self):
        budget = HedgeBudget(1)
        provider = FakeProvider([Step(SLOW), Step(FAST)])
        result = run(provider, HedgePolicy(hedge_delay=0.05), budget=budget)
        self.assertEqual(result.winner, 1)
        self.assertEqual(budget.ratio, 1.0)

    def test_failure_retry_ignores_budget(self):
        budget = HedgeBudget(0)
        provider = FakeProvider([Step(FAST, fail=True), Step(FAST)])
        result = run(provider, HedgePolicy(hedge_delay=10.0, deadline=5.0), budget=budget)
        self.assertEqual(result.winner, 1)
        self.assertEqual(budget.ratio, 0.0)


if __name__ == "__main__":
    unittest.main()
