# POC — AP Invoice Intake & Match Bot

DrewbIT's flagship use case, proven end to end: **accounts-payable invoice intake** for SMBs that still process invoices by hand (or worse, by spreadsheet).

## What it does

Reads an intake batch of invoice records, matches every invoice against the company's purchase orders, and routes each one to:

- **`out/ledger.csv`** — cleared invoices, ready to post, or
- **`out/exceptions.csv`** — flagged invoices with a human-readable reason.

## Match rules (in order)

| Status | Meaning |
| --- | --- |
| `NO_PO` | No purchase order exists for the invoice's PO number |
| `TOTAL_MISMATCH` | `qty × unit_price` ≠ invoice total (bad data / fat fingers) |
| `PRICE_VARIANCE` | Unit price deviates > 2% from the PO price (vendor overbilling) |
| `OVER_PO_LIMIT` | Invoice total exceeds the PO amount (needs approval routing) |
| `DUPLICATE` | Same vendor + PO + amount was already cleared (double payment) |
| `CLEAN` | Passed every check — posted to ledger |

Every invoice gets exactly one verdict; the first failure wins. Deterministic, auditable, fast.

## Quickstart

```bash
./run_demo.sh
```

or:

```bash
python3 src/ap_bot.py --pos data/purchase_orders.csv --invoices data/invoices.csv --out out
```

Run the tests (stdlib only, no dependencies):

```bash
python3 -m unittest discover -s tests -v
```

## Sample results

From the bundled 8-invoice batch: **3 cleared to ledger, 5 flagged** — including a duplicate-payment attempt, a vendor price overcharge, an over-PO-limit invoice, a corrupted total, and a no-PO invoice. Every dollar of the flagged total is money the business would otherwise have paid twice, overpaid, or paid without authorization.

## Why it matters

Manual AP processing is slow, error-prone, and invisible cost: every invoice keyed by hand is minutes of labor plus audit risk. This bot compresses the whole intake step to a single command and produces a clean audit trail — ledger on one side, exceptions with reasons on the other. An SMB running hundreds of invoices a month gets that time back and stops overpaying vendors.

## Production roadmap (per client engagement)

1. **Email intake** — watch an `ap@` inbox, detach PDFs, queue them.
2. **OCR / LLM extraction** — pull structured fields from PDF invoices.
3. **ERP posting** — write to QuickBooks / Xero / ERP via API.
4. **Approval routing** — `OVER_PO_LIMIT` goes to a human queue with context attached.
5. **Monitoring** — daily digest, anomaly alerts, aging report.

Each step is a billable sprint on the same skeleton — the retainer model in the DrewbIT business plan.
