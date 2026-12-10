#!/usr/bin/env python3
"""Bài 3: pricing engine v2 (adds the required ``eligible`` field).

Compared with v1:
  * input additionally requires ``eligible``: an integer in [0, subtotal].
  * the 540,000 discount threshold, the 10% rate and the 100,000 cap all
    use ``eligible`` instead of ``subtotal``.
  * free shipping still uses the full subtotal (>= 1,110,000).
  * total still starts from the full subtotal:
        total = subtotal - automatic_discount - voucher_discount + shipping
  * voucher_discount remains 0.
  * output schema is unchanged (no ``eligible`` echo).

Everything else is intentionally the same as v1, and the regression test
suite proves that v2(eligible = subtotal) == v1.
"""

from __future__ import annotations

import sys

from pricing_common import (
    INVALID_INPUT,
    InputError,
    automatic_discount,
    charged_shipping,
    is_valid_amount,
    load_items,
    write_results,
)


def solve(item):
    """Calculate one item. Returns a result object or id+error."""
    if not isinstance(item, dict):
        return {"id": None, "error": INVALID_INPUT}

    item_id = item.get("id")
    subtotal = item.get("subtotal")
    shipping = item.get("shipping")
    eligible = item.get("eligible")

    if not is_valid_amount(subtotal) or not is_valid_amount(shipping):
        return {"id": item_id, "error": INVALID_INPUT}

    if not is_valid_amount(eligible) or eligible > subtotal:
        return {"id": item_id, "error": INVALID_INPUT}

    discount = automatic_discount(eligible)
    shipping_charged = charged_shipping(subtotal, shipping)
    total = subtotal - discount + shipping_charged

    return {
        "id": item_id,
        "automatic_discount": discount,
        "voucher_discount": 0,
        "shipping": shipping_charged,
        "total": total,
    }


def solve_all(items):
    return [solve(item) for item in items]


def main(argv=None):
    argv = sys.argv if argv is None else argv
    try:
        items = load_items(argv)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    write_results(solve_all(items))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
