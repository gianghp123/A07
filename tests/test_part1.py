"""Tests for Bài 1 (order cleaning).

These tests encode the rules in DE_BAI.md and the expected outputs for the
provided orders.csv. They are written before the implementation.
"""

import csv
import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

SUBMISSION_ROOT = Path(__file__).resolve().parents[1]
SRC = SUBMISSION_ROOT / "src"
sys.path.insert(0, str(SRC))

import part1_solution as p1  # noqa: E402

ORDERS = SUBMISSION_ROOT / "samples" / "orders.csv"

EXPECTED_CLEAN = [
    {"order_id": "O013", "customer_id": "C07", "revenue_vnd": 400_000},
    {"order_id": "O026", "customer_id": "C06", "revenue_vnd": 110_000},
    {"order_id": "O044", "customer_id": "C03", "revenue_vnd": 730_000},
    {"order_id": "O042", "customer_id": "C01", "revenue_vnd": 720_000},
    {"order_id": "O002", "customer_id": "C03", "revenue_vnd": 130_000},
    {"order_id": "O006", "customer_id": "C07", "revenue_vnd": 666_900},
    {"order_id": "O014", "customer_id": "C01", "revenue_vnd": 180_000},
    {"order_id": "O030", "customer_id": "C03", "revenue_vnd": 0},
    {"order_id": "O037", "customer_id": "C03", "revenue_vnd": 140_000},
    {"order_id": "O043", "customer_id": "C02", "revenue_vnd": 190_000},
    {"order_id": "O019", "customer_id": "C06", "revenue_vnd": 110_000},
    {"order_id": "O031", "customer_id": "C04", "revenue_vnd": 500_000},
    {"order_id": "O020", "customer_id": "C07", "revenue_vnd": 170_000},
    {"order_id": "O008", "customer_id": "C02", "revenue_vnd": 820_000},
    {"order_id": "O036", "customer_id": "C02", "revenue_vnd": 880_000},
    {"order_id": "O032", "customer_id": "C05", "revenue_vnd": 850_000},
    {"order_id": "O001", "customer_id": "C02", "revenue_vnd": 900_000},
    {"order_id": "O025", "customer_id": "C05", "revenue_vnd": 330_000},
    {"order_id": "O038", "customer_id": "C04", "revenue_vnd": 140_000},
    {"order_id": "O007", "customer_id": "C01", "revenue_vnd": 990_000},
]

VALID_ROWS = {2, 4, 6, 7, 8, 9, 10, 17, 20, 21, 23, 26, 27, 29, 30, 37, 38, 40, 43, 50}

EXPECTED_EXCLUDED = [
    {"row": 3, "order_id": "O015", "reason": "STATUS"},
    {"row": 5, "order_id": "O034", "reason": "STATUS"},
    {"row": 11, "order_id": "O028", "reason": "STATUS"},
    {"row": 12, "order_id": "O029", "reason": "STATUS"},
    {"row": 13, "order_id": "O023", "reason": "STATUS"},
    {"row": 14, "order_id": "O005", "reason": "STATUS"},
    {"row": 15, "order_id": "O045", "reason": "STATUS"},
    {"row": 16, "order_id": "O022", "reason": "STATUS"},
    {"row": 18, "order_id": "O003", "reason": "STATUS"},
    {"row": 19, "order_id": "O016", "reason": "STATUS"},
    {"row": 22, "order_id": "O021", "reason": "STATUS"},
    {"row": 24, "order_id": "O033", "reason": "STATUS"},
    {"row": 25, "order_id": "O012", "reason": "MISSING_AMOUNT"},
    {"row": 28, "order_id": "O040", "reason": "STATUS"},
    {"row": 31, "order_id": "O011", "reason": "STATUS"},
    {"row": 32, "order_id": "O006", "reason": "DUPLICATE"},
    {"row": 33, "order_id": "O017", "reason": "STATUS"},
    {"row": 34, "order_id": "O030", "reason": "DUPLICATE"},
    {"row": 35, "order_id": "O041", "reason": "STATUS"},
    {"row": 36, "order_id": "O004", "reason": "STATUS"},
    {"row": 39, "order_id": "O024", "reason": "CURRENCY"},
    {"row": 41, "order_id": "O035", "reason": "STATUS"},
    {"row": 42, "order_id": "O012", "reason": "DUPLICATE"},
    {"row": 44, "order_id": "O039", "reason": "STATUS"},
    {"row": 45, "order_id": "O001", "reason": "DUPLICATE"},
    {"row": 46, "order_id": "O018", "reason": "NEGATIVE_AMOUNT"},
    {"row": 47, "order_id": "O027", "reason": "STATUS"},
    {"row": 48, "order_id": "O010", "reason": "STATUS"},
    {"row": 49, "order_id": "O009", "reason": "STATUS"},
    {"row": 51, "order_id": "O002", "reason": "DUPLICATE"},
]

EXPECTED_SUMMARY = {
    "valid_orders": 20,
    "revenue_vnd": 8_956_900,
    "revenue_by_customer": {
        "C01": 1_890_000,
        "C02": 2_790_000,
        "C03": 1_000_000,
        "C04": 640_000,
        "C05": 1_180_000,
        "C06": 220_000,
        "C07": 1_236_900,
    },
}


class Part1Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.clean, cls.excluded, cls.summary = p1.process_csv(ORDERS)
        with ORDERS.open(newline="", encoding="utf-8") as fh:
            cls.raw_rows = list(csv.DictReader(fh))

    def test_clean_rows_exact(self):
        self.assertEqual(self.clean, EXPECTED_CLEAN)

    def test_excluded_rows_exact(self):
        self.assertEqual(self.excluded, EXPECTED_EXCLUDED)

    def test_summary_exact(self):
        self.assertEqual(self.summary, EXPECTED_SUMMARY)

    def test_row_accounting(self):
        self.assertEqual(len(self.clean), 20)
        self.assertEqual(len(self.excluded), 30)
        self.assertEqual(len(self.clean) + len(self.excluded), len(self.raw_rows))

        excluded_numbers = [row["row"] for row in self.excluded]
        self.assertEqual(len(excluded_numbers), len(set(excluded_numbers)))
        self.assertEqual(set(excluded_numbers), set(range(2, 52)) - VALID_ROWS)
        self.assertEqual(set(excluded_numbers) | VALID_ROWS, set(range(2, 52)))

    def test_reason_counts(self):
        counts = Counter(row["reason"] for row in self.excluded)
        self.assertEqual(
            counts,
            {
                "STATUS": 22,
                "DUPLICATE": 5,
                "MISSING_AMOUNT": 1,
                "NEGATIVE_AMOUNT": 1,
                "CURRENCY": 1,
            },
        )

    def test_row_numbers_are_physical_csv_lines(self):
        content = (
            "order_id,customer_id,status,amount,currency\n"
            "\n"
            "O900,C01,COMPLETED,100,VND\n"
            "O901,C02,PENDING,200,VND\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "orders.csv"
            path.write_text(content, encoding="utf-8")
            clean, excluded, summary = p1.process_csv(path)

        self.assertEqual(
            clean,
            [{"order_id": "O900", "customer_id": "C01", "revenue_vnd": 100}],
        )
        self.assertEqual(
            excluded,
            [{"row": 4, "order_id": "O901", "reason": "STATUS"}],
        )
        self.assertEqual(summary["valid_orders"], 1)

    def test_zero_amount_is_kept(self):
        zero_rows = [row for row in self.clean if row["order_id"] == "O030"]
        self.assertEqual(len(zero_rows), 1)
        self.assertEqual(zero_rows[0]["revenue_vnd"], 0)

    def test_usd_is_converted(self):
        usd_rows = [row for row in self.clean if row["order_id"] == "O006"]
        self.assertEqual(len(usd_rows), 1)
        self.assertEqual(usd_rows[0]["revenue_vnd"], 27 * 24_700)

    def test_missing_amount_is_not_imputed(self):
        self.assertNotIn("O012", {row["order_id"] for row in self.clean})
        row_25 = next(row for row in self.excluded if row["row"] == 25)
        self.assertEqual(row_25, {"row": 25, "order_id": "O012", "reason": "MISSING_AMOUNT"})

    def test_duplicate_takes_priority(self):
        # Row 42 duplicates row 25 (missing amount) and must still be DUPLICATE.
        self.assertEqual(
            next(row for row in self.excluded if row["row"] == 42),
            {"row": 42, "order_id": "O012", "reason": "DUPLICATE"},
        )
        # Row 34 duplicates a valid COMPLETED row.
        self.assertEqual(
            next(row for row in self.excluded if row["row"] == 34),
            {"row": 34, "order_id": "O030", "reason": "DUPLICATE"},
        )
        # Row 32 duplicates the valid USD row and is not re-converted.
        self.assertEqual(
            next(row for row in self.excluded if row["row"] == 32),
            {"row": 32, "order_id": "O006", "reason": "DUPLICATE"},
        )

    def test_clean_has_no_duplicate_order_ids(self):
        ids = [row["order_id"] for row in self.clean]
        self.assertEqual(len(ids), len(set(ids)))

    def test_customer_totals_reconcile(self):
        by_customer = {}
        for row in self.clean:
            by_customer[row["customer_id"]] = (
                by_customer.get(row["customer_id"], 0) + row["revenue_vnd"]
            )
        self.assertEqual(by_customer, self.summary["revenue_by_customer"])
        self.assertEqual(sum(by_customer.values()), self.summary["revenue_vnd"])
        self.assertEqual(sum(row["revenue_vnd"] for row in self.clean), self.summary["revenue_vnd"])

    def test_highest_revenue_customer_is_c02(self):
        top = max(self.summary["revenue_by_customer"].items(), key=lambda pair: pair[1])
        self.assertEqual(top, ("C02", 2_790_000))

    def test_report_naive_total_and_reconciliation_identity(self):
        raw_amounts = [
            int(row["amount"]) if row["amount"].strip() else 0 for row in self.raw_rows
        ]
        self.assertEqual(sum(raw_amounts), 19_680_154)

        excluded_row_numbers = {row["row"] for row in self.excluded}
        excluded_raw_total = sum(raw_amounts[number - 2] for number in excluded_row_numbers)
        self.assertEqual(excluded_raw_total, 11_390_127)

        # The only FX adjustment is O006: 27 USD at 24,700 VND/USD.
        fx_uplift = 27 * (24_700 - 1)
        self.assertEqual(fx_uplift, 666_873)
        self.assertEqual(
            19_680_154 - excluded_raw_total + fx_uplift,
            self.summary["revenue_vnd"],
        )
        self.assertEqual(19_680_154 - self.summary["revenue_vnd"], 10_723_254)

    def test_write_outputs_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1.write_outputs(self.clean, self.excluded, self.summary, tmp)
            tmp_path = Path(tmp)

            with (tmp_path / "clean.csv").open(newline="", encoding="utf-8") as fh:
                reader = csv.DictReader(fh)
                self.assertEqual(reader.fieldnames, ["order_id", "customer_id", "revenue_vnd"])
                clean_from_disk = [
                    {
                        "order_id": row["order_id"],
                        "customer_id": row["customer_id"],
                        "revenue_vnd": int(row["revenue_vnd"]),
                    }
                    for row in reader
                ]
            self.assertEqual(clean_from_disk, self.clean)

            with (tmp_path / "excluded.csv").open(newline="", encoding="utf-8") as fh:
                reader = csv.DictReader(fh)
                self.assertEqual(reader.fieldnames, ["row", "order_id", "reason"])
                excluded_from_disk = [
                    {
                        "row": int(row["row"]),
                        "order_id": row["order_id"],
                        "reason": row["reason"],
                    }
                    for row in reader
                ]
            self.assertEqual(excluded_from_disk, self.excluded)

            summary_from_disk = json.loads((tmp_path / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary_from_disk, self.summary)

    def test_committed_artifacts_match_source(self):
        with (SUBMISSION_ROOT / "clean.csv").open(newline="", encoding="utf-8") as fh:
            clean_on_disk = [
                {
                    "order_id": row["order_id"],
                    "customer_id": row["customer_id"],
                    "revenue_vnd": int(row["revenue_vnd"]),
                }
                for row in csv.DictReader(fh)
            ]
        self.assertEqual(clean_on_disk, self.clean)

        with (SUBMISSION_ROOT / "excluded.csv").open(newline="", encoding="utf-8") as fh:
            excluded_on_disk = [
                {
                    "row": int(row["row"]),
                    "order_id": row["order_id"],
                    "reason": row["reason"],
                }
                for row in csv.DictReader(fh)
            ]
        self.assertEqual(excluded_on_disk, self.excluded)

        summary_on_disk = json.loads(
            (SUBMISSION_ROOT / "summary.json").read_text(encoding="utf-8")
        )
        self.assertEqual(summary_on_disk, self.summary)


if __name__ == "__main__":
    unittest.main()
