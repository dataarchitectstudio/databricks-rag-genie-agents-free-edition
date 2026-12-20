# Agent 2 · Bakehouse Sales Agent (structured data)

Answers sales, revenue, customer, supplier and review questions from the sample dataset `samples.bakehouse`, which ships with every Databricks workspace (including Free Edition). No setup is needed for the data.

## Create it (UI)
1. **Genie** → **New**.
2. **Name:** `Bakehouse Media and Sales Data Overview`
3. **Description:** paste the text below.
4. **Tables:** add the six tables listed below (from `samples.bakehouse`).
5. **Compute:** serverless SQL warehouse.
6. Add the **table descriptions**, **instructions**, **joins**, **measures/filters**, **example SQL** and **sample questions** below.
7. Add benchmarks (`sql/03_bakehouse_benchmark_queries.sql` has five with verified answers).

## Description
```
This Agent provides an integrated overview of Bakehouse franchise sales, customer reviews, transaction details, and supplier information to support business analytics and data-driven decision-making.  

**Capabilities:**  
- Analyze sales performance by franchise, product, customer demographics, and payment methods  
- Review and segment customer feedback to identify satisfaction trends and operational insights  
- Track suppliers, ingredients, and franchise locations to optimize supply chains  
- Explore transaction patterns and customer purchasing behaviors over time  
- Build, test, and apply machine learning models for forecasting sales and predicting customer preferences  

**Limitations:**  
- Does not include detailed product inventory or expense data  
- Lacks real-time, external market or competitor benchmarks  
- Analysis is based on synthetically generated data, not real-world business records
```

## Tables and descriptions
- `samples.bakehouse.media_customer_reviews` — Full-text customer reviews of Bakehouse franchises (204 reviews written May 20-31, 2024, covering all 48 franchises). One row is one complete review; new_id is the unique review ID. Ratings appear embedded in the review text (for example '4.5/5 stars') - there is no numeric rating column. Use this table to count reviews and for actual review dates.
- `samples.bakehouse.media_gold_reviews_chunked` — Searchable text chunks derived from the customer reviews (196 chunks). Use this table only to search review text by keyword. Never count chunk rows as reviews - count reviews in media_customer_reviews instead. The review_date here is a chunking/ingestion timestamp (all June 3, 2024), not the real review date. review_uri is a table-level storage path identical for every chunk - it is not a per-review key.
- `samples.bakehouse.sales_customers` — The 300 Bakehouse customers with names, contact details, and demographics (gender stored lowercase as 'female' or 'male'; plus city, state, country, continent). Linked to transactions by customerID - every transaction has a matching customer.
- `samples.bakehouse.sales_franchises` — The 48 Bakehouse franchise locations with name, city, district (neighborhood-level, for example Mission in San Francisco), country, size category (S/M/L/XL/XXL), geo coordinates, and one assigned supplierID. All 48 franchises have sales transactions. Many franchises reference supplierIDs that have no record in sales_suppliers - missing supplier details is a known data gap.
- `samples.bakehouse.sales_suppliers` — Ingredient suppliers (27 recorded). Each supplies one ingredient (for example cacao, vanilla, cane sugar) and serves exactly one franchise. The approved flag uses the strings 'Y' and 'N' - not booleans - and all recorded suppliers are currently approved.
- `samples.bakehouse.sales_transactions` — Point-of-sale transactions for Bakehouse franchises (3,333 rows covering May 1-17, 2024 only). One row is one transaction of a single product; transactionID is unique. Prices are stored as whole US dollars (no cents) and totalPrice is the extended amount for the row. paymentMethod values are lowercase: amex, mastercard, visa. Only six distinct products exist (for example Outback Oatmeal, Austin Almond Biscotti, Pearly Pies). All 48 franchises and all 300 customers appear in this table.

## General instructions
```
Bakehouse is a cookie and pastry franchise chain. This data covers franchise point-of-sale transactions, customers, ingredient suppliers, franchise locations, and customer reviews. All data is synthetic sample data.

Business definitions:
- Revenue means the Total Revenue measure. All prices and revenue are stored in whole US dollars with no cents.
- Each transaction is a single product purchase at a single franchise. Units sold means the Total Units Sold measure.
- Bakehouse sells six products (cookies and mini pies, for example Outback Oatmeal, Austin Almond Biscotti, Pearly Pies). Match products by their exact names.
- A franchise district is a neighborhood within its city (for example Mission in San Francisco), not a state or region. Franchise size is a category from S to XXL.

Data coverage windows:
- Sales transactions exist only for May 1-17, 2024. Reviews were written May 20-31, 2024. The two periods do not overlap; do not compare sales and review activity for the same days.
- Use the full Reviews table for real review dates. In the chunked reviews table, review_date is a processing timestamp (June 3, 2024) and is never the actual review date.

Reviews and ratings:
- Count reviews with the Review Count measure on the full Reviews table. Never count rows of the chunked reviews table as reviews; that table is only for searching review text.
- Ratings are embedded in the review text (for example '4.5/5 stars'). There is no numeric rating column; interpret sentiment and ratings from the text itself.

Suppliers:
- Each franchise has one assigned supplier, but many franchises reference suppliers that have no record in the Suppliers table. Missing supplier details is a known data gap, not a join error.
- All recorded suppliers are approved. Use the Approved Suppliers Only filter for supplier approval status; the flag uses the strings 'Y' and 'N', not booleans.

Value encodings:
- Payment methods are lowercase strings: amex, mastercard, visa.
- Customer gender is lowercase: female, male.
```

## Join relationships
- `samples.bakehouse.sales_transactions` → `samples.bakehouse.sales_franchises` on `t.franchiseID = f.franchiseID` — Many transactions per franchise. Every transaction has a matching franchise. Use this join to break sales down by franchise name, city, district, country, or size.
- `samples.bakehouse.sales_transactions` → `samples.bakehouse.sales_customers` on `t.customerID = c.customerID` — Many transactions per customer. Every transaction has a matching customer. Use this join to analyze sales by customer demographics such as gender, city, country, or continent.
- `samples.bakehouse.sales_franchises` → `samples.bakehouse.sales_suppliers` on `f.supplierID = s.supplierID` — Always use a LEFT JOIN from franchises to suppliers: many franchises reference supplierIDs that have no record in the suppliers table, so an inner join silently drops those franchises. Each matched supplier serves exactly one franchise.
- `samples.bakehouse.media_customer_reviews` → `samples.bakehouse.sales_franchises` on `r.franchiseID = f.franchiseID` — Many reviews per franchise. Every review has a matching franchise. Use this join to attribute review counts or review text to franchise names and locations.
- `samples.bakehouse.media_gold_reviews_chunked` → `samples.bakehouse.sales_franchises` on `cr.franchiseID = f.franchiseID` — Many chunks per franchise. Use this join when searching review text by franchise. Do not count chunks as reviews; count reviews in the full Reviews table instead.

## Measures
| Name | SQL | Instruction | Synonyms |
|---|---|---|---|
| Total Revenue | `SUM(totalPrice)` | Total revenue in whole US dollars from sales_transactions. Use for any revenue, sales amount, or sales performance question. | revenue, sales amount, total sales, gross sales |
| Total Units Sold | `SUM(quantity)` | Total product units sold from sales_transactions. Use when the question asks about quantities or units rather than dollar amounts. | units sold, items sold, volume |
| Transaction Count | `COUNT(DISTINCT transactionID)` | Counts transactions in sales_transactions. Each transactionID is unique, so each row is one transaction. | number of transactions, transaction count, number of purchases, order count |
| Average Transaction Value | `AVG(totalPrice)` | Average amount per transaction in whole US dollars. Use for basket-size or spend-per-visit questions about money; for average units per transaction, average the quantity column instead. | average basket value, average order value, average spend per transaction |
| Review Count | `COUNT(DISTINCT new_id)` | Counts reviews in media_customer_reviews, where each row is one complete review. Never count rows of the chunked reviews table as reviews. | number of reviews, review volume |

## Filters
| Name | SQL | Instruction | Synonyms |
|---|---|---|---|
| Approved Suppliers Only | `approved = 'Y'` | Apply to the suppliers table only. The approval flag uses the strings 'Y' and 'N'; all recorded suppliers are currently approved. | approved suppliers, certified suppliers, approved vendors |

## Example SQL queries
**What is the total revenue by franchise city?**
```sql
SELECT f.city, SUM(t.totalPrice) AS total_revenue
FROM samples.bakehouse.sales_transactions t
JOIN samples.bakehouse.sales_franchises f ON t.franchiseID = f.franchiseID
GROUP BY f.city
ORDER BY total_revenue DESC
```
_Usage guidance:_ Pattern for revenue broken down by a franchise attribute: join transactions to franchises, group by the attribute, and use the Total Revenue measure.

**Which products generated the most revenue?**
```sql
SELECT product, SUM(totalPrice) AS total_revenue
FROM samples.bakehouse.sales_transactions
GROUP BY product
ORDER BY total_revenue DESC
```
_Usage guidance:_ Product-level analysis needs no join; products live directly on the transactions table. Match product names exactly.

**Which franchises received the most reviews?**
```sql
SELECT f.name, f.city, COUNT(DISTINCT r.new_id) AS review_count
FROM samples.bakehouse.media_customer_reviews r
JOIN samples.bakehouse.sales_franchises f ON r.franchiseID = f.franchiseID
GROUP BY f.name, f.city
ORDER BY review_count DESC
```
_Usage guidance:_ Pattern for review counts: use the full Reviews table with the Review Count measure, joined to franchises for names and locations. Never count chunked-review rows as reviews.

## Sample questions
- What are the top 5 best-selling products by revenue?
- What is the total revenue by franchise city?
- Which franchise received the most reviews, and what do customers say about it?
- What is the average transaction value by payment method?
- Which franchises have no supplier record?
- How does the customer gender distribution vary by continent?

## Benchmarks
See `sql/03_bakehouse_benchmark_queries.sql`.

Full exported configuration (reference only, includes per-column settings): `exported/bakehouse_agent.json`.
