import os

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
API = os.environ["API_URL"]
HEADERS = {"X-API-Key": os.environ["API_KEY"]}

st.set_page_config(page_title="Order Intake", layout="wide")
st.title("Order Intake")

upload = st.file_uploader("Add an order", type=["pdf", "txt"])
if upload and st.button("Process"):
    r = requests.post(f"{API}/orders", headers=HEADERS, timeout=120,
                      files={"file": (upload.name, upload.getvalue())})
    if r.ok:
        st.success(f"Order {r.json()['id']}: {r.json()['status']}")
    else:
        st.error(r.json().get("detail", r.text))

status = st.radio("Show", ["needs_review", "approved", "rejected"], horizontal=True)
r = requests.get(f"{API}/orders", headers=HEADERS, params={"status": status}, timeout=30)
r.raise_for_status()
orders = r.json()
st.caption(f"{len(orders)} orders")

for o in orders:
    n, data = o["id"], o["extracted"]
    with st.expander(f"Order {n}: {data['customer_name']}", expanded=status == "needs_review"):
        for issue in o["issues"]:
            st.warning(issue["message"])
        left, right = st.columns(2)
        left.text(o["source_text"] or "Scanned document: no text layer")
        if status != "needs_review":
            right.json(data)
            continue
        with right:
            customer = st.text_input("Customer", data["customer_name"] or "", key=f"c{n}")
            po = st.text_input("PO number", data["po_number"] or "", key=f"p{n}")
            day = st.text_input("Date (YYYY-MM-DD)", data["order_date"] or "", key=f"d{n}")
            items = st.data_editor(data["items"] or [{"sku": "", "name": "", "quantity": 1}],
                                   num_rows="dynamic", key=f"i{n}")
            approve, reject = st.columns(2)
            if approve.button("Approve", key=f"a{n}", type="primary"):
                body = {"customer_name": customer, "po_number": po,
                        "order_date": day, "items": items}
                r = requests.post(f"{API}/orders/{n}/approve", headers=HEADERS,
                                  json=body, timeout=30)
                if r.ok:
                    st.rerun()
                st.error(r.json()["detail"])
            if reject.button("Reject", key=f"r{n}"):
                r = requests.post(f"{API}/orders/{n}/reject", headers=HEADERS, timeout=30)
                if r.ok:
                    st.rerun()
                st.error(r.json()["detail"])
