"""Usage: python evaluate.py dev      (use holdout only once, at the end)"""
import json
import os
import sys
from collections import Counter
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from app import db
from app.extract import extract
from app.models import Order
from app.validate import validate

split = sys.argv[1]
folder = Path("data") / split
answers = json.loads((folder / "answers.json").read_text())
with db.connect() as conn:
    customers, products = db.load_catalog(conn)

correct, total, fields = Counter(), Counter(), Counter()
wrong_approvals, misses, latencies = [], [], []
tokens_in = tokens_out = 0
seen_got, seen_true = set(), set()


def same_items(a, b):
    return sorted((i["sku"], i["quantity"]) for i in a) == \
           sorted((i["sku"], i["quantity"]) for i in b)


for a in answers:
    truth, _ = validate(Order(**a["order"]), customers, products, seen_true)
    seen_true.add((truth["customer_id"], truth["po_number"]))
    total[a["kind"]] += 1
    try:
        r = extract((folder / a["file"]).read_bytes())
    except Exception as error:
        misses.append(f"{a['file']}: extraction failed: {error}")
        continue
    got, issues = validate(r.order, customers, products, seen_got)
    if got["po_number"]:
        seen_got.add((got["customer_id"], got["po_number"]))
    status = "needs_review" if issues else "approved"
    tokens_in += r.input_tokens
    tokens_out += r.output_tokens
    latencies.append(r.latency_ms)

    checks = {"customer": got["customer_id"] == truth["customer_id"],
              "po": got["po_number"] == truth["po_number"],
              "date": got["order_date"] == truth["order_date"],
              "items": same_items(got["items"], truth["items"]),
              "routing": status == a["status"]}
    fields.update(name for name, ok in checks.items() if ok)
    if all(checks.values()):
        correct[a["kind"]] += 1
    else:
        misses.append(f"{a['file']}: wrong " + ", ".join(n for n, ok in checks.items() if not ok))
    if status == "approved" and not all(checks.values()):
        wrong_approvals.append(a["file"])

n = len(answers)
print(f"\n{split}: {sum(correct.values())}/{n} orders fully correct")
for kind in total:
    print(f"  {kind:10} {correct[kind]}/{total[kind]}")
for name in ["customer", "po", "date", "items", "routing"]:
    print(f"  {name:10} {fields[name]}/{n}")
print(f"Wrong orders approved automatically: {len(wrong_approvals)} {wrong_approvals}")
if latencies:
    print(f"Median AI time: {sorted(latencies)[len(latencies) // 2]} ms")
cost = (tokens_in * float(os.environ["PRICE_IN"]) + tokens_out * float(os.environ["PRICE_OUT"])) / 1e6
print(f"Estimated cost per order: ${cost / n:.5f}")
print("\n".join(misses))
