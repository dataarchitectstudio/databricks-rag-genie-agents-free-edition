import sys
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
out = sys.argv[1]
docs = {
"refund_policy.pdf": ("Northwind Retail - Refund and Returns Policy", [
 ("1. Refund window", "Customers may return most items within 30 days of delivery for a full refund. Items must be unused and in original packaging. Refunds are issued to the original payment method within 7 business days of the returned item being received at our warehouse."),
 ("2. Non-refundable items", "Perishable goods, gift cards, and personalised items cannot be returned. Opened software and hygiene products are also non-refundable unless they arrive damaged."),
 ("3. Damaged or wrong items", "If an item arrives damaged or incorrect, contact support within 48 hours with a photo. We will arrange a free pickup and send a replacement or a full refund, at the customer's choice."),
]),
"shipping_policy.pdf": ("Northwind Retail - Shipping Policy", [
 ("1. Delivery speeds", "Standard delivery takes 4 to 6 business days. Express delivery takes 1 to 2 business days and costs 9.99 USD. Orders above 75 USD qualify for free standard delivery."),
 ("2. Order cut-off", "Orders placed before 2 PM local time on a business day are dispatched the same day. Orders after the cut-off are dispatched the next business day."),
 ("3. International shipping", "We ship to 25 countries. Customs duties and import taxes are paid by the customer and are not included in the order total."),
]),
"warranty_update_dec2026.pdf": ("Northwind Retail - Warranty Update, December 2026", [
 ("1. Extended warranty", "From 15 December 2026 every electronics product carries a 3-year Northwind Shield warranty at no extra cost. The previous warranty was 1 year."),
 ("2. How to claim", "Open a claim in the Northwind app under Orders, then Warranty. Approved claims are repaired or replaced within 10 business days. The claim code format is NWS-<year>-<number>, for example NWS-2026-48213."),
 ("3. Exclusions", "Accidental damage, water damage and unauthorised repairs are not covered by Northwind Shield."),
]),
}
st = getSampleStyleSheet()
for name,(title,secs) in docs.items():
    d = SimpleDocTemplate(f"{out}/{name}", pagesize=A4)
    fl=[Paragraph(title, st["Title"]), Spacer(1,12)]
    for h,b in secs:
        fl += [Paragraph(h, st["Heading2"]), Paragraph(b, st["BodyText"]), Spacer(1,10)]
    d.build(fl)
print("ok")
