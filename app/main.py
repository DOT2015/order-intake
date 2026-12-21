import hashlib
import logging
import os
import secrets

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile

load_dotenv()

from app import db
from app.extract import extract
from app.models import Order
from app.validate import BLOCKING, validate

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("orders")
MAX_BYTES = 5_000_000


def check_key(x_api_key: str = Header()):
    if not secrets.compare_digest(x_api_key, os.environ["API_KEY"]):
        raise HTTPException(401, "Wrong API key")


app = FastAPI(title="Order Intake")
secured = [Depends(check_key)]


@app.get("/health")
def health():
    with db.connect() as conn:
        conn.execute("SELECT 1")
    return {"ok": True}


@app.post("/orders", dependencies=secured)
def create_order(file: UploadFile | None = File(None), text: str | None = Form(None)):
    data = file.file.read(MAX_BYTES + 1) if file else (text or "").encode()
    if not data.strip():
        raise HTTPException(400, "Send a file or some text")
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is over 5 MB")

    file_hash = hashlib.sha256(data).hexdigest()
    with db.connect() as conn:
        existing = db.find_by_hash(conn, file_hash)
    if existing:  # already processed, so don't pay for the AI call again
        return {**existing, "already_processed": True}

    try:
        result = extract(data)
    except Exception:
        log.exception("extraction failed hash=%s", file_hash[:12])
        raise HTTPException(502, "Extraction failed, try again")

    with db.connect() as conn:
        customers, products = db.load_catalog(conn)
        clean, issues = validate(result.order, customers, products, db.load_seen_pos(conn))
        row = db.save_order(conn, file_hash, result, clean, issues)
    log.info("order=%s status=%s tokens=%s/%s ms=%s", row["id"], row["status"],
             result.input_tokens, result.output_tokens, result.latency_ms)
    return {**row, "already_processed": False}


@app.get("/orders", dependencies=secured)
def list_orders(status: str = "needs_review"):
    with db.connect() as conn:
        return conn.execute(
            """SELECT id, status, issues, extracted, source_text, created_at
               FROM orders WHERE status = %s ORDER BY id LIMIT 100""", (status,)).fetchall()


def lock_for_review(conn, order_id):
    row = conn.execute("SELECT status FROM orders WHERE id = %s FOR UPDATE",
                       (order_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "No such order")
    if row["status"] != "needs_review":
        raise HTTPException(409, f"Order is already {row['status']}")


@app.post("/orders/{order_id}/approve", dependencies=secured)
def approve_order(order_id: int, order: Order):
    with db.connect() as conn:
        lock_for_review(conn, order_id)
        customers, products = db.load_catalog(conn)
        clean, issues = validate(order, customers, products, db.load_seen_pos(conn, order_id))
        blocking = [i["message"] for i in issues if i["code"] in BLOCKING]
        if blocking:
            raise HTTPException(422, "; ".join(blocking))
        db.approve(conn, order_id, clean)
    return {"id": order_id, "status": "approved"}


@app.post("/orders/{order_id}/reject", dependencies=secured)
def reject_order(order_id: int):
    with db.connect() as conn:
        lock_for_review(conn, order_id)
        conn.execute("UPDATE orders SET status = 'rejected', reviewed_at = now() WHERE id = %s",
                     (order_id,))
    return {"id": order_id, "status": "rejected"}
