# Stock review for a Delhi NCR distributor

**17 December 2026, close of business** · [Owner note](OWNER_NOTE.md) · [Printable review and order](Stock_Review.pdf) · [Data checks and assumptions](CHECKS.md)

Five products are out and 30 more have at most a week left. Meanwhile, 62 selling products hold **₹6,82,127.65** above 18 days of demand. Start by checking incoming deliveries for the five shortages and pausing fresh commitments on the largest excess lines. Verify the two stock records flagged below.

| Result | Where to check it |
| --- | --- |
| 35 products at or below 7 days, including five at zero | [Priority list](results/within_7.csv) |
| 62 above 18 days, ranked by excess at purchase cost | [Excess by item](results/over_18.csv) |
| Three with no sales, worth ₹1,26,200 separately | [No sales](results/no_sales.csv) |
| Kestrel Lifesciences, S03. 261 packs for ₹16,858.36 including 28 on hold | [All draft lines](results/order_S03.csv) |
| 151 planned products and all 152 original codes | [Planning view](results/stock_cover.csv) · [No pooling](results/by_original_code.csv) |
| One potential short-dated surplus, I075 | [Expiry watch](results/expiry_watch.csv) |
| Effect of changing one decision at a time | [Alternatives](results/scenarios.csv) · [Open-day calculations](results/open_day_basis.csv) |

## Rerun from the repository root

Python 3.9 or newer with the standard library is enough. No database server, packages or network connection are needed.

```sh
python3 audit.py
python3 stock.py
python3 stock.py --item I026
python3 -m unittest -v
```

The stock script runs the audit first and rewrites the nine CSV files in `results/`. Choose any original code after `--item` to see the invoices in aggregate, the batch quantities and the arithmetic. The PDF and written notes are snapshots of this review. The files under [data](data/) are the unchanged, fictional inputs supplied for the exercise.

## How to read one line

For **I026**, the branch sold 1,112 packs. One hospital invoice accounts for 800. That leaves 312 packs of routine demand over 90 calendar days. The shelf holds 19.

- Daily sales = 312 / 90 = 3.4667 packs, displayed here to four places.
- Days of stock = 19 × 90 / 312 = 5.48 days. This makes the seven-day list.
- The 15-day target is 312 × 15 / 90 = 52. Subtract 19 to order **33 packs**, costing 33 × ₹96 = **₹3,168**.

For **I047**, 844 usable packs less 2,298 × 18 / 90 leaves **384.4 excess packs**. Multiply by ₹357.27 to get **₹1,37,334.59** at purchase cost.

## Rules and limits

1. The sales window is 19 Sep through 17 Dec 2026 inclusive. I used calendar days so a week means seven days including Sunday. The 77-open-day view shows the alternative if buyers mean trading days. A date with no sale still belongs in the period.
2. I excluded only INV-11748 from normal demand, provisionally linked I152 to I020, excluded the expired I069 batch and held I111 for a count. These are explicit decisions for this snapshot. [Evidence and consequences](CHECKS.md) include what would happen if each judgment changed.
3. I kept suppliers separate and summed sales and batches before combining them. No stock row means zero. No sales means unknown cover and a separate stock value. The thresholds use unrounded figures. Seven qualifies as low. Exactly 18 does not qualify as excess.
4. Excess value = max(0, usable packs - normal sales × 18 / 90) × purchase rate. It can contain fractions of a pack because it measures estimated value above a target. The base CSV keeps three decimal places for rupees. Rounding the sum once gives ₹6,82,127.65. Rounding each line first adds one paisa.
5. Draft quantity = max(0, rounded-up 15-day requirement - usable stock). The order covers all 19 S03 source codes across 18 planning lines, including zero buys. There is no information on open orders, lead times or minimum lots. Check these before placing an order.
6. The 90-day expiry check assumes the earliest expiry sells first and demand continues through the printed date. It is a warning, not an additional loss estimate. Sales history alone cannot establish lost demand or the cause of a stockout.

The tests include an independent SQLite aggregation of the original files. It checks sales, usable stock, coverage category, excess value and the minimum whole-pack order for every planning line.

## Run the same checks on EC2

[Linux setup and GitHub access](SETUP.md) · [AWS launch and SSH instructions](EC2.md)

From the Ubuntu instance, run the four commands in the rerun section above. Then run `git diff --exit-code -- results/` to compare the regenerated CSVs with this review. An empty diff and exit code zero mean the results match.
