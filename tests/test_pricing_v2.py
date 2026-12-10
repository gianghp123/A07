"""Tests for Bài 3 pricing engine v2. Written before the implementation."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SUBMISSION_ROOT = Path(__file__).resolve().parents[1]
SRC = SUBMISSION_ROOT / "src"
sys.path.insert(0, str(SRC))

import pricing_v2  # noqa: E402

V2 = SRC / "pricing_v2.py"


def make_item(item_id="x", subtotal=0, shipping=0, eligible=None, **extra):
    item = {"id": item_id, "subtotal": subtotal, "shipping": shipping}
    if eligible is not None:
        item["eligible"] = eligible
    item.update(extra)
    return item


def expected(item_id, automatic_discount, shipping, total):
    return {
        "id": item_id,
        "automatic_discount": automatic_discount,
        "voucher_discount": 0,
        "shipping": shipping,
        "total": total,
    }


class PricingV2CalculationTests(unittest.TestCase):
    def test_valid_boundary_table(self):
        cases = [
            # subtotal, shipping, eligible, discount, charged shipping, total
            (0, 0, 0, 0, 0, 0),
            (0, 30_000, 0, 0, 30_000, 30_000),
            (1, 30_000, 1, 0, 30_000, 30_001),
            (539_999, 30_000, 539_999, 0, 30_000, 569_999),
            (540_000, 30_000, 540_000, 0, 30_000, 570_000),
            (540_001, 30_000, 540_001, 54_000, 30_000, 516_001),
            (1_000_000, 30_000, 540_000, 0, 30_000, 1_030_000),
            (1_000_000, 30_000, 540_001, 54_000, 30_000, 976_000),
            (1_000_000, 0, 1_000_000, 100_000, 0, 900_000),
            (1_000_000, 30_000, 0, 0, 30_000, 1_030_000),
            (1_110_000, 30_000, 0, 0, 0, 1_110_000),
            (1_110_000, 30_000, 540_001, 54_000, 0, 1_056_000),
            (1_109_999, 30_000, 540_001, 54_000, 30_000, 1_085_999),
            (2_000_000, 50_000, 1_000_000, 100_000, 0, 1_900_000),
            (2_000_000, 50_000, 2_000_000, 100_000, 0, 1_900_000),
            (1_000_000_000, 1_000_000_000, 1_000_000_000, 100_000, 0, 999_900_000),
        ]
        for subtotal, shipping, eligible, discount, charged_shipping, total in cases:
            with self.subTest(subtotal=subtotal, shipping=shipping, eligible=eligible):
                self.assertEqual(
                    pricing_v2.solve(
                        make_item(subtotal=subtotal, shipping=shipping, eligible=eligible)
                    ),
                    expected("x", discount, charged_shipping, total),
                )

    def test_eligible_drives_discount_threshold(self):
        # subtotal is large, but eligible is at/below the threshold => no discount.
        self.assertEqual(
            pricing_v2.solve(make_item(subtotal=5_000_000, shipping=0, eligible=540_000)),
            expected("x", 0, 0, 5_000_000),
        )
        self.assertEqual(
            pricing_v2.solve(make_item(subtotal=5_000_000, shipping=0, eligible=540_001)),
            expected("x", 54_000, 0, 4_946_000),
        )

    def test_eligible_drives_discount_amount_not_subtotal(self):
        # 10% of eligible (600,000) is 60,000, not 10% of subtotal.
        self.assertEqual(
            pricing_v2.solve(make_item(subtotal=1_000_000, shipping=0, eligible=600_000)),
            expected("x", 60_000, 0, 940_000),
        )

    def test_free_shipping_and_total_use_full_subtotal(self):
        # subtotal crosses the shipping threshold while eligible does not.
        self.assertEqual(
            pricing_v2.solve(make_item(subtotal=1_110_000, shipping=30_000, eligible=0)),
            expected("x", 0, 0, 1_110_000),
        )
        self.assertEqual(
            pricing_v2.solve(make_item(subtotal=1_110_000, shipping=30_000, eligible=1_110_000)),
            expected("x", 100_000, 0, 1_010_000),
        )

    def test_total_uses_full_subtotal(self):
        self.assertEqual(
            pricing_v2.solve(make_item(subtotal=2_000_000, shipping=50_000, eligible=1_000_000)),
            expected("x", 100_000, 0, 1_900_000),
        )

    def test_discount_cap_uses_eligible(self):
        self.assertEqual(
            pricing_v2.solve(make_item(subtotal=10_000_000, shipping=0, eligible=10_000_000)),
            expected("x", 100_000, 0, 9_900_000),
        )
        self.assertEqual(
            pricing_v2.solve(make_item(subtotal=10_000_000, shipping=0, eligible=2_000_000)),
            expected("x", 100_000, 0, 9_900_000),
        )

    def test_voucher_is_always_zero_and_extra_fields_are_ignored(self):
        result = pricing_v2.solve(
            make_item(
                item_id="voucher",
                subtotal=600_000,
                shipping=30_000,
                eligible=600_000,
                voucher=123,
                voucher_discount=99_999,
                note="ignored",
            )
        )
        self.assertEqual(result, expected("voucher", 60_000, 30_000, 570_000))
        self.assertEqual(result["voucher_discount"], 0)

    def test_output_schema_for_valid_item_has_no_eligible_field(self):
        result = pricing_v2.solve(
            make_item(item_id="schema", subtotal=540_001, shipping=10_000, eligible=540_001)
        )
        self.assertEqual(
            set(result),
            {"id", "automatic_discount", "voucher_discount", "shipping", "total"},
        )

    def test_invalid_eligible_values(self):
        invalid_eligibles = [
            -1,
            1.5,
            1.0,
            "100",
            "",
            None,
            True,
            False,
            100_001,  # greater than subtotal
            1_000_000_001,
        ]
        for eligible in invalid_eligibles:
            with self.subTest(eligible=eligible):
                self.assertEqual(
                    pricing_v2.solve(
                        make_item(
                            item_id="bad",
                            subtotal=100_000,
                            shipping=0,
                            eligible=eligible,
                        )
                    ),
                    {"id": "bad", "error": "INVALID_INPUT"},
                )

    def test_missing_eligible_is_invalid(self):
        self.assertEqual(
            pricing_v2.solve({"id": "a", "subtotal": 600_000, "shipping": 0}),
            {"id": "a", "error": "INVALID_INPUT"},
        )

    def test_explicit_null_eligible_is_invalid(self):
        self.assertEqual(
            pricing_v2.solve(
                {"id": "a", "subtotal": 600_000, "shipping": 0, "eligible": None}
            ),
            {"id": "a", "error": "INVALID_INPUT"},
        )

    def test_eligible_equal_to_subtotal_is_valid(self):
        self.assertEqual(
            pricing_v2.solve(make_item(item_id="a", subtotal=600_000, shipping=0, eligible=600_000)),
            expected("a", 60_000, 0, 540_000),
        )

    def test_eligible_zero_is_valid(self):
        self.assertEqual(
            pricing_v2.solve(make_item(item_id="a", subtotal=600_000, shipping=0, eligible=0)),
            expected("a", 0, 0, 600_000),
        )

    def test_invalid_subtotal_or_shipping_still_wins(self):
        self.assertEqual(
            pricing_v2.solve(make_item(item_id="a", subtotal=-1, shipping=0, eligible=0)),
            {"id": "a", "error": "INVALID_INPUT"},
        )
        self.assertEqual(
            pricing_v2.solve(make_item(item_id="b", subtotal=600_000, shipping=True, eligible=600_000)),
            {"id": "b", "error": "INVALID_INPUT"},
        )

    def test_invalid_output_has_only_id_and_error(self):
        result = pricing_v2.solve(
            make_item(item_id="only", subtotal=100_000, shipping=0, eligible=100_001)
        )
        self.assertEqual(set(result), {"id", "error"})
        self.assertEqual(result["error"], "INVALID_INPUT")

    def test_invalid_item_does_not_stop_the_array(self):
        items = [
            make_item("good-1", 540_001, 30_000, eligible=540_001),
            make_item("bad", 1_000_000, 0, eligible=1_000_001),
            make_item("good-2", 1_110_000, 30_000, eligible=0),
        ]
        results = pricing_v2.solve_all(items)
        self.assertEqual(len(results), 3)
        self.assertEqual(results[0], expected("good-1", 54_000, 30_000, 516_001))
        self.assertEqual(results[1], {"id": "bad", "error": "INVALID_INPUT"})
        self.assertEqual(results[2], expected("good-2", 0, 0, 1_110_000))

    def test_empty_array(self):
        self.assertEqual(pricing_v2.solve_all([]), [])

    def test_non_object_item_is_reported_as_invalid(self):
        self.assertEqual(
            pricing_v2.solve("not-an-object"),
            {"id": None, "error": "INVALID_INPUT"},
        )


class PricingV2CliTests(unittest.TestCase):
    def run_cli(self, args, input_text=None):
        return subprocess.run(
            [sys.executable, str(V2), *args],
            input=input_text,
            text=True,
            capture_output=True,
            cwd=SUBMISSION_ROOT,
        )

    def test_reads_file_argument(self):
        items = [
            make_item("S1", 0, 30_000, eligible=0),
            make_item("S2", 1_110_000, 30_000, eligible=540_001),
            make_item("S3", 2_000_000, 50_000, eligible=1_000_000),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            path.write_text(json.dumps(items), encoding="utf-8")
            proc = self.run_cli([str(path)])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(
            json.loads(proc.stdout),
            [
                expected("S1", 0, 30_000, 30_000),
                expected("S2", 54_000, 0, 1_056_000),
                expected("S3", 100_000, 0, 1_900_000),
            ],
        )

    def test_reads_stdin(self):
        items = [make_item("stdin", 600_000, 0, eligible=600_000)]
        proc = self.run_cli([], input_text=json.dumps(items))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout), [expected("stdin", 60_000, 0, 540_000)])

    def test_invalid_item_in_file_is_reported_and_processing_continues(self):
        items = [
            make_item("ok", 540_001, 30_000, eligible=540_001),
            make_item("bad", 600_000, 0, eligible=600_001),
            make_item("also-ok", 1_109_999, 30_000, eligible=540_001),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.json"
            path.write_text(json.dumps(items), encoding="utf-8")
            proc = self.run_cli([str(path)])
        self.assertEqual(proc.returncode, 0, proc.stderr)
        results = json.loads(proc.stdout)
        self.assertEqual(len(results), 3)
        self.assertEqual(results[1], {"id": "bad", "error": "INVALID_INPUT"})
        self.assertEqual(results[0], expected("ok", 54_000, 30_000, 516_001))
        self.assertEqual(results[2], expected("also-ok", 54_000, 30_000, 1_085_999))

    def test_non_array_input_exits_with_error(self):
        proc = self.run_cli([], input_text='{"subtotal": 1}')
        self.assertEqual(proc.returncode, 2)
        self.assertIn("JSON array", proc.stderr)

    def test_missing_input_file_exits_with_error(self):
        proc = self.run_cli(["/nonexistent/input.json"])
        self.assertEqual(proc.returncode, 2)
        self.assertIn("cannot read", proc.stderr)

    def test_malformed_json_exits_with_error(self):
        proc = self.run_cli([], input_text="[")
        self.assertEqual(proc.returncode, 2)
        self.assertIn("invalid JSON", proc.stderr)


if __name__ == "__main__":
    unittest.main()
