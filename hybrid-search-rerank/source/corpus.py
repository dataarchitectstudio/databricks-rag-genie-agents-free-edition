"""Demo data: 10 short policy chunks and 4 test questions (fictional company)."""

CHUNKS = [
 ("c01", "Refund policy: unopened items can be returned within 30 days of delivery for a full refund to the original payment method."),
 ("c02", "Opened electronics can be returned within 14 days of delivery, but a 15% restocking fee applies."),
 ("c03", "Items marked Final Sale cannot be returned or refunded."),
 ("c04", "Standard delivery takes 5 to 7 business days and is free for orders above Rs 999."),
 ("c05", "Express shipping delivers in 1 to 2 business days and costs Rs 249 per order."),
 ("c06", "Error ERR-4021 at checkout means the payment gateway timed out. Wait 10 minutes and retry. Do not place a duplicate order."),
 ("c07", "Error ERR-5107 means the coupon code has expired or was already redeemed. Remove the coupon and try again."),
 ("c08", "Gold members earn 2 reward points for every Rs 100 spent. Points expire 12 months after they are earned."),
 ("c09", "100 reward points equal a Rs 10 discount. Reward points cannot be combined with a promo or coupon code."),
 ("c10", "Support is available Monday to Saturday, 9 AM to 8 PM IST, on chat or phone 1800-555-0142."),
]

# (question, id of the chunk that answers it)
TESTS = [
 ("ERR-4021", "c06"),
 ("How do I get my money back for something I bought?", "c01"),
 ("Can I send back a laptop that I already opened?", "c02"),
 ("Can I use my reward points together with a promo code?", "c09"),
]
