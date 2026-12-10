"""Shared validation, arithmetic and JSON I/O for pricing v1/v2.

Only the standard library is used. Arithmetic is integer-only so that
"round down" never suffers from binary floating-point surprises.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

INVALID_INPUT = "INVALID_INPUT"

MIN_VALUE = 0
MAX_VALUE = 1_000_000_000

DISCOUNT_THRESHOLD = 540_000
DISCOUNT_CAP = 100_000
FREE_SHIPPING_THRESHOLD = 1_110_000


class InputError(Exception):
    """Raised when the input document itself cannot be used."""


def is_valid_amount(value):
    """Accept only real integers in [0, 1_000_000_000].

    ``type(value) is int`` deliberately rejects bool (True/False are int
    subclasses) and rejects floats such as 100.0.
    """
    return type(value) is int and MIN_VALUE <= value <= MAX_VALUE


def automatic_discount(base):
    """10% of base, rounded down, capped at 100,000; zero at/below 540,000."""
    if base <= DISCOUNT_THRESHOLD:
        return 0
    return min(base * 10 // 100, DISCOUNT_CAP)


def charged_shipping(subtotal, shipping):
    """Free shipping when the pre-discount subtotal reaches 1,110,000."""
    return 0 if subtotal >= FREE_SHIPPING_THRESHOLD else shipping


def load_items(argv):
    """Read a JSON array from argv[1] or stdin.

    Usage: program.py [input.json]
    """
    args = list(argv[1:])
    if len(args) > 1:
        raise InputError("usage: program.py [input.json]")

    if args:
        path = Path(args[0])
        try:
            text = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as exc:
            raise InputError(f"cannot read {path}: {exc}") from exc
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise InputError(f"invalid JSON in {path}: {exc}") from exc
    else:
        try:
            data = json.load(sys.stdin)
        except json.JSONDecodeError as exc:
            raise InputError(f"invalid JSON on stdin: {exc}") from exc
        except UnicodeError as exc:
            raise InputError(f"invalid UTF-8 on stdin: {exc}") from exc

    if not isinstance(data, list):
        raise InputError("input must be a JSON array")
    return data


def write_results(results):
    json.dump(results, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")
