"""Unit tests for the AP Match Bot — stdlib unittest, no dependencies."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ap_bot import evaluate, process  # noqa: E402


POS = {
    "PO-001": {"po_number": "PO-001", "vendor": "Acme", "unit_price": "10.00", "po_amount": "1000.00"},
}


def invoice(**over):
    row = {
        "invoice_id": "INV-1",
        "po_number": "PO-001",
        "vendor": "Acme",
        "qty": "10",
        "unit_price": "10.00",
        "total": "100.00",
        "invoice_date": "2026-12-01",
    }
    row.update(over)
    return row


class EvaluateTests(unittest.TestCase):
    def test_clean(self):
        self.assertEqual(evaluate(invoice(), POS, set())[0], "CLEAN")

    def test_no_po(self):
        self.assertEqual(evaluate(invoice(po_number="PO-XXX"), POS, set())[0], "NO_PO")

    def test_total_mismatch(self):
        self.assertEqual(evaluate(invoice(total="999.00"), POS, set())[0], "TOTAL_MISMATCH")

    def test_price_variance(self):
        self.assertEqual(evaluate(invoice(unit_price="12.00", total="120.00"), POS, set())[0], "PRICE_VARIANCE")

    def test_over_po_limit(self):
        # 150 x 10.00 = 1500 > PO 1000, price matches PO so limit check fires
        self.assertEqual(evaluate(invoice(qty="150", total="1500.00"), POS, set())[0], "OVER_PO_LIMIT")

    def test_duplicate(self):
        seen = {("acme", "PO-001", 100.00)}
        self.assertEqual(evaluate(invoice(), POS, seen)[0], "DUPLICATE")

    def test_within_tolerance_is_clean(self):
        # 10.20 vs 10.00 = 2.0% -> exactly at tolerance boundary
        status, _ = evaluate(invoice(unit_price="10.20", total="102.00"), POS, set())
        self.assertEqual(status, "CLEAN")  # deviation must be strictly > 2%


class ProcessTests(unittest.TestCase):
    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "invoices.csv").write_text(
                "invoice_id,po_number,vendor,qty,unit_price,total,invoice_date\n"
                "INV-A,PO-001,Acme,10,10.00,100.00,2026-12-01\n"
                "INV-B,PO-9,Acme,10,10.00,100.00,2026-12-02\n",
                encoding="utf-8",
            )
            (tmp / "pos.csv").write_text(
                "po_number,vendor,unit_price,po_amount\nPO-001,Acme,10.00,1000.00\n",
                encoding="utf-8",
            )
            summary = process(tmp / "invoices.csv", tmp / "pos.csv", tmp / "out")
            self.assertEqual(summary["processed"], 2)
            self.assertEqual(summary["cleared"], 1)
            self.assertEqual(summary["flagged"], 1)
            self.assertEqual(summary["by_status"], {"NO_PO": 1})
            ledger = (tmp / "out" / "ledger.csv").read_text(encoding="utf-8")
            self.assertIn("INV-A", ledger)


if __name__ == "__main__":
    unittest.main()
