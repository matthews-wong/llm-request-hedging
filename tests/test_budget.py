import unittest

from hedging.budget import HedgeBudget


class HedgeBudgetTest(unittest.TestCase):
    def test_no_requests_allows_nothing(self):
        self.assertFalse(HedgeBudget(0.5).allows_hedge())

    def test_hedges_stop_at_the_ratio(self):
        budget = HedgeBudget(0.1)
        allowed = 0
        for _ in range(100):
            budget.record_request()
            if budget.allows_hedge():
                budget.record_hedge()
                allowed += 1
        self.assertEqual(allowed, 10)
        self.assertAlmostEqual(budget.ratio, 0.1)

    def test_zero_ratio_never_hedges(self):
        budget = HedgeBudget(0)
        for _ in range(50):
            budget.record_request()
        self.assertFalse(budget.allows_hedge())

    def test_rejects_ratio_outside_unit_interval(self):
        for bad in (-0.1, 1.5):
            with self.assertRaises(ValueError) as ctx:
                HedgeBudget(bad)
            self.assertIn(str(bad), str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
