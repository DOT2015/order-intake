from datetime import date

from app.models import Order

# A reviewer must fix these. Anything else, a reviewer may accept.
BLOCKING = {"unknown_customer", "unknown_product", "bad_quantity", "no_items"}


def key(value: str | None) -> str:
    return " ".join((value or "").lower().split())


def singular(value: str | None) -> str:
    """Drop plural endings so "Curriculum Boxes" matches "Curriculum Box"."""
    words = []
    for word in key(value).split():
        if word.endswith(("xes", "ches", "shes", "sses")):
            word = word[:-2]
        elif word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        words.append(word)
    return " ".join(words)


def find_by_name(name: str | None, products: list[dict]):
    """Prefer the exact name. Accept a plural only if it fits exactly one product."""
    for same in (key, singular):
        matches = [p for p in products if same(p["name"]) == same(name)]
        if len(matches) == 1:
            return matches[0]
    return None


def validate(order: Order, customers: dict, products: list[dict],
             seen_pos: set, today: date | None = None):
    """Check an order against the catalog. Returns (clean, issues).

    customers: {name: id}
    products:  [{"id", "sku", "name", "max_qty"}]
    seen_pos:  {(customer_id, po_number)} already in the database
    """
    today = today or date.today()
    issues = []

    def flag(code, message):
        issues.append({"code": code, "message": message})

    customer_id = {key(n): i for n, i in customers.items()}.get(key(order.customer_name))
    if customer_id is None:
        flag("unknown_customer", f"Customer not found: {order.customer_name}")

    po = key(order.po_number).upper() or None
    if po is None:
        flag("missing_po", "No PO number")
    elif (customer_id, po) in seen_pos:
        flag("possible_duplicate", f"{po} already exists for this customer")

    order_date = None
    try:
        order_date = date.fromisoformat(order.order_date or "")
        if order_date > today:
            flag("future_date", f"Order date is in the future: {order_date}")
    except ValueError:
        flag("bad_date", f"Missing or invalid date: {order.order_date}")

    by_sku = {key(p["sku"]): p for p in products}
    items = []
    if not order.items:
        flag("no_items", "No order lines found")
    for item in order.items:
        label = item.sku or item.name
        # If a code was written, trust only the code. Use the name when there is none.
        product = by_sku.get(key(item.sku)) if item.sku else find_by_name(item.name, products)
        if product is None:
            flag("unknown_product", f"Product not found: {label}")
            continue
        if item.sku and item.name and singular(item.name) != singular(product["name"]):
            flag("name_mismatch", f"{item.sku} is {product['name']}, not {item.name}")
        if item.quantity is None or item.quantity <= 0:
            flag("bad_quantity", f"Invalid quantity for {label}: {item.quantity}")
            continue
        if item.quantity > product["max_qty"]:
            flag("large_quantity", f"{item.quantity} x {label} is over {product['max_qty']}")
        items.append({"product_id": product["id"], "sku": product["sku"],
                      "quantity": item.quantity})

    clean = {"customer_id": customer_id, "po_number": po,
             "order_date": order_date, "items": items}
    return clean, issues

