#!/usr/bin/env python3
"""Bài 2: pricing engine v1.

Rules (amounts are VND):
  * subtotal > 540,000  -> automatic discount = min(floor(10% * subtotal),
    100,000). Shipping is never discounted.
  * subtotal >= 1,110,000 -> shipping is free (threshold uses the
    pre-discount subtotal).
  * voucher_discount is always 0.
  * subtotal and shipping must be integers in [0, 1,000,000,000].
    Booleans, strings, nulls and floats are rejected with INVALID_INPUT.
  * total = subtotal - automatic_discount - voucher_discount + shipping
    (shipping here is the charged shipping after the free-shipping waiver).

The program reads a JSON array from a file argument or stdin and writes a
JSON array to stdout. One invalid item never stops the remaining items.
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

    if not is_valid_amount(subtotal) or not is_valid_amount(shipping):
        return {"id": item_id, "error": INVALID_INPUT}

    discount = automatic_discount(subtotal)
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
