#!/usr/bin/env python3
"""Bài 1: clean orders.csv according to the A07 rules.

Rules implemented (in this exact exclusion-priority order):
  1. DUPLICATE       - keep the first occurrence of an order_id
  2. STATUS          - only COMPLETED is valid
  3. MISSING_AMOUNT  - amount is blank or not a valid integer
  4. NEGATIVE_AMOUNT - amount is negative
  5. CURRENCY        - only VND and USD are supported

Valid USD amounts are converted at 1 USD = 24,700 VND. Zero is a valid
amount and is kept. Missing amounts are never imputed.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

REQUIRED_COLUMNS = ("order_id", "customer_id", "status", "amount", "currency")
CLEAN_COLUMNS = ("order_id", "customer_id", "revenue_vnd")
EXCLUDED_COLUMNS = ("row", "order_id", "reason")

REASONS = (
    "DUPLICATE",
    "STATUS",
    "MISSING_AMOUNT",
    "NEGATIVE_AMOUNT",
    "CURRENCY",
)

USD_TO_VND = 24_700
SUPPORTED_CURRENCIES = {"VND", "USD"}
INTEGER_PATTERN = re.compile(r"[+-]?[0-9]+\Z")


def parse_amount(raw_value):
    """Return an int for a strict integer string, or None if missing/malformed.

    The assignment's reason list has no INVALID_AMOUNT code, so a non-empty
    malformed amount is treated as MISSING_AMOUNT. The provided data has no
    such row.
    """
    if raw_value is None:
        return None
    text = raw_value.strip()
    if not text:
        return None
    if not INTEGER_PATTERN.fullmatch(text):
        return None
    return int(text, 10)


def process_csv(input_path):
    """Process orders.csv and return (clean, excluded, summary).

    clean     -> list of {order_id, customer_id, revenue_vnd}
    excluded  -> list of {row, order_id, reason}
    summary   -> {valid_orders, revenue_vnd, revenue_by_customer}
    """
    input_path = Path(input_path)
    clean = []
    excluded = []
    revenue_by_customer = {}
    seen_order_ids = set()

    with input_path.open("r", newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        fieldnames = reader.fieldnames or []
        missing_columns = [column for column in REQUIRED_COLUMNS if column not in fieldnames]
        if missing_columns:
            raise ValueError(
                f"{input_path} is missing required column(s): {', '.join(missing_columns)}"
            )

        for row in reader:
            # reader.line_num is the physical CSV line just consumed, so the
            # header is line 1 and blank lines are counted. For a row with an
            # embedded newline this is the line where the record ends.
            row_number = reader.line_num
            order_id = (row.get("order_id") or "").strip()

            # Priority 1: duplicate order_id. Add the id to the seen set even
            # when the first occurrence itself turns out to be invalid.
            if order_id in seen_order_ids:
                excluded.append(
                    {"row": row_number, "order_id": order_id, "reason": "DUPLICATE"}
                )
                continue
            seen_order_ids.add(order_id)

            # Priority 2: status.
            status = (row.get("status") or "").strip()
            if status != "COMPLETED":
                excluded.append(
                    {"row": row_number, "order_id": order_id, "reason": "STATUS"}
                )
                continue

            # Priority 3: missing / malformed amount.
            amount = parse_amount(row.get("amount"))
            if amount is None:
                excluded.append(
                    {"row": row_number, "order_id": order_id, "reason": "MISSING_AMOUNT"}
                )
                continue

            # Priority 4: negative amount.
            if amount < 0:
                excluded.append(
                    {"row": row_number, "order_id": order_id, "reason": "NEGATIVE_AMOUNT"}
                )
                continue

            # Priority 5: unsupported currency.
            currency = (row.get("currency") or "").strip().upper()
            if currency not in SUPPORTED_CURRENCIES:
                excluded.append(
                    {"row": row_number, "order_id": order_id, "reason": "CURRENCY"}
                )
                continue

            customer_id = (row.get("customer_id") or "").strip()
            revenue_vnd = amount * USD_TO_VND if currency == "USD" else amount

            clean.append(
                {
                    "order_id": order_id,
                    "customer_id": customer_id,
                    "revenue_vnd": revenue_vnd,
                }
            )
            revenue_by_customer[customer_id] = (
                revenue_by_customer.get(customer_id, 0) + revenue_vnd
            )

    summary = {
        "valid_orders": len(clean),
        "revenue_vnd": sum(row["revenue_vnd"] for row in clean),
        "revenue_by_customer": dict(sorted(revenue_by_customer.items())),
    }
    return clean, excluded, summary


def write_outputs(clean, excluded, summary, out_dir):
    """Write clean.csv, excluded.csv and summary.json into out_dir."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with (out_dir / "clean.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=CLEAN_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(clean)

    with (out_dir / "excluded.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=EXCLUDED_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(excluded)

    summary_text = json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    (out_dir / "summary.json").write_text(summary_text, encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Clean A07 orders.csv")
    parser.add_argument("input", type=Path, help="path to orders.csv")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("."),
        help="directory for clean.csv, excluded.csv and summary.json (default: .)",
    )
    args = parser.parse_args(argv)

    try:
        clean, excluded, summary = process_csv(args.input)
        write_outputs(clean, excluded, summary, args.out_dir)
    except (OSError, ValueError, csv.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(
        f"wrote {len(clean)} valid rows and {len(excluded)} excluded rows "
        f"to {args.out_dir}",
        file=sys.stderr,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
