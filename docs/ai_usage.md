# How AI Was Used

AI was used as a coding assistant. Its output was verified with automated tests and an independent reconciliation script; it was not accepted on trust.

## 1. Understanding the task and exploring the data

- Read `DE_BAI.md`, `orders.csv`, `report.txt`, `sample_v1.json`, `sample_v2.json` and `starter.py`.
- Profiled the CSV: 50 data rows, 45 distinct `order_id`s, 5 duplicates, 2 blank amounts, 1 negative amount, 1 EUR row, 2 USD rows, 28 `COMPLETED` rows.
- Recomputed the draft report's 19,680,154. It is the naive sum of every raw `amount` (blank = 0, no FX conversion, no status/duplicate filtering).

## 2. Assumptions and limits

- Resolved points the spec leaves open: a malformed amount maps to `MISSING_AMOUNT`; result `shipping` is the charged shipping after the free-shipping waiver; `id` is treated as an opaque input; profit and budget allocation cannot be inferred from revenue data.
- Recorded them in `docs/assumptions.md` and `docs/part1_analysis.md`.

## 3. Designing the structure

- Separated Part 1, shared pricing helpers, v1, v2, tests, the independent reconciliation tool, results and docs.
- Used only the Python standard library so the submission runs without `pip install`.

## 4. Test-driven development

- Wrote tests before implementation for every rule and boundary, ran them to see them fail, then implemented until green.
- Coverage includes exclusion priority and row numbers, USD conversion, zero amounts, the 540,000 and 1,110,000 thresholds, floor rounding, the 100,000 cap, invalid types, `eligible` boundaries, and the v1/v2 regression with `eligible = subtotal` (17 edge cases + 500 seeded random cases).

## 5. Writing and running

- Implemented the file/stdin JSON interface for v1 and v2, generated `clean.csv`, `excluded.csv`, `summary.json` and the sample/edge-case outputs.
- Ran the CLIs on files and stdin and checked that one invalid item does not stop the rest of the array.

## 6. Self-check and error review
- Self-checked the AI output for test, scripts.
- Checks were automated and reproducible:
  1. Ran the 65 unit tests.
  2. Ran `tools/reconcile_part1.py`, which independently re-reads the raw CSV and outputs, recomputes every row/reason/customer total, checks the USD conversion, and verifies the 19,680,154 reconciliation identity.
  3. Regenerated the artifacts and diffed them against the committed files.
  4. Reviewed boundary values, invalid data types, and the v1/v2 regression cases.
  5. Re-extracted the ZIP and ran it from a clean directory.

Evidence: 65 tests pass, 22/22 reconciliation checks pass, and a fresh ZIP extraction reproduces identical outputs.
