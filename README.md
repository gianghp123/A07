# A07 — Take-home Submission

Complete solution for all three parts: cleaned order data, pricing v1, and pricing v2 with `eligible`. Python 3.9+ standard library only; no `pip install`.

## Summary

| Part | Result |
|---|---|
| Part 1 | **20 valid orders**, **8,956,900 VND**; top customer **C02** (2,790,000 VND, 31.15%). The draft report's 19,680,154 VND is wrong. |
| Part 2 | `src/pricing_v1.py`; file and stdin interfaces, boundary tests and sample outputs. |
| Part 3 | `src/pricing_v2.py` adds `eligible`; when `eligible = subtotal` it is identical to v1 (17 edge cases + 500 seeded random cases). |

## Layout

```text
submission/
├── README.md
├── run_all.sh
├── clean.csv
├── excluded.csv
├── summary.json
├── samples/
│   ├── orders.csv
│   ├── sample_v1.json
│   ├── sample_v2.json
│   ├── edge_cases_v1.json
│   └── edge_cases_v2.json
├── src/
│   ├── part1_solution.py
│   ├── pricing_common.py
│   ├── pricing_v1.py
│   └── pricing_v2.py
├── tests/
│   ├── test_part1.py
│   ├── test_pricing_v1.py
│   ├── test_pricing_v2.py
│   └── test_regression_v1_v2.py
├── tools/
│   └── reconcile_part1.py
├── results/
│   ├── sample_v1_output.json
│   ├── sample_v2_output.json
│   ├── edge_cases_v1_output.json
│   ├── edge_cases_v2_output.json
│   ├── test_run.txt
│   └── part1_reconciliation.txt
└── docs/
    ├── part1_analysis.md
    ├── pricing_v1_v2.md
    ├── assumptions.md
    └── ai_usage.md
```

## Run everything

From `submission/`:

```bash
./run_all.sh
```

This regenerates the artifacts, runs 65 tests and performs the Part 1 reconciliation.

## Part 1 — clean orders

```bash
python3 src/part1_solution.py samples/orders.csv --out-dir .
```

Writes `clean.csv`, `excluded.csv` and `summary.json`. Use another directory if desired:

```bash
python3 src/part1_solution.py samples/orders.csv --out-dir /tmp/a07-recheck
```

Expected: 20 valid orders, 30 excluded rows, revenue 8,956,900 VND.

## Part 2 — pricing v1

```bash
python3 src/pricing_v1.py samples/sample_v1.json
cat samples/sample_v1.json | python3 src/pricing_v1.py
```

Sample result:

```json
[
  {"id": "S1", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30000},
  {"id": "S2", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 30001},
  {"id": "S3", "automatic_discount": 0, "voucher_discount": 0, "shipping": 30000, "total": 569999}
]
```

(The program prints indented JSON; the above is compact for readability.)

## Part 3 — pricing v2

```bash
python3 src/pricing_v2.py samples/sample_v2.json
cat samples/sample_v2.json | python3 src/pricing_v2.py
python3 src/pricing_v2.py samples/edge_cases_v2.json
```

For `sample_v2.json`, `eligible = subtotal`, so the output matches v1. The edge cases show the difference: E3 has `eligible = 540,000` with a large `subtotal`, so no discount; E5 has `subtotal = 1,110,000` and `eligible = 0`, so shipping is still free.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

Actual result: **65 tests, OK** (see `results/test_run.txt`).

Run one file at a time:

```bash
python3 -m unittest tests.test_part1 -v
python3 -m unittest tests.test_pricing_v1 -v
python3 -m unittest tests.test_pricing_v2 -v
python3 -m unittest tests.test_regression_v1_v2 -v
```

Coverage includes exclusion priority, physical row numbers, USD conversion, zero amounts, invalid types, 540,000/540,001, floor rounding, the 100,000 cap, 1,109,999/1,110,000, file/stdin CLI, `eligible` validation, and the v1/v2 regression.

## Reconciliation

```bash
python3 tools/reconcile_part1.py
```

The script does not import `part1_solution.py`. It re-reads `samples/orders.csv` and the produced files, recomputes rows, reasons, customer totals, USD conversion and the 19,680,154 identity, then prints `PASS`/`FAIL`. Actual result: **22/22 checks pass** (see `results/part1_reconciliation.txt`).

Regenerate and compare:

```bash
python3 src/part1_solution.py samples/orders.csv --out-dir /tmp/a07-recheck
diff -u clean.csv /tmp/a07-recheck/clean.csv
diff -u excluded.csv /tmp/a07-recheck/excluded.csv
diff -u summary.json /tmp/a07-recheck/summary.json
```

## Actual outputs

| File | Content |
|---|---|
| `clean.csv` | 20 rows + header; `order_id,customer_id,revenue_vnd` |
| `excluded.csv` | 30 rows + header; `row,order_id,reason` |
| `summary.json` | `valid_orders`, `revenue_vnd`, `revenue_by_customer` |
| `results/sample_v1_output.json` | v1 run on `sample_v1.json` |
| `results/sample_v2_output.json` | v2 run on `sample_v2.json` |
| `results/edge_cases_v1_output.json` | v1 boundary run |
| `results/edge_cases_v2_output.json` | v2 boundary run |
| `results/test_run.txt` | 65-test log |
| `results/part1_reconciliation.txt` | 22-check reconciliation log |

## Key decisions

- Result `shipping` is the **charged shipping after the free-shipping waiver** (0 when the order qualifies), matching `total = subtotal - ... + shipping (fee after waiver)`.
- The discount uses integer `base * 10 // 100`, so there is no floating-point rounding error.
- `MISSING_AMOUNT` covers blank and non-integer amounts because the spec provides only five reason codes; the supplied data has no malformed amount.
- The draft report is wrong on order count, revenue, currency conversion and the profit/budget conclusion. Details: `docs/part1_analysis.md`.
- Profit and budget allocation cannot be determined from this data; costs, customer data and budget information are required.

## Docs

- `docs/part1_analysis.md` — report errors, top customer, profit/budget limits, data needed, reconciliation.
- `docs/pricing_v1_v2.md` — formulas, boundary examples, v2 changes, regression proof.
- `docs/assumptions.md` — concise implementation assumptions.
- `docs/ai_usage.md` — concise description of AI use and verification.

## Submission

Submit the `submission/` directory or the ZIP of its contents. No chat history is included; `docs/` summarizes the work and AI use.
