#!/usr/bin/env python3
"""DrewbIT POC — AP Invoice Intake & Match Bot.

Reads a batch of invoice records, matches each against the company's
purchase orders, and routes invoices to a cleared ledger or an
exceptions queue with a human-readable reason.

Stdlib only. Deterministic. Auditable.
"""
from __future__ import annotations

import argparse
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

PRICE_TOLERANCE = 0.02  # unit price may deviate at most 2% from the PO
CENT = 0.01             # money comparisons


def load_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as fh:
        return [dict(row) for row in csv.DictReader(fh)]


def load_purchase_orders(path: Path) -> dict[str, dict]:
    return {r["po_number"]: r for r in load_csv(path)}


def money(value: str) -> float:
    return float(value)


def evaluate(invoice: dict, pos: dict[str, dict], seen: set) -> tuple[str, str]:
    """Return (status, reason) for a single invoice row. First failure wins."""
    po_number = (invoice.get("po_number") or "").strip()
    if po_number not in pos:
        return "NO_PO", f"no purchase order on file for '{po_number or '(blank)'}'"

    po = pos[po_number]
    qty = money(invoice["qty"])
    unit = money(invoice["unit_price"])
    total = money(invoice["total"])

    calculated = round(qty * unit, 2)
    if abs(calculated - total) > CENT:
        return "TOTAL_MISMATCH", f"qty x price = {calculated:.2f} but total = {total:.2f}"

    po_unit = money(po["unit_price"])
    if po_unit > 0 and abs(unit - po_unit) / po_unit > PRICE_TOLERANCE:
        return (
            "PRICE_VARIANCE",
            f"unit price {unit:.2f} vs PO {po_unit:.2f} (deviation > {PRICE_TOLERANCE:.0%})",
        )

    po_amount = money(po["po_amount"])
    if total > po_amount + CENT:
        return "OVER_PO_LIMIT", f"total {total:.2f} exceeds PO {po_amount:.2f}"

    key = (invoice["vendor"].strip().lower(), po_number, round(total, 2))
    if key in seen:
        return "DUPLICATE", "same vendor + PO + amount already cleared this run"

    return "CLEAN", "matched all checks"


def process(invoice_csv: Path, po_csv: Path, out_dir: Path) -> dict:
    pos = load_purchase_orders(po_csv)
    invoices = load_csv(invoice_csv)
    out_dir.mkdir(parents=True, exist_ok=True)

    ledger: list[dict] = []
    exceptions: list[dict] = []
    seen: set = set()

    for inv in invoices:
        status, reason = evaluate(inv, pos, seen)
        if status == "CLEAN":
            seen.add((inv["vendor"].strip().lower(), inv["po_number"], round(money(inv["total"]), 2)))
            ledger.append(
                {
                    "invoice_id": inv["invoice_id"],
                    "po_number": inv["po_number"],
                    "vendor": inv["vendor"],
                    "qty": inv["qty"],
                    "unit_price": inv["unit_price"],
                    "total": inv["total"],
                    "invoice_date": inv["invoice_date"],
                }
            )
        else:
            exceptions.append(
                {
                    "invoice_id": inv["invoice_id"],
                    "status": status,
                    "reason": reason,
                    "vendor": inv["vendor"],
                    "total": inv["total"],
                }
            )

    ledger_path = out_dir / "ledger.csv"
    exceptions_path = out_dir / "exceptions.csv"
    for path, rows, fields in (
        (ledger_path, ledger, list(ledger[0].keys()) if ledger else []),
        (exceptions_path, exceptions, list(exceptions[0].keys()) if exceptions else []),
    ):
        with path.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    summary = {
        "processed": len(invoices),
        "cleared": len(ledger),
        "cleared_amount": round(sum(money(r["total"]) for r in ledger), 2),
        "flagged": len(exceptions),
        "flagged_amount": round(sum(money(r["total"]) for r in exceptions), 2),
        "ledger_path": str(ledger_path),
        "exceptions_path": str(exceptions_path),
        "by_status": {},
    }
    for row in exceptions:
        summary["by_status"][row["status"]] = summary["by_status"].get(row["status"], 0) + 1
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description="AP Invoice Intake & Match Bot (DrewbIT POC)")
    parser.add_argument("--pos", type=Path, default=Path("data/purchase_orders.csv"))
    parser.add_argument("--invoices", type=Path, default=Path("data/invoices.csv"))
    parser.add_argument("--out", type=Path, default=Path("out"))
    args = parser.parse_args()

    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    summary = process(args.invoices, args.pos, args.out)

    print(f"DrewbIT AP Match Bot — run {stamp}")
    print(f"  processed: {summary['processed']}")
    print(f"  cleared:   {summary['cleared']}  (${summary['cleared_amount']:,.2f})")
    print(f"  flagged:   {summary['flagged']}  (${summary['flagged_amount']:,.2f})")
    for status, count in sorted(summary["by_status"].items()):
        print(f"    {status:<16} {count}")
    print(f"  ledger    -> {summary['ledger_path']}")
    print(f"  exceptions-> {summary['exceptions_path']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
