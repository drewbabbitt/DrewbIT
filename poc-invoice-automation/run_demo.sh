#!/bin/bash
# DrewbIT POC demo — process the bundled sample batch end to end.
set -euo pipefail
cd "$(dirname "$0")"
python3 src/ap_bot.py --pos data/purchase_orders.csv --invoices data/invoices.csv --out out
echo
echo "--- ledger ---"
cat out/ledger.csv
echo
echo "--- exceptions ---"
cat out/exceptions.csv
