"""Tests for Bài 2 pricing engine v1. Written before the implementation."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SUBMISSION_ROOT = Path(__file__).resolve().parents[1]
SRC = SUBMISSION_ROOT / "src"
sys.path.insert(0, str(SRC))

import pricing_v1  # noqa: E402

V1 = SRC / "pricing_v1.py"


def make_item(item_id="x", subtotal=0, shipping=0, **extra):
    item = {"id": item_id, "subtotal": subtotal, "shipping": shipping}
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


class PricingV1CalculationTests(unittest.TestCase):
    def test_valid_boundary_table(self):
        cases = [
            # subtotal, input shipping, discount, charged shipping, total
            (0, 0, 0, 0, 0),
            (0, 30_000, 0, 30_000, 30_000),
            (1, 30_000, 0, 30_000, 30_001),
            (539_999, 30_000, 0, 30_000, 569_999),
            (540_000, 30_000, 0, 30_000, 570_000),
            (540_001, 30_000, 54_000, 30_000, 516_001),
            (540_009, 0, 54_000, 0, 486_009),
            (540_010, 0, 54_001, 0, 486_009),
            (600_000, 0, 60_000, 0, 540_000),
            (999_999, 30_000, 99_999, 30_000, 930_000),
            (1_000_000, 30_000, 100_000, 30_000, 930_000),
            (1_000_001, 0, 100_000, 0, 900_001),
            (1_109_999, 30_000, 100_000, 30_000, 1_039_999),
            (1_110_000, 30_000, 100_000, 0, 1_010_000),
            (1_110_001, 50_000, 100_000, 0, 1_010_001),
            (1_000_000_000, 1_000_000_000, 100_000, 0, 999_900_000),
        ]
        for subtotal, shipping, discount, charged_shipping, total in cases:
            with self.subTest(subtotal=subtotal, shipping=shipping):
                self.assertEqual(
                    pricing_v1.solve(make_item(subtotal=subtotal, shipping=shipping)),
                    expected("x", discount, charged_shipping, total),
                )

    def test_discount_is_not_applied_to_shipping(self):
        result = pricing_v1.solve(make_item(subtotal=600_000, shipping=200_000))
        self.assertEqual(result, expected("x", 60_000, 200_000, 740_000))

    def test_voucher_is_always_zero_and_extra_fields_are_ignored(self):
        result = pricing_v1.solve(
            make_item(
                item_id="voucher",
                subtotal=600_000,
                shipping=30_000,
                voucher=123,
                voucher_discount=99_999,
                note="ignored",
            )
        )
        self.assertEqual(result, expected("voucher", 60_000, 30_000, 570_000))
        self.assertEqual(result["voucher_discount"], 0)

    def test_output_schema_for_valid_item(self):
        result = pricing_v1.solve(make_item(item_id="schema", subtotal=540_001, shipping=10_000))
        self.assertEqual(
            set(result),
            {"id", "automatic_discount", "voucher_discount", "shipping", "total"},
        )
        self.assertIs(type(result["automatic_discount"]), int)
        self.assertIs(type(result["voucher_discount"]), int)
        self.assertIs(type(result["shipping"]), int)
        self.assertIs(type(result["total"]), int)

    def test_invalid_subtotal_values(self):
        invalid_subtotals = [
            -1,
            1.5,
            1.0,
            "100",
            "",
            None,
            True,
            False,
            1_000_000_001,
            10**12,
        ]
        for subtotal in invalid_subtotals:
            with self.subTest(subtotal=subtotal):
                self.assertEqual(
                    pricing_v1.solve(make_item(item_id="bad", subtotal=subtotal, shipping=0)),
                    {"id": "bad", "error": "INVALID_INPUT"},
                )

    def test_invalid_shipping_values(self):
        invalid_shippings = [
            -1,
            1.5,
            1.0,
            "0",
            "",
            None,
            True,
            False,
            1_000_000_001,
            10**12,
        ]
        for shipping in invalid_shippings:
            with self.subTest(shipping=shipping):
                self.assertEqual(
                    pricing_v1.solve(make_item(item_id="bad", subtotal=0, shipping=shipping)),
                    {"id": "bad", "error": "INVALID_INPUT"},
                )

    def test_missing_required_fields(self):
        self.assertEqual(
            pricing_v1.solve({"id": "a", "shipping": 0}),
            {"id": "a", "error": "INVALID_INPUT"},
        )
        self.assertEqual(
            pricing_v1.solve({"id": "b", "subtotal": 0}),
            {"id": "b", "error": "INVALID_INPUT"},
        )
        self.assertEqual(
            pricing_v1.solve({"id": "c"}),
            {"id": "c", "error": "INVALID_INPUT"},
        )

    def test_invalid_output_has_only_id_and_error(self):
        result = pricing_v1.solve(make_item(item_id="only", subtotal=-1, shipping=0))
        self.assertEqual(set(result), {"id", "error"})
        self.assertEqual(result["error"], "INVALID_INPUT")

    def test_invalid_item_does_not_stop_the_array(self):
        items = [
            make_item("good-1", 540_001, 30_000),
            make_item("bad", 100.0, 0),
            make_item("good-2", 1_110_000, 30_000),
        ]
        results = pricing_v1.solve_all(items)
        self.assertEqual(len(results), 3)
        self.assertEqual(results[0], expected("good-1", 54_000, 30_000, 516_001))
        self.assertEqual(results[1], {"id": "bad", "error": "INVALID_INPUT"})
        self.assertEqual(results[2], expected("good-2", 100_000, 0, 1_010_000))

    def test_empty_array(self):
        self.assertEqual(pricing_v1.solve_all([]), [])

    def test_non_object_item_is_reported_as_invalid(self):
        self.assertEqual(
            pricing_v1.solve("not-an-object"),
            {"id": None, "error": "INVALID_INPUT"},
        )


class PricingV1CliTests(unittest.TestCase):
    def run_cli(self, args, input_text=None):
        return subprocess.run(
            [sys.executable, str(V1), *args],
            input=input_text,
            text=True,
            capture_output=True,
            cwd=SUBMISSION_ROOT,
        )

    def test_reads_file_argument(self):
        items = [
            make_item("S1", 0, 30_000),
            make_item("S2", 540_001, 30_000),
            make_item("S3", 1_110_000, 30_000),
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
                expected("S2", 54_000, 30_000, 516_001),
                expected("S3", 100_000, 0, 1_010_000),
            ],
        )

    def test_reads_stdin(self):
        items = [make_item("stdin", 600_000, 0)]
        proc = self.run_cli([], input_text=json.dumps(items))
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(json.loads(proc.stdout), [expected("stdin", 60_000, 0, 540_000)])

    def test_invalid_item_in_file_is_reported_and_processing_continues(self):
        items = [
            make_item("ok", 540_001, 30_000),
            make_item("bad", True, 0),
            make_item("also-ok", 1_109_999, 30_000),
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
        self.assertEqual(results[2], expected("also-ok", 100_000, 30_000, 1_039_999))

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

    def test_invalid_utf8_on_stdin_exits_with_error(self):
        proc = subprocess.run(
            [sys.executable, str(V1)],
            input=b"\xff",
            capture_output=True,
            cwd=SUBMISSION_ROOT,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        self.assertEqual(proc.returncode, 2)
        self.assertIn(b"invalid UTF-8", proc.stderr)


if __name__ == "__main__":
    unittest.main()
