#!/usr/bin/env bash
# Re-run every artifact and verification step from the submission directory.
set -euo pipefail
cd "$(dirname "$0")"

python3 src/part1_solution.py samples/orders.csv --out-dir .

python3 src/pricing_v1.py samples/sample_v1.json > results/sample_v1_output.json
python3 src/pricing_v2.py samples/sample_v2.json > results/sample_v2_output.json
python3 src/pricing_v1.py samples/edge_cases_v1.json > results/edge_cases_v1_output.json
python3 src/pricing_v2.py samples/edge_cases_v2.json > results/edge_cases_v2_output.json

python3 -m unittest discover -s tests -v 2>&1 | tee results/test_run.txt
python3 tools/reconcile_part1.py | tee results/part1_reconciliation.txt

echo "All artifacts and checks completed."
