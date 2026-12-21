from datetime import date

from app.models import Order

# A reviewer must fix these. Anything else, a reviewer may accept.
BLOCKING = {"unknown_customer", "unknown_product", "bad_quantity", "no_items"}


def key(value: str | None) -> str:
    return " ".join((value or "").lower().split())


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
    by_name = {key(p["name"]): p for p in products}
    items = []
    if not order.items:
        flag("no_items", "No order lines found")
    for item in order.items:
        label = item.sku or item.name
        # If a code was written, trust only the code. Use the name when there is none.
        product = by_sku.get(key(item.sku)) if item.sku else by_name.get(key(item.name))
        if product is None:
            flag("unknown_product", f"Product not found: {label}")
            continue
        if item.sku and item.name and key(item.name) != key(product["name"]):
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

