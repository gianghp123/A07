# Parts 2 and 3 — Pricing v1/v2

## 1. Interface

The program reads a JSON array from a file argument or stdin and prints a JSON array:

```bash
python3 src/pricing_v1.py samples/sample_v1.json
python3 src/pricing_v2.py samples/sample_v2.json
cat samples/sample_v1.json | python3 src/pricing_v1.py
cat samples/sample_v2.json | python3 src/pricing_v2.py
```

Each v1 input item has `id`, `subtotal`, `shipping`; v2 also requires `eligible`. Extra fields are ignored. A valid result has exactly five fields:

```json
{
  "id": "S1",
  "automatic_discount": 0,
  "voucher_discount": 0,
  "shipping": 30000,
  "total": 30000
}
```

An invalid item has only `id` and `error`:

```json
{"id": "E7", "error": "INVALID_INPUT"}
```

Result `shipping` is the **charged shipping after the free-shipping waiver** (0 when free), not the input shipping.

## 2. v1 rules

For integer `subtotal` and `shipping` in `[0, 1,000,000,000]`:

```text
automatic_discount = 0                                       if subtotal <= 540,000
                   = min(floor(subtotal × 10%), 100,000)     if subtotal > 540,000

charged_shipping   = 0                                       if subtotal >= 1,110,000
                   = shipping                                if subtotal < 1,110,000

voucher_discount   = 0
total              = subtotal - automatic_discount - voucher_discount + charged_shipping
```

Key points:

- Discount threshold is strictly greater than 540,000: exactly 540,000 gives no discount.
- Round down with integer arithmetic: `subtotal * 10 // 100`; no floats.
- Discount cap is 100,000 VND and is never applied to shipping.
- Free-shipping threshold is `>= 1,110,000`, based on pre-discount `subtotal`.
- Voucher discount is always 0, even if the input contains voucher fields.
- `subtotal`/`shipping` must be real integers: `true`/`false`, strings, `null` and floats such as `100.0` return `INVALID_INPUT`.
- One invalid item does not stop the array; later items are still processed and keep their `id`.

### v1 boundary examples

| id | subtotal | shipping | automatic_discount | charged shipping | total |
|---|---:|---:|---:|---:|---:|
| E1 | 540,000 | 30,000 | 0 | 30,000 | 570,000 |
| E2 | 540,001 | 30,000 | 54,000 | 30,000 | 516,001 |
| E3 | 1,000,000 | 30,000 | 100,000 | 30,000 | 930,000 |
| E4 | 1,109,999 | 30,000 | 100,000 | 30,000 | 1,039,999 |
| E5 | 1,110,000 | 30,000 | 100,000 | 0 | 1,010,000 |
| E6 | 0 | 0 | 0 | 0 | 0 |
| E7 | −1 | 0 | — | — | `INVALID_INPUT` |
| E8 | 100.0 | 0 | — | — | `INVALID_INPUT` |
| E9 | 600,000 | 0 | 60,000 | 0 | 540,000 |

E9 includes `voucher_discount: 50000` in the input; it is ignored and the result is still 0.

Actual run: `results/edge_cases_v1_output.json`.

## 3. v2 changes

v2 keeps the interface and all v1 rules, adding `eligible`:

```text
eligible must be an integer in [0, subtotal]
```

Formulas:

```text
automatic_discount = 0                                       if eligible <= 540,000
                   = min(floor(eligible × 10%), 100,000)     if eligible > 540,000

charged_shipping   = 0                                       if subtotal >= 1,110,000
                   = shipping                                if subtotal < 1,110,000

voucher_discount   = 0
total              = subtotal - automatic_discount - voucher_discount + charged_shipping
```

What changed:

1. **Input:** add required `eligible`, an integer from 0 to `subtotal` inclusive. Missing, negative, greater than `subtotal`, bool, string, `null` or float gives `INVALID_INPUT`.
2. **Discount threshold:** use `eligible > 540,000` instead of `subtotal > 540,000`.
3. **Discount amount:** 10% of `eligible`, rounded down, capped at 100,000.
4. **Free shipping:** still uses `subtotal >= 1,110,000`, not `eligible`.
5. **Total:** still subtracts the discount from the full `subtotal` and adds charged shipping.
6. **Output:** unchanged; no `eligible` field is echoed.

### v2 boundary examples

| id | subtotal | shipping | eligible | automatic_discount | charged shipping | total |
|---|---:|---:|---:|---:|---:|---:|
| E1 | 540,000 | 30,000 | 540,000 | 0 | 30,000 | 570,000 |
| E2 | 540,001 | 30,000 | 540,001 | 54,000 | 30,000 | 516,001 |
| E3 | 1,000,000 | 30,000 | 540,000 | 0 | 30,000 | 1,030,000 |
| E4 | 1,109,999 | 30,000 | 540,001 | 54,000 | 30,000 | 1,085,999 |
| E5 | 1,110,000 | 30,000 | 0 | 0 | 0 | 1,110,000 |
| E10 | 1,110,000 | 30,000 | 540,001 | 54,000 | 0 | 1,056,000 |

E3 shows that an `eligible` below the threshold gives no discount even when `subtotal` is large. E5 shows that free shipping still follows `subtotal` even when `eligible = 0`. E10 shows that the total starts from the full `subtotal` while the discount uses `eligible`.

Actual run: `results/edge_cases_v2_output.json`.

## 4. Regression proof

When `eligible = subtotal`, v2 must behave exactly like v1. `tests/test_regression_v1_v2.py` checks:

- 17 boundary pairs (0, 540,000/540,001, 999,999/1,000,000, 1,109,999/1,110,000, 1,000,000,000, …).
- 500 seeded random `subtotal`/`shipping` pairs with seed `20261210`.
- Invalid inputs: both versions return the same `id` + `INVALID_INPUT`.
- `sample_v1.json` vs `sample_v2.json`: identical results.
- v1 ignores the extra `eligible` field, so running v1 on `sample_v2.json` matches running it on `sample_v1.json`.

Run:

```bash
python3 -m unittest tests.test_regression_v1_v2 -v
```

## 5. Assumptions

- `id` is assumed to be a unique string per the input contract; it is preserved but not validated.
- A non-object item (outside the contract) returns `{"id": null, "error": "INVALID_INPUT"}` instead of failing the array.
- If the document is not a JSON array, or the file/JSON cannot be read, the program prints to stderr and exits with code 2.
- No rounding beyond the floor on the discount; all amounts are integer VND.
- No tax, real voucher, combined cap or other fee is applied because the spec does not require it.
