-- Ground-truth SQL for benchmark questions on the Bakehouse agent (samples.bakehouse is available in Free Edition).
-- Paste each question + SQL into the agent's Benchmarks tab.

-- Q: How many sales transactions are there in total?   (expected 3333)
SELECT COUNT(DISTINCT transactionID) AS transaction_count FROM samples.bakehouse.sales_transactions;

-- Q: What is the total revenue across all transactions?   (expected 66471)
SELECT SUM(totalPrice) AS total_revenue FROM samples.bakehouse.sales_transactions;

-- Q: Which product has sold the most units?   (expected Golden Gate Ginger, 3865)
SELECT product, SUM(quantity) AS total_units FROM samples.bakehouse.sales_transactions GROUP BY product ORDER BY total_units DESC LIMIT 1;

-- Q: Which payment method is used most often?   (expected mastercard, 1144)
SELECT paymentMethod, COUNT(*) AS transactions FROM samples.bakehouse.sales_transactions GROUP BY paymentMethod ORDER BY transactions DESC LIMIT 1;

-- Q: How many customers do we have?   (expected 300)
SELECT COUNT(DISTINCT customerID) AS customers FROM samples.bakehouse.sales_customers;
