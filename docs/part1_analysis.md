# Part 1 — Report Review and Correction

## 1. Correct results

| Metric | Value |
|---|---:|
| Raw data rows | 50 |
| Distinct `order_id`s | 45 |
| Valid orders | **20** |
| Valid revenue | **8,956,900 VND** |
| Excluded rows | 30 |

Revenue by customer:

| Customer | Valid orders | Revenue (VND) | Share | Revenue/order (VND) |
|---|---:|---:|---:|---:|
| C01 | 3 | 1,890,000 | 21.10% | 630,000 |
| C02 | 4 | **2,790,000** | **31.15%** | 697,500 |
| C03 | 4 | 1,000,000 | 11.16% | 250,000 |
| C04 | 2 | 640,000 | 7.15% | 320,000 |
| C05 | 2 | 1,180,000 | 13.17% | 590,000 |
| C06 | 2 | 220,000 | 2.46% | 110,000 |
| C07 | 3 | 1,236,900 | 13.81% | 412,300 |
| **Total** | **20** | **8,956,900** | **100%** | 447,845 |

**The highest-revenue customer is C02** with 2,790,000 VND (31.15%), from four orders: O001 (900,000), O036 (880,000), O008 (820,000) and O043 (190,000).

## 2. What is wrong with the draft report

The draft report says (translated):

> “50 rows; revenue = 19,680,154 VND (sum the `amount` column directly). Conclusion: the highest-revenue customer is the most profitable customer; give the entire incentive budget to that customer.”

Problems:

1. **It confuses raw rows with valid orders.** 50 is the number of data rows, including 5 duplicate `order_id`s. After deduplication there are 45 IDs; after filtering to `COMPLETED` and valid data there are **20 valid orders**. The report does not apply duplicate, status or validity rules.
2. **It sums `amount` without currency conversion.** O006 is 27 USD, which must be 27 × 24,700 = **666,900 VND**, not 27 VND. O024 is 200 EUR — unsupported, so it must be excluded, but the report still adds 200.
3. **It includes invalid rows.** Among the 50 rows there are 22 non-`COMPLETED` rows, 5 duplicates, 1 missing amount (treated as 0), 1 negative amount (−100) and 1 EUR row. All are included in the draft total.
4. **It does not follow “do not impute missing data”.** O012 has no amount on row 25; the report treats it as 0 instead of excluding it. Row 42 is a copy of O012 and must be excluded as `DUPLICATE` (duplicate priority comes before missing amount).
5. **It confuses revenue with profit.** `amount` is order value/revenue, not profit. There is no cost-of-goods, actual shipping cost, payment fee, return cost, tax or marketing cost, so **the most profitable customer cannot be determined**.
6. **The recommendation to give the whole budget to one customer is unsupported.** C02 is only 31.15% of revenue. There is no margin, budget size, objective, customer value or risk data. High revenue does not imply high return on investment.

### Why 19,680,154?

That number is exactly the sum of every raw `amount`, with blanks as 0, USD/EUR left at face value, and no filtering by status, duplicate, sign or currency:

| Group | Rows | Raw `amount` sum (VND) |
|---|---:|---:|
| Valid (USD not converted) | 20 | 8,290,027 |
| `STATUS` (PENDING/CANCELLED/REFUNDED) | 22 | 10,360,000 |
| `DUPLICATE` | 5 | 1,030,027 |
| `MISSING_AMOUNT` | 1 | 0 |
| `NEGATIVE_AMOUNT` | 1 | −100 |
| `CURRENCY` (EUR) | 1 | 200 |
| **Total** | **50** | **19,680,154** |

Reconciliation:

```text
19,680,154
− 11,390,127   (raw amount of the 30 excluded rows)
+    666,873   (USD uplift for O006: 27 × 24,700 − 27)
=  8,956,900   (correct revenue)
```

The report overstates revenue by **10,723,254 VND** (19,680,154 − 8,956,900). It is about 2.2× the correct revenue.

## 3. How the results were reconciled

### Row accounting

```text
50 raw rows
−  5 duplicate order_id rows
= 45 distinct order_ids
− 22 non-COMPLETED order_ids (8 PENDING + 7 CANCELLED + 7 REFUNDED)
= 23 first-occurrence COMPLETED order_ids
−  1 missing amount (O012, row 25)
−  1 negative amount (O018, row 46)
−  1 unsupported currency (O024, row 39)
= 20 valid orders
```

Every input row appears exactly once in `clean.csv` or `excluded.csv`. The 30 excluded rows have unique CSV row numbers in 2..51. `valid_orders` equals the number of `clean.csv` rows.

### Revenue checks

- `summary.revenue_vnd` = sum of `clean.csv.revenue_vnd` = sum of `revenue_by_customer` = 8,956,900.
- Every `revenue_vnd` is a non-negative integer. O030 has revenue 0 and is still one valid order.
- O006 appears exactly once in `clean.csv` at 666,900 VND; row 32 is a duplicate and is not converted twice.
- No `order_id` is repeated in `clean.csv`.
- The draft total is explained by the identity in section 2.

### Reproduce and compare

```bash
python3 src/part1_solution.py samples/orders.csv --out-dir /tmp/a07-recheck
diff -u clean.csv /tmp/a07-recheck/clean.csv
diff -u excluded.csv /tmp/a07-recheck/excluded.csv
diff -u summary.json /tmp/a07-recheck/summary.json
python3 tools/reconcile_part1.py
```

`tools/reconcile_part1.py` does not import the solution. It re-reads the raw CSV and the produced files, recomputes rows, reasons, customer totals, USD conversion and the 19,680,154 identity, then prints `PASS`/`FAIL` for 22 checks.

### Other tools

The same checks can be done in a spreadsheet or SQL:

```sql
SELECT COUNT(*) AS valid_orders, SUM(revenue_vnd) AS revenue_vnd FROM clean;
SELECT customer_id, SUM(revenue_vnd) FROM clean GROUP BY customer_id;
SELECT reason, COUNT(*) FROM excluded GROUP BY reason;
```

The results must match `summary.json` and the tables above.
