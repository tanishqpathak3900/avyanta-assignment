"""Check the supplied snapshot before calculating demand or stock cover."""
import csv
import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
FIRST, TODAY = date(2026, 9, 19), date(2026, 12, 17)
DAYS = (TODAY - FIRST).days + 1
OPEN = {FIRST + timedelta(days=n) for n in range(DAYS)
        if (FIRST + timedelta(days=n)).weekday() != 6}
BULK = "INV-11748"
ALIAS, PRIMARY = "I152", "I020"
ADJUSTMENT = ("I111", "ADJ-1107")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(name, fields, keys):
    """Keep each CSV untouched. Reject missing fields and duplicate business keys."""
    with (ROOT / "data" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        require(reader.fieldnames == fields.split(), f"{name}: unexpected headers")
        rows = list(reader)
    seen = set()
    for number, row in enumerate(rows, 2):
        key = tuple(row[k] for k in keys.split())
        require(key not in seen, f"{name} line {number}: duplicate key {key}")
        seen.add(key)
        for field, value in row.items():
            if name == "stock_today" and key == ADJUSTMENT and field == "expiry_date":
                continue
            require(field is not None and value and value.strip() == value,
                    f"{name} line {number}: check {field}")
    return rows


def audit():
    suppliers = load("suppliers", "supplier_code supplier_name city", "supplier_code")
    items = load("items", "item_code item_name supplier_code purchase_rate mrp", "item_code")
    sales = load("sales_90d", "invoice_date invoice_no customer_name item_code qty",
                 "invoice_no item_code")
    stock = load("stock_today", "item_code batch_no expiry_date qty", "item_code batch_no")
    supplier_names = {r["supplier_code"]: r["supplier_name"] for r in suppliers}
    codes = {r["item_code"] for r in items}
    similar = defaultdict(list)
    for item in items:
        supplier = item["supplier_code"]
        code = item["item_code"]
        require(supplier in supplier_names, f"{code}: supplier missing")
        item["supplier_name"] = supplier_names[supplier]
        item["purchase_rate"] = Decimal(item["purchase_rate"])
        require(0 < item["purchase_rate"] <= Decimal(item["mrp"]), f"{code}: review price")
        normal = re.sub("[^a-z0-9]", "", item["item_name"].lower())
        similar[supplier, normal].append(code)
    pairs = [sorted(group) for group in similar.values() if len(group) > 1]
    require(pairs == [[PRIMARY, ALIAS]], f"Recheck possible duplicates: {pairs}")
    prices = {(r["purchase_rate"], r["mrp"]) for r in items if r["item_code"] in pairs[0]}
    require(len(prices) == 1, "Possible duplicate has different prices. Review mapping.")

    headers, dates, invoices = {}, set(), Counter()
    for row in sales:
        number = row["invoice_no"]
        day = date.fromisoformat(row["invoice_date"])
        row["qty"] = int(row["qty"])
        require(row["item_code"] in codes and row["qty"] > 0, f"Check sale {number}")
        header = (day, row["customer_name"])
        require(headers.setdefault(number, header) == header, f"Conflicting invoice {number}")
        dates.add(day)
        invoices[number] += row["qty"]
    require(dates == OPEN, "Check sales dates, missing open days or Sunday entries")
    largest, second = invoices.most_common(2)
    require(largest[0] == BULK and largest[1] > 10 * second[1], "Revisit the bulk invoice")

    expired, adjustments = [], []
    for row in stock:
        key = row["item_code"], row["batch_no"]
        require(key[0] in codes, f"No item for batch {key}")
        row["qty"] = int(row["qty"])
        if key == ADJUSTMENT:
            require(row["qty"] < 0 and not row["expiry_date"], "Review the adjustment")
            adjustments.append(row)
        else:
            require(row["qty"] > 0, f"Check stock quantity {key}")
            expiry = date.fromisoformat(row["expiry_date"])
            if expiry <= TODAY:
                expired.append(row)
    missing = sorted(codes - {r["item_code"] for r in stock})
    idle = sorted(codes - {r["item_code"] for r in sales})
    print(f"Checked {len(items)} codes, {len(suppliers)} suppliers, {len(sales):,} lines, "
          f"{len(invoices):,} invoices and {len(stock)} stock rows.")
    print(f"{DAYS} calendar days / {len(dates)} open. No unmatched codes or duplicate keys.")
    print("No stock row:", *missing, "| No sales:", *idle)
    print(f"Check {PRIMARY} + {ALIAS}, {len(expired)} expired lot(s), "
          f"{len(adjustments)} adjustment(s) and {BULK} ({largest[1]:,} vs {second[1]} packs).")
    return items, sales, stock


if __name__ == "__main__":
    audit()
