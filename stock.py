"""Delhi NCR branch, end of 17 Dec 2026. Run with Python 3, no packages needed."""
import argparse
import csv
from collections import Counter
from datetime import date, timedelta
from decimal import Decimal as D, ROUND_HALF_UP
from math import ceil

from audit import ADJUSTMENT, ALIAS, BULK, DAYS, OPEN, PRIMARY, ROOT, TODAY, audit

SUPPLIER = "S03"
LOW, TARGET, HIGH = 7, 15, 18
OUT = ROOT / "results"


def amount(n, places=2):
    return D(n).quantize(D(1).scaleb(-places), rounding=ROUND_HALF_UP)


def measure(sold, packs, rate, days=DAYS):
    """Compare before rounding. Only the purchase quantity needs whole packs."""
    daily = D(sold) / days
    cover = D(packs * days) / sold if sold else None
    if not sold:
        status = "No sales"
    elif packs * days <= LOW * sold:
        status = "Within 7"
    elif packs * days > HIGH * sold:
        status = "Over 18"
    else:
        status = "Above 7 to 18"
    excess = max(D(0), D(packs * days - HIGH * sold) / days) if sold else D(0)
    need = D(TARGET * sold) / days
    buy = max(0, ceil(need) - packs)
    return dict(daily_packs=daily, cover_days=cover, status=status, excess_packs=excess,
                excess_inr=excess * rate, idle_inr=0 if sold else packs * rate,
                need_15d=need, target_packs=ceil(need), order_packs=buy, order_inr=buy * rate)


def analyse(items, sales, stock, *, days=DAYS, combine=True, repeat=False, empty_bin=False):
    """Aggregate invoices and batches independently to avoid multiplying either quantity."""
    def code(row):
        c = row["item_code"]
        return PRIMARY if c == ALIAS and combine else c

    gross, special = Counter(), Counter()
    for row in sales:
        gross[code(row)] += row["qty"]
        if row["invoice_no"] == BULK and not repeat:
            special[code(row)] += row["qty"]

    recorded, adjustments, expired = Counter(), Counter(), Counter()
    for row in stock:
        c = code(row)
        recorded[c] += row["qty"]
        if (c, row["batch_no"]) == ADJUSTMENT:
            adjustments[c] += row["qty"]
        elif date.fromisoformat(row["expiry_date"]) <= TODAY:
            expired[c] += row["qty"]

    result = []
    for item in items:
        c = item["item_code"]
        if combine and c == ALIAS:
            continue
        sold = gross[c] - special[c]
        packs = recorded[c] - adjustments[c] - expired[c]
        if empty_bin and c == "I111":
            packs = 0
        row = {k: item[k] for k in ("item_code", "item_name", "supplier_code",
                                    "supplier_name", "purchase_rate")}
        row.update(source_codes="I020 + I152" if combine and c == PRIMARY else c,
                   invoiced=gross[c], exceptional=special[c], normal_sales=sold,
                   recorded=recorded[c], adjustment=adjustments[c], expired=expired[c],
                   usable=packs, basis_days=days)
        row.update(measure(sold, packs, item["purchase_rate"], days))
        row["check"] = {
            "I020": "Verify I020/I152 match before buying",
            "I152": "Check if this is I020 before buying",
            "I111": "Hold until counted and ADJ-1107 checked",
            "I069": "Segregate expired batch 0524D161",
        }.get(c, "")
        if special[c]:
            row["check"] = "Confirm whether INV-11748 will repeat"
        result.append(row)
    return result


def summary(case, rows):
    order = [r for r in rows if r["supplier_code"] == SUPPLIER]
    return dict(case=case, products=len(rows), out=sum(r["usable"] == 0 for r in rows),
                within_7=sum(r["status"] == "Within 7" for r in rows),
                over_18=sum(r["status"] == "Over 18" for r in rows),
                excess_inr=amount(sum(r["excess_inr"] for r in rows)),
                no_sales=sum(r["status"] == "No sales" for r in rows),
                idle_inr=amount(sum(r["idle_inr"] for r in rows)),
                s03_packs=sum(r["order_packs"] for r in order),
                s03_inr=amount(sum(r["order_inr"] for r in order)))


def write_csv(name, rows, columns=None):
    columns = columns.split() if columns else list(rows[0])
    precision = {"daily_packs": 6, "excess_packs": 6, "need_15d": 6,
                 "excess_inr": 2 if name == "scenarios" else 3}
    with (OUT / (name + ".csv")).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: amount(row[k], precision.get(k, 2))
                             if isinstance(row[k], D) else row[k] for k in columns})


def expiry_watch(stock, rows):
    """Compare cumulative stock expiring by each date with demand through that date."""
    due = Counter()
    for b in stock:
        if b["expiry_date"]:
            end = date.fromisoformat(b["expiry_date"])
            if TODAY < end <= TODAY + timedelta(days=DAYS):
                due[b["item_code"], end] += b["qty"]
    sales = {r["item_code"]: r["normal_sales"] for r in rows}
    running = Counter()
    watch = []
    for c, end in sorted(due):
        running[c] += due[c, end]
        demand = D(sales[c] * (end - TODAY).days) / DAYS
        watch.append(dict(item_code=c, expiry=end, packs_due=due[c, end],
                          cumulative_due=running[c], expected_sales=demand,
                          possible_left=max(D(0), running[c] - demand)))
    return sorted(watch, key=lambda r: (-r["possible_left"], r["expiry"]))


def explain(row, sales, stock):
    r = row
    print(f'\n{r["source_codes"]}  {r["item_name"]}  /  {r["supplier_name"]}')
    sources = r["source_codes"].split(" + ")
    for code in sources:
        lines = [s["qty"] for s in sales if s["item_code"] == code]
        lots = [f'{b["batch_no"]} ({b["qty"]})' for b in stock if b["item_code"] == code]
        print(f'{code}: {len(lines)} invoice lines, {sum(lines)} packs. '
              f'Batches: {", ".join(lots) or "none"}.')
    print(f'Normal sales = {r["invoiced"]} invoiced - {r["exceptional"]} exceptional'
          f' = {r["normal_sales"]} packs over {r["basis_days"]} days.')
    print(f'Usable = {r["recorded"]} recorded - ({r["adjustment"]}) adjustment'
          f' - {r["expired"]} expired = {r["usable"]} packs.')
    if r["cover_days"] is None:
        print(f'No sales. Cover undefined. Idle value INR {r["idle_inr"]:,.2f}.')
    else:
        print(f'Days = {r["usable"]} x {r["basis_days"]} / {r["normal_sales"]} '
              f'= {r["cover_days"]:.2f} ({r["status"]}).')
        print(f'Above 18 days = {r["excess_packs"]:.2f} packs x INR {r["purchase_rate"]} '
              f'= INR {r["excess_inr"]:,.2f}.')
    if r["supplier_code"] == SUPPLIER:
        print(f'15-day need {r["need_15d"]:.4f}. Round up to {r["target_packs"]}, '
              f'subtract {r["usable"]}, floor at zero. Draft {r["order_packs"]} packs.')
    if r["check"]:
        print(r["check"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--item", type=str.upper, help="Show one calculation, e.g. I026")
    args = parser.parse_args()
    data = audit()
    rows = analyse(*data)
    OUT.mkdir(exist_ok=True)
    write_csv("stock_cover", rows)
    ordered = [r for r in rows if r["supplier_code"] == SUPPLIER]
    write_csv("order_S03", ordered, "source_codes item_name invoiced exceptional normal_sales "
              "daily_packs need_15d target_packs usable order_packs purchase_rate order_inr check")
    short = sorted((r for r in rows if r["status"] == "Within 7"), key=lambda r: r["cover_days"])
    high = sorted((r for r in rows if r["status"] == "Over 18"), key=lambda r: -r["excess_inr"])
    common = "source_codes item_name supplier_code usable normal_sales daily_packs cover_days "
    write_csv("within_7", short, common + "check")
    write_csv("over_18", high, common + "excess_packs purchase_rate excess_inr check")
    write_csv("no_sales", [r for r in rows if not r["normal_sales"]],
              "item_code item_name supplier_code usable purchase_rate idle_inr")
    write_csv("expiry_watch", expiry_watch(data[2], rows))
    # Change one assumption per comparison. Preserve a full 152-code view too.
    separate = analyse(*data, combine=False)
    working = analyse(*data, days=len(OPEN))
    write_csv("by_original_code", separate)
    write_csv("open_day_basis", working)
    base = summary("Calendar days", rows)
    write_csv("scenarios", [base, summary("Separate I020 and I152", separate),
              summary("Include INV-11748", analyse(*data, repeat=True)),
              summary("I111 count is zero", analyse(*data, empty_bin=True)),
              summary("All targets in open days", working)])
    print(f'\n{len(rows)} products | {len(short)} within 7 days ({base["out"]} out) | '
          f'{len(high)} over 18 days: INR {base["excess_inr"]:,.2f}')
    print(f'{base["no_sales"]} with no sales: INR {base["idle_inr"]:,.2f} separately.')
    print(f'S03 draft: {base["s03_packs"]} packs, INR {base["s03_inr"]:,.2f}. '
          'Hold I111 for recount. See results/.')
    if args.item:
        match = next((r for r in rows if args.item in r["source_codes"].split()), None)
        if match is None:
            parser.error("Unknown item code")
        explain(match, data[1], data[2])


if __name__ == "__main__":
    main()
