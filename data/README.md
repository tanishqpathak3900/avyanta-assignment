# The data

A medicine distributor in Delhi NCR, one branch. The company, its suppliers, customers and all figures are made up.

- **Today** is 17 December 2026. Stock is as at the end of that day.
- **Sales** cover the last 90 days: 19 September to 17 December 2026. The branch is closed on Sundays.
- **Quantities** are in packs, the unit the branch sells (a strip, a bottle, a pen).
- **Money** is in rupees. Value stock at `purchase_rate`.
- **Task 3** (the draft order) is for supplier **S03, Kestrel Lifesciences**.
- The same medicine can come from more than one supplier. Those are separate products with separate codes.

## Files

### items.csv: one row per product

| Column | Meaning |
| --- | --- |
| item_code | Product code |
| item_name | Medicine, strength, form and pack |
| supplier_code | Who we buy it from (see suppliers.csv) |
| purchase_rate | What we pay per pack, in rupees |
| mrp | Maximum retail price per pack, in rupees |

### suppliers.csv: one row per supplier

| Column | Meaning |
| --- | --- |
| supplier_code | Supplier code |
| supplier_name | Company name |
| city | Where it ships from |

### sales_90d.csv: one row per product on a sales invoice

| Column | Meaning |
| --- | --- |
| invoice_date | Date of the sale |
| invoice_no | Invoice number; one invoice can have many lines |
| customer_name | The chemist, hospital or clinic that bought it |
| item_code | Product code |
| qty | Packs sold |

### stock_today.csv: one row per batch in the godown today

| Column | Meaning |
| --- | --- |
| item_code | Product code |
| batch_no | Manufacturer's batch number |
| expiry_date | Batch expiry date |
| qty | Packs in stock |

A product with no row here has no stock.
