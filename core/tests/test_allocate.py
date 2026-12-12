import random
import unittest
from pathlib import Path

from adyield_core import allocate

# Exercise the exact reference shipped with the guide.
guide = Path(__file__).resolve().parents[2] / "AdYield-Founder-and-Engineering-Blueprint.md"
example = guide.read_text().split("**Runnable allocation example.**")[1].split("```python")[1].split("```")[0]
reference = {"__name__": "reference"}
exec(example, reference)


class AllocationTests(unittest.TestCase):
    def test_demo(self):
        result = allocate(5000, 500, {"brand": 1000, "design": 1500},
                          {"brand": [(1000, "0.004")],
                           "design": [(1000, "0.008"), (1000, "0.002")]})
        self.assertEqual(result, ({"brand": 2000, "design": 2500}, 0, 500))

    def test_order(self):
        for slope, winner in [("1.0", "a"), ("1.0000000000000000001", "b")]:
            result = allocate(1, 0, {"b": 0, "a": 0}, {"b": [(1, slope)], "a": [(1, 1)]})
            self.assertEqual(result[0][winner], 1)

    def test_invalid(self):
        with self.assertRaises(OverflowError):
            allocate(2**63, 0, {}, {})
        for args in [(1, 1, {"a": 1}, {"a": []}), (1, 0, {}, {"a": []}),
                     (True, 0, {}, {}), (1, -1, {}, {})]:
            with self.assertRaises(ValueError):
                allocate(*args)
        for blocks in [[(1, 0), (1, 1)], [(1, "NaN")], [(1, -1)], [(-1, 1)], [(1, "bad")]]:
            with self.assertRaises(ValueError):
                allocate(1, 0, {"a": 0}, {"a": blocks})

    def test_parity(self):
        rng = random.Random(42)
        for _ in range(250):
            floors = {name: rng.randrange(5) for name in "abc"}
            segments = {name: [(rng.randrange(8), s) for s in
                               sorted(rng.choices(range(5), k=rng.randrange(5)), reverse=True)]
                        for name in floors}
            args = (sum(floors.values()) + rng.randrange(2, 40), 2, floors, segments)
            self.assertEqual(allocate(*args), reference["allocate"](*args))

    def test_exhaustive_optimum(self):
        # Incremental outcomes per unit, including a locked campaign.
        gains = {"a": [6, 6, 1], "b": [5, 4, 0], "locked": []}
        segments = {k: [(1, v) for v in values] for k, values in gains.items()}
        for budget in range(9):
            result, unused, held = allocate(budget + 5, 2, {"a": 1, "b": 0, "locked": 2}, segments)
            self.assertEqual((held, result["locked"]), (2, 2))
            self.assertEqual(sum(result.values()) + unused + held, budget + 5)
            def score(a, b):
                return sum(gains["a"][:a]) + sum(gains["b"][:b])
            optimum = max(score(a, b) for a in range(4) for b in range(4) if a + b <= budget)
            self.assertEqual(score(result["a"] - 1, result["b"]), optimum)
            self.assertEqual(unused, max(0, budget - 5))
