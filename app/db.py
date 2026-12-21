import os

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


def load_catalog(conn):
    customers = {r["name"]: r["id"] for r in conn.execute("SELECT id, name FROM customers")}
    products = conn.execute("SELECT id, sku, name, max_qty FROM products").fetchall()
    return customers, products


def load_seen_pos(conn, exclude_id=None):
    rows = conn.execute(
        """SELECT customer_id, po_number FROM orders
           WHERE status <> 'rejected' AND po_number IS NOT NULL
             AND id IS DISTINCT FROM %s""", (exclude_id,))
    return {(r["customer_id"], r["po_number"]) for r in rows}


def find_by_hash(conn, file_hash):
    return conn.execute(
        "SELECT id, status, issues FROM orders WHERE file_hash = %s", (file_hash,)
    ).fetchone()


def save_order(conn, file_hash, result, clean, issues):
    status = "needs_review" if issues else "approved"
    row = conn.execute(
        """INSERT INTO orders (file_hash, customer_id, po_number, order_date, status,
               issues, extracted, source_text, model, input_tokens, output_tokens, latency_ms)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
           ON CONFLICT (file_hash) DO NOTHING
           RETURNING id, status, issues""",
        (file_hash, clean["customer_id"], clean["po_number"], clean["order_date"], status,
         Jsonb(issues), Jsonb(result.order.model_dump()), result.text, result.model,
         result.input_tokens, result.output_tokens, result.latency_ms),
    ).fetchone()
    if row is None:  # the same file arrived twice at the same moment
        return find_by_hash(conn, file_hash)
    if status == "approved":
        save_items(conn, row["id"], clean["items"])
    return row


def save_items(conn, order_id, items):
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO order_items (order_id, product_id, quantity) VALUES (%s, %s, %s)",
            [(order_id, i["product_id"], i["quantity"]) for i in items])


def approve(conn, order_id, clean):
    conn.execute(
        """UPDATE orders SET status = 'approved', reviewed_at = now(), customer_id = %s,
               po_number = %s, order_date = %s WHERE id = %s""",
        (clean["customer_id"], clean["po_number"], clean["order_date"], order_id))
    save_items(conn, order_id, clean["items"])
