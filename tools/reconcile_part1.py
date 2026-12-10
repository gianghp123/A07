#!/usr/bin/env python3
"""Independent reconciliation script for Bài 1.

This script deliberately does not import the solution module. It re-reads the
raw CSV and the produced artifacts, recomputes the expected values from the
rules, and prints PASS/FAIL for each cross-check.
"""

from __future__ import annotations

import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_PATH = ROOT / "samples" / "orders.csv"
CLEAN_PATH = ROOT / "clean.csv"
EXCLUDED_PATH = ROOT / "excluded.csv"
SUMMARY_PATH = ROOT / "summary.json"

INTEGER_RE = re.compile(r"[+-]?[0-9]+\Z")
USD_TO_VND = 24_700


def read_rows(path):
    with path.open(newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh))


def read_raw_rows(path):
    """Return (physical_line_number, row) pairs, matching part1_solution."""
    rows = []
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            rows.append((reader.line_num, row))
    return rows


def read_clean(path):
    return [
        {
            "order_id": row["order_id"],
            "customer_id": row["customer_id"],
            "revenue_vnd": int(row["revenue_vnd"]),
        }
        for row in read_rows(path)
    ]


def read_excluded(path):
    return [
        {"row": int(row["row"]), "order_id": row["order_id"], "reason": row["reason"]}
        for row in read_rows(path)
    ]


def main():
    failures = []

    def check(name, condition, detail=""):
        status = "PASS" if condition else "FAIL"
        print(f"[{status}] {name}" + (f" — {detail}" if detail else ""))
        if not condition:
            failures.append(name)

    raw = read_raw_rows(RAW_PATH)
    clean = read_clean(CLEAN_PATH)
    excluded = read_excluded(EXCLUDED_PATH)
    summary = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))

    # Recompute independently from the raw file.
    seen = set()
    expected_clean = []
    expected_excluded = []
    expected_by_customer = defaultdict(int)
    raw_amounts = {}

    for row_number, row in raw:
        order_id = (row.get("order_id") or "").strip()
        amount_text = (row.get("amount") or "").strip()
        if amount_text and not INTEGER_RE.fullmatch(amount_text):
            check(
                f"row {row_number} amount is a valid integer",
                False,
                repr(amount_text),
            )
            raw_amounts[row_number] = 0
        else:
            raw_amounts[row_number] = int(amount_text) if amount_text else 0

        if order_id in seen:
            expected_excluded.append(
                {"row": row_number, "order_id": order_id, "reason": "DUPLICATE"}
            )
            continue
        seen.add(order_id)

        if (row.get("status") or "").strip() != "COMPLETED":
            expected_excluded.append(
                {"row": row_number, "order_id": order_id, "reason": "STATUS"}
            )
            continue

        if not INTEGER_RE.fullmatch(amount_text):
            expected_excluded.append(
                {"row": row_number, "order_id": order_id, "reason": "MISSING_AMOUNT"}
            )
            continue

        amount = int(amount_text)
        if amount < 0:
            expected_excluded.append(
                {"row": row_number, "order_id": order_id, "reason": "NEGATIVE_AMOUNT"}
            )
            continue

        currency = (row.get("currency") or "").strip().upper()
        if currency not in {"VND", "USD"}:
            expected_excluded.append(
                {"row": row_number, "order_id": order_id, "reason": "CURRENCY"}
            )
            continue

        customer_id = (row.get("customer_id") or "").strip()
        revenue = amount * USD_TO_VND if currency == "USD" else amount
        expected_clean.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "revenue_vnd": revenue,
            }
        )
        expected_by_customer[customer_id] += revenue

    expected_summary = {
        "valid_orders": len(expected_clean),
        "revenue_vnd": sum(row["revenue_vnd"] for row in expected_clean),
        "revenue_by_customer": dict(sorted(expected_by_customer.items())),
    }

    check("raw CSV has 50 data rows", len(raw) == 50, f"got {len(raw)}")
    check("clean.csv matches independent recomputation", clean == expected_clean)
    check("excluded.csv matches independent recomputation", excluded == expected_excluded)
    check("summary.json matches independent recomputation", summary == expected_summary)

    check("valid orders = 20", summary.get("valid_orders") == 20)
    check("revenue = 8,956,900", summary.get("revenue_vnd") == 8_956_900)
    check("clean + excluded = 50 rows", len(clean) + len(excluded) == 50)
    check("clean has 20 rows", len(clean) == 20)
    check("excluded has 30 rows", len(excluded) == 30)
    check(
        "no duplicate order_id in clean",
        len({row["order_id"] for row in clean}) == len(clean),
    )
    check(
        "all clean revenue is a non-negative integer",
        all(type(row["revenue_vnd"]) is int and row["revenue_vnd"] >= 0 for row in clean),
    )
    check(
        "revenue_by_customer sums to total",
        sum(summary["revenue_by_customer"].values()) == summary["revenue_vnd"],
    )
    check(
        "reason counts",
        Counter(row["reason"] for row in excluded)
        == {
            "STATUS": 22,
            "DUPLICATE": 5,
            "MISSING_AMOUNT": 1,
            "NEGATIVE_AMOUNT": 1,
            "CURRENCY": 1,
        },
    )
    check(
        "excluded row numbers are unique and in 2..last physical line",
        len({row["row"] for row in excluded}) == len(excluded)
        and all(2 <= row["row"] <= max(number for number, _ in raw) for row in excluded),
    )
    check(
        "zero-revenue order O030 is kept",
        any(row["order_id"] == "O030" and row["revenue_vnd"] == 0 for row in clean),
    )
    check(
        "O006 is converted once at 27 USD",
        [row["revenue_vnd"] for row in clean if row["order_id"] == "O006"] == [666_900],
    )
    check(
        "O012 missing amount is not imputed",
        all(row["order_id"] != "O012" for row in clean)
        and [row["reason"] for row in excluded if row["order_id"] == "O012"]
        == ["MISSING_AMOUNT", "DUPLICATE"],
    )

    naive_total = sum(raw_amounts.values())
    excluded_raw_total = sum(raw_amounts[row["row"]] for row in excluded)
    fx_uplift = 27 * (USD_TO_VND - 1)
    check("naive report total = 19,680,154", naive_total == 19_680_154, f"got {naive_total}")
    check("excluded raw total = 11,390,127", excluded_raw_total == 11_390_127)
    check("USD uplift = 666,873", fx_uplift == 666_873)
    check(
        "report-to-correct reconciliation identity",
        naive_total - excluded_raw_total + fx_uplift == summary["revenue_vnd"],
    )
    check(
        "report overstatement = 10,723,254",
        naive_total - summary["revenue_vnd"] == 10_723_254,
    )

    print()
    if failures:
        print(f"FAILED: {len(failures)} check(s)")
        return 1
    print("ALL CHECKS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
