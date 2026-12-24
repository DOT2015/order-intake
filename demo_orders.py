"""Create the made-up orders for the demo video."""
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.pdfgen import canvas

FOLDER = Path("data/demo")
ROWS = [("KIT-102", "Math Manipulatives Kit", 24),
        ("BOX-201", "Grade 3 Curriculum Box", 10),
        ("SUP-301", "Dry Erase Marker Set", 15)]


def purchase_order(path, note=""):
    page = canvas.Canvas(str(path), pagesize=(612, 792), invariant=1)
    page.setFillColor(HexColor("#1F4E79"))
    page.rect(0, 712, 612, 80, stroke=0, fill=1)
    page.setFillColor(HexColor("#FFFFFF"))
    page.setFont("Helvetica-Bold", 22)
    page.drawString(50, 742, "Purchase Order")
    page.setFillColor(HexColor("#000000"))
    page.setFont("Helvetica", 12)
    lines = ["Customer: Maple Grove Elementary", "PO Number: PO-7001", "Date: 2026-12-22"]
    for n, line in enumerate(lines + ([note] if note else [])):
        page.drawString(50, 676 - 20 * n, line)

    y = 570
    page.setFont("Helvetica-Bold", 12)
    for row in [("SKU", "Product", "Qty"), *ROWS]:
        page.drawString(50, y, row[0])
        page.drawString(150, y, row[1])
        page.drawString(450, y, str(row[2]))
        page.line(50, y - 8, 562, y - 8)
        page.setFont("Helvetica", 12)
        y -= 28
    page.save()


FOLDER.mkdir(parents=True, exist_ok=True)
purchase_order(FOLDER / "maple-grove-order.pdf")
purchase_order(FOLDER / "maple-grove-order-resent.pdf", note="Second copy, sent again")
print("Created 2 orders in", FOLDER)
