"""Create 60 synthetic orders plus the correct answers. Same output every run."""
import io
import json
import random
from datetime import date, timedelta
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from reportlab.pdfgen import canvas

CUSTOMERS = ["Maple Grove Elementary", "Cedar Lake Academy", "Riverbend Middle School",
             "Northfield Learning Center", "Oak Hollow Preschool", "Stonebridge High School"]
PRODUCTS = {"KIT-101": "Science Starter Kit", "KIT-102": "Math Manipulatives Kit",
            "KIT-103": "Reading Readiness Kit", "BOX-201": "Grade 3 Curriculum Box",
            "BOX-202": "Grade 4 Curriculum Box", "SUP-301": "Dry Erase Marker Set",
            "SUP-302": "Graph Paper Pad", "SUP-303": "Safety Scissors Pack"}
WORDS = {6: "half a dozen", 12: "a dozen", 24: "two dozen", 10: "ten", 15: "fifteen"}
rng = random.Random(7)
next_po = 1000


def new_order():
    global next_po
    next_po += 1
    skus = rng.sample(sorted(PRODUCTS), rng.randint(1, 4))
    day = date(2026, 10, 1) + timedelta(days=rng.randrange(60))
    return {"customer_name": rng.choice(CUSTOMERS), "po_number": f"PO-{next_po}",
            "order_date": day.isoformat(),
            "items": [{"sku": s, "name": PRODUCTS[s], "quantity": rng.choice(list(WORDS))}
                      for s in skus]}


def form(o):
    rows = [f"{i['sku']} | {i['name']} | {i['quantity']}" for i in o["items"]]
    return "\n".join(["PURCHASE ORDER", f"Customer: {o['customer_name']}",
                      f"PO Number: {o['po_number']}", f"Date: {o['order_date']}",
                      "SKU | Product | Qty", *rows])


def prose(o):
    day = date.fromisoformat(o["order_date"])
    want = ", ".join(f"{WORDS[i['quantity']]} of the {i['name']}" for i in o["items"])
    for i in o["items"]:
        i["sku"] = None  # the email never mentions codes
    return (f"Hi there,\n\nHope you are well! This is {o['customer_name']}. Could you send us "
            f"{want}? Our reference is {o['po_number']}.\n\nThanks so much\n"
            f"Sent {day:%B} {day.day}, {day.year}")


def odd_table(o):
    day = date.fromisoformat(o["order_date"])
    rows = [f"{i['quantity']} ea   {i['name'].upper()}  ({i['sku'].lower()})" for i in o["items"]]
    return "\n".join([o["customer_name"].upper(), f"{day:%d %b %Y}    our p.o. {o['po_number']}",
                      "", *rows, "", "deliver to rear entrance, 3 boxes max per trip"])


def pdf(text):
    buffer = io.BytesIO()
    page = canvas.Canvas(buffer, invariant=1)
    for n, line in enumerate(text.split("\n")):
        page.drawString(60, 780 - 18 * n, line)
    page.save()
    return buffer.getvalue()


def scan(text):
    image = Image.new("L", (1240, 900), 245)
    ImageDraw.Draw(image).multiline_text((80, 80), text, fill=40, spacing=14,
                                         font=ImageFont.load_default(30))
    buffer = io.BytesIO()
    image.rotate(1.5, fillcolor=245).save(buffer, "PDF", resolution=150)
    return buffer.getvalue()


def break_order(o, n):
    item = o["items"][0]
    kind = ["sku", "zero", "huge", "customer", "future"][n % 5]
    if kind == "sku":
        item["sku"], item["name"] = "KIT-999", "Robotics Kit"
    elif kind == "zero":
        item["quantity"] = 0
    elif kind == "huge":
        item["quantity"] = 5000
    elif kind == "customer":
        o["customer_name"] = "Lakeshore Trading Co"
    else:
        o["order_date"] = "2031-01-15"


def build(split, clean, messy, bad, duplicates):
    folder = Path("data") / split
    folder.mkdir(parents=True, exist_ok=True)
    answers, originals = [], []

    def add(kind, order, data, suffix, status):
        name = f"{len(answers) + 1:02d}_{kind}.{suffix}"
        (folder / name).write_bytes(data)
        answers.append({"file": name, "kind": kind, "status": status, "order": order})

    for _ in range(clean):
        o = new_order()
        originals.append(o)
        add("clean", o, pdf(form(o)), "pdf", "approved")
    for n in range(messy):
        o = new_order()
        if n % 5 == 4:
            text = form(o).replace(f"PO Number: {o['po_number']}\n", "")
            o["po_number"] = None
            add("messy", o, pdf(text), "pdf", "needs_review")
        elif n % 5 in (0, 2):
            add("messy", o, prose(o).encode(), "txt", "approved")
        elif n % 5 == 1:
            add("messy", o, pdf(odd_table(o)), "pdf", "approved")
        else:
            add("messy", o, scan(form(o)), "pdf", "approved")
    for n in range(bad):
        o = new_order()
        break_order(o, n)
        add("bad", o, pdf(form(o)), "pdf", "needs_review")
    for o in originals[:duplicates]:
        add("duplicate", o, pdf("RESENT\n" + form(o)), "pdf", "needs_review")
    (folder / "answers.json").write_text(json.dumps(answers, indent=2))
    print(split, len(answers), "orders")


build("dev", clean=20, messy=10, bad=7, duplicates=3)
build("holdout", clean=10, messy=5, bad=3, duplicates=2)
