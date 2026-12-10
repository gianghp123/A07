"""Regression tests: v2 with eligible == subtotal must behave exactly like v1."""

import json
import random
import sys
import unittest
from pathlib import Path

SUBMISSION_ROOT = Path(__file__).resolve().parents[1]
SRC = SUBMISSION_ROOT / "src"
sys.path.insert(0, str(SRC))

import pricing_v1  # noqa: E402
import pricing_v2  # noqa: E402

VALID_EDGE_CASES = [
    (0, 0),
    (0, 30_000),
    (1, 30_000),
    (539_999, 30_000),
    (540_000, 30_000),
    (540_001, 30_000),
    (540_009, 0),
    (540_010, 0),
    (600_000, 0),
    (999_999, 30_000),
    (1_000_000, 30_000),
    (1_000_001, 0),
    (1_109_999, 30_000),
    (1_110_000, 30_000),
    (1_110_001, 50_000),
    (2_000_000, 50_000),
    (1_000_000_000, 1_000_000_000),
]

INVALID_ITEMS = [
    {"id": "a", "subtotal": -1, "shipping": 0},
    {"id": "b", "subtotal": 1.5, "shipping": 0},
    {"id": "c", "subtotal": 1.0, "shipping": 0},
    {"id": "d", "subtotal": "100", "shipping": 0},
    {"id": "e", "subtotal": None, "shipping": 0},
    {"id": "f", "subtotal": True, "shipping": 0},
    {"id": "g", "subtotal": False, "shipping": 0},
    {"id": "h", "subtotal": 1_000_000_001, "shipping": 0},
    {"id": "i", "subtotal": 0, "shipping": -1},
    {"id": "j", "subtotal": 0, "shipping": 1.5},
    {"id": "k", "subtotal": 0, "shipping": "0"},
    {"id": "l", "subtotal": 0, "shipping": None},
    {"id": "m", "subtotal": 0, "shipping": True},
    {"id": "n", "subtotal": 0, "shipping": 1_000_000_001},
    {"id": "o", "subtotal": 0},
    {"id": "p", "shipping": 0},
    {"id": "q"},
]


def v2_item_from_v1(item):
    item = dict(item)
    item["eligible"] = item.get("subtotal")
    return item


class RegressionTests(unittest.TestCase):
    def test_edge_cases_with_eligible_equal_subtotal(self):
        for subtotal, shipping in VALID_EDGE_CASES:
            with self.subTest(subtotal=subtotal, shipping=shipping):
                v1_item = {"id": "x", "subtotal": subtotal, "shipping": shipping}
                v2_item = v2_item_from_v1(v1_item)
                self.assertEqual(pricing_v2.solve(v2_item), pricing_v1.solve(v1_item))

    def test_deterministic_random_cases_with_eligible_equal_subtotal(self):
        rng = random.Random(20261210)
        for _ in range(500):
            subtotal = rng.randint(0, 1_000_000_000)
            shipping = rng.randint(0, 1_000_000_000)
            v1_item = {"id": "rand", "subtotal": subtotal, "shipping": shipping}
            v2_item = v2_item_from_v1(v1_item)
            with self.subTest(subtotal=subtotal, shipping=shipping):
                self.assertEqual(pricing_v2.solve(v2_item), pricing_v1.solve(v1_item))

    def test_invalid_cases_stay_invalid(self):
        for item in INVALID_ITEMS:
            with self.subTest(item=item):
                v2_item = dict(item)
                v2_item["eligible"] = item.get("subtotal", 0)
                self.assertEqual(pricing_v2.solve(v2_item), pricing_v1.solve(item))

    def test_samples_are_equivalent_when_eligible_equals_subtotal(self):
        sample_v1 = json.loads(
            (SUBMISSION_ROOT / "samples" / "sample_v1.json").read_text(encoding="utf-8")
        )
        sample_v2 = json.loads(
            (SUBMISSION_ROOT / "samples" / "sample_v2.json").read_text(encoding="utf-8")
        )
        self.assertEqual(pricing_v2.solve_all(sample_v2), pricing_v1.solve_all(sample_v1))

    def test_v1_ignores_the_new_eligible_field(self):
        sample_v2 = json.loads(
            (SUBMISSION_ROOT / "samples" / "sample_v2.json").read_text(encoding="utf-8")
        )
        sample_v1 = json.loads(
            (SUBMISSION_ROOT / "samples" / "sample_v1.json").read_text(encoding="utf-8")
        )
        self.assertEqual(pricing_v1.solve_all(sample_v2), pricing_v1.solve_all(sample_v1))

    def test_committed_sample_results_match_actual_runs(self):
        sample_v1 = json.loads(
            (SUBMISSION_ROOT / "samples" / "sample_v1.json").read_text(encoding="utf-8")
        )
        sample_v2 = json.loads(
            (SUBMISSION_ROOT / "samples" / "sample_v2.json").read_text(encoding="utf-8")
        )
        result_v1 = json.loads(
            (SUBMISSION_ROOT / "results" / "sample_v1_output.json").read_text(encoding="utf-8")
        )
        result_v2 = json.loads(
            (SUBMISSION_ROOT / "results" / "sample_v2_output.json").read_text(encoding="utf-8")
        )
        self.assertEqual(result_v1, pricing_v1.solve_all(sample_v1))
        self.assertEqual(result_v2, pricing_v2.solve_all(sample_v2))

    def test_committed_edge_case_results_match_actual_runs(self):
        edge_v1 = json.loads(
            (SUBMISSION_ROOT / "samples" / "edge_cases_v1.json").read_text(encoding="utf-8")
        )
        edge_v2 = json.loads(
            (SUBMISSION_ROOT / "samples" / "edge_cases_v2.json").read_text(encoding="utf-8")
        )
        result_v1 = json.loads(
            (SUBMISSION_ROOT / "results" / "edge_cases_v1_output.json").read_text(
                encoding="utf-8"
            )
        )
        result_v2 = json.loads(
            (SUBMISSION_ROOT / "results" / "edge_cases_v2_output.json").read_text(
                encoding="utf-8"
            )
        )
        self.assertEqual(result_v1, pricing_v1.solve_all(edge_v1))
        self.assertEqual(result_v2, pricing_v2.solve_all(edge_v2))


if __name__ == "__main__":
    unittest.main()
