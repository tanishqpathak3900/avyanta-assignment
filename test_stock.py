"""Boundary tests, source reconciliations and an independent SQL cross-check."""
import csv
import sqlite3
import unittest
from decimal import Decimal as D

from audit import audit, ROOT
from stock import analyse, amount, expiry_watch, measure, summary


class StockTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = audit()
        cls.rows = analyse(*cls.data)
        cls.by_code = {r["item_code"]: r for r in cls.rows}

    def test_boundaries(self):
        # One pack per day. Seven qualifies, eighteen does not.
        self.assertEqual(measure(90, 7, 10)["status"], "Within 7")
        self.assertEqual(measure(90, 18, 10)["excess_packs"], 0)
        self.assertEqual(measure(90, 19, 10)["excess_inr"], 10)
        self.assertEqual(measure(90, 19, 10)["order_packs"], 0)
        self.assertEqual(measure(91, 15, 10)["order_packs"], 1)
        self.assertFalse(self.by_code["I027"]["status"] == "Within 7")

    def test_totals_reconcile(self):
        self.assertEqual(len(self.rows), 151)
        self.assertEqual(sum(r["invoiced"] for r in self.rows), 55085)
        self.assertEqual(sum(r["normal_sales"] for r in self.rows), 55085 - 2600)
        self.assertEqual(sum(r["usable"] for r in self.rows), 14964 + 150 - 80)
        self.assertEqual(sum(r["status"] == "Within 7" for r in self.rows), 35)
        self.assertEqual(sum(r["status"] == "Over 18" for r in self.rows), 62)
        self.assertEqual(amount(sum(r["excess_inr"] for r in self.rows)), D("682127.65"))

    def test_zero_sales_and_zero_stock(self):
        self.assertIsNone(self.by_code["I071"]["cover_days"])
        self.assertEqual(sum(r["idle_inr"] for r in self.rows), 126200)
        self.assertEqual({r["item_code"] for r in self.rows if not r["usable"]},
                         {"I006", "I044", "I051", "I098", "I104"})

    def test_provisional_decisions(self):
        self.assertEqual(self.by_code["I020"]["normal_sales"], 309 + 125)
        self.assertEqual(self.by_code["I111"]["order_packs"], 28)
        self.assertEqual(self.by_code["I069"]["usable"], 40)
        self.assertEqual(self.by_code["I026"]["order_packs"], 33)
        self.assertEqual(self.by_code["I114"]["order_packs"], 47)
        self.assertEqual(summary("", self.rows)["s03_inr"], D("16858.36"))
        self.assertEqual(summary("", self.rows)["s03_packs"], 261)
        for kw, expected in [({"combine": False}, 282), ({"repeat": True}, 595),
                             ({"empty_bin": True}, 333), ({"days": 77}, 354)]:
            self.assertEqual(summary("", analyse(*self.data, **kw))["s03_packs"], expected)

    def test_expiry(self):
        risk = [r for r in expiry_watch(self.data[2], self.rows) if r["possible_left"]]
        self.assertEqual(len(risk), 1)
        self.assertEqual((risk[0]["item_code"], amount(risk[0]["possible_left"])), ("I075", D("8.31")))

    def test_minimum_order(self):
        for r in self.rows:
            if r["supplier_code"] == "S03":
                after = r["usable"] + r["order_packs"]
                self.assertGreaterEqual(after * 90, r["normal_sales"] * 15)
                if r["order_packs"]:
                    self.assertLess((after - 1) * 90, r["normal_sales"] * 15)

    def test_against_sql(self):
        # Re-read the original CSVs without reusing the Python aggregation.
        db = sqlite3.connect(":memory:")
        for source in ("items", "stock_today", "sales_90d"):
            with (ROOT / "data" / (source + ".csv")).open(newline="") as file:
                records = csv.reader(file)
                names = next(records)
                db.execute(f"CREATE TABLE {source} ({','.join(names)})")
                marks = ",".join("?" for _ in names)
                db.executemany(f"INSERT INTO {source} VALUES ({marks})", records)
        sql = """
        WITH sales AS (
          SELECT CASE WHEN item_code='I152' THEN 'I020' ELSE item_code END AS code,
                 SUM(CAST(qty AS INTEGER)) AS n
          FROM sales_90d WHERE invoice_no <> 'INV-11748' GROUP BY 1
        ), bins AS (
          SELECT item_code, SUM(CAST(qty AS INTEGER)) AS q
          FROM stock_today WHERE expiry_date > '2026-12-17' AND CAST(qty AS INTEGER)>0
          GROUP BY item_code
        ), base AS (
          SELECT i.item_code, COALESCE(n,0) AS sold, COALESCE(q,0) AS packs,
                 ROUND(100*purchase_rate) AS paise
          FROM items i LEFT JOIN sales s ON s.code=i.item_code
          LEFT JOIN bins b ON b.item_code=i.item_code WHERE i.item_code <> 'I152'
        )
        SELECT item_code, sold, packs, MAX(0,(sold+5)/6 - packs),
               CASE WHEN sold=0 THEN 0 ELSE MAX(0,5*packs-sold)*paise END,
               CASE WHEN sold=0 THEN 'No sales' WHEN 90*packs<=7*sold THEN 'Within 7'
                    WHEN 5*packs>sold THEN 'Over 18' ELSE 'Above 7 to 18' END
        FROM base
        """
        checks = db.execute(sql).fetchall()
        db.close()
        self.assertEqual(len(checks), len(self.rows))
        for code, sold, packs, order, fifths_of_paise, status in checks:
            r = self.by_code[code]
            self.assertEqual((r["normal_sales"], r["usable"], r["order_packs"],
                              r["excess_inr"] * 500, r["status"]),
                             (sold, packs, order, fifths_of_paise, status), code)


if __name__ == "__main__":
    unittest.main()
