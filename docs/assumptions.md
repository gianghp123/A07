# Assumptions and Limits

## Part 1

- CSV header is line 1; row numbers are physical CSV lines (`reader.line_num`). The supplied data has no blank lines or multiline fields.
- Duplicate `order_id`: keep the first row; later copies are `DUPLICATE`, even if the first occurrence is invalid.
- Only `COMPLETED` (after trimming whitespace) is valid.
- `amount` must be an optionally signed integer string. Blank or non-integer text maps to `MISSING_AMOUNT` (the spec has no separate malformed-amount code); negative values map to `NEGATIVE_AMOUNT`.
- `0` is a valid amount. Missing values are never imputed.
- Only `VND` and `USD` are supported; USD uses 1 USD = 24,700 VND; other currencies map to `CURRENCY`.
- Empty `order_id`/`customer_id` does not occur in the data; if present, it is kept as-is.
- `clean.csv` and `excluded.csv` follow the input order. `revenue_by_customer` is sorted by customer ID and includes a customer whose valid revenue is 0.

## Parts 2 and 3

- `subtotal` and `shipping` must be real integers in `[0, 1,000,000,000]`; bool, string, null and float values are invalid.
- v2 requires `eligible` to be an integer in `[0, subtotal]`, inclusive.
- Discount: `min(base * 10 // 100, 100,000)` when `base > 540,000`; integer division implements floor.
- Free shipping when `subtotal >= 1,110,000`; result `shipping` is the charged shipping after the waiver.
- `voucher_discount` is always 0; extra input fields are ignored.
- `id` is preserved and not validated for type or uniqueness because it is part of the input contract.
- A non-object item returns `{"id": null, "error": "INVALID_INPUT"}`.
- The input must be a JSON array. Read, JSON or top-level-type errors print to stderr and exit with code 2.
- No taxes or fees beyond the stated rules are applied.
