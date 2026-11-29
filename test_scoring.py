"""Unit tests for Uncle Bounty's scoring — especially the $2 hard rule.

Run: python3 -m unittest test_scoring -v
"""

import unittest

from scoring import (MIN_PRIZE_USD, days_left, hunt, is_rejected_2usd,
                     parse_prize, score_bounty, turkey_legs, weirdness)


def bounty(title="Some Bounty", prize="100.00", close="2026-12-05T00:00:00.000Z"):
    return {"slug": "test-bounty", "title": title,
            "prize_total_usd": prize, "entries_close": close}


class TestTwoDollarRule(unittest.TestCase):
    def test_exactly_two_dollars_is_rejected(self):
        self.assertTrue(is_rejected_2usd(2.00))
        self.assertTrue(is_rejected_2usd("2.00"))
        s = score_bounty(bounty("Funniest Sick-Day Excuse", "2.00"))
        self.assertEqual(s["verdict"], "REJECTED_2USD")
        self.assertEqual(s["score"], 0)
        self.assertEqual(s["turkey_legs"], 0)

    def test_below_two_dollars_is_rejected(self):
        for p in (0, 0.5, 1.99, "0.00", None):
            self.assertTrue(is_rejected_2usd(p), f"prize={p!r}")
            s = score_bounty(bounty("Cheap Joke", p))
            self.assertEqual(s["verdict"], "REJECTED_2USD")

    def test_two_dollars_and_one_cent_is_not_rejected(self):
        self.assertFalse(is_rejected_2usd(2.01))
        s = score_bounty(bounty("Tiny But Real", "2.01"))
        self.assertNotEqual(s["verdict"], "REJECTED_2USD")

    def test_hunt_separates_rejected(self):
        result = hunt([
            bounty("Big Game", "500.00"),
            bounty("Sick-Day Excuse", "2.00"),
            bounty("Autocorrect Fail", "1.00"),
        ])
        self.assertEqual(result["counts"]["total"], 3)
        self.assertEqual(result["counts"]["rejected_2usd"], 2)
        self.assertEqual(len(result["recommended"]), 1)
        self.assertEqual(result["top_pick"]["title"], "Big Game")
        self.assertTrue(all(r["prize_usd"] > 2 for r in result["recommended"]))


class TestScoring(unittest.TestCase):
    def test_parse_prize_variants(self):
        self.assertEqual(parse_prize("250.00"), 250.0)
        self.assertEqual(parse_prize("$1,000"), 1000.0)
        self.assertEqual(parse_prize(42), 42.0)
        self.assertEqual(parse_prize(None), 0.0)
        self.assertEqual(parse_prize("nonsense"), 0.0)

    def test_turkey_legs_range(self):
        self.assertEqual(turkey_legs(0), 0)
        self.assertEqual(turkey_legs(1), 1)
        self.assertEqual(turkey_legs(100), 5)
        self.assertEqual(turkey_legs(55), 3)

    def test_weirdness_detects_fridge_and_robots(self):
        self.assertGreaterEqual(weirdness("Roast Your Fridge"), 2)
        self.assertGreaterEqual(weirdness("Two Robots in an Elevator"), 2)
        self.assertEqual(weirdness("Best Household Budget Site"), 0)

    def test_bigger_prize_scores_higher(self):
        small = score_bounty(bounty("Best Site", "10.00"))
        big = score_bounty(bounty("Best Site", "500.00"))
        self.assertGreater(big["score"], small["score"])

    def test_deterministic_same_input_same_output(self):
        b = bounty("Roast Your Fridge", "10.00")
        self.assertEqual(score_bounty(b), score_bounty(b))

    def test_days_left_parses_iso(self):
        self.assertIsInstance(days_left("2026-12-05T00:00:00.000Z"), int)
        self.assertIsNone(days_left(None))
        self.assertIsNone(days_left("not-a-date"))

    def test_min_prize_constant_is_two_dollars(self):
        self.assertEqual(MIN_PRIZE_USD, 2.00)


if __name__ == "__main__":
    unittest.main()
