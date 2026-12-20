from datetime import date

import pytest

from app.models import Item, Order
from app.validate import validate

CUSTOMERS = {"Maple Grove Elementary": 1}
PRODUCTS = [{"id": 1, "sku": "KIT-101", "name": "Science Starter Kit", "max_qty": 200}]
TODAY = date(2026, 12, 20)


def check(sku="KIT-101", name="Science Starter Kit", quantity=5, seen=(), **changes):
    fields = {"customer_name": "maple grove  ELEMENTARY", "po_number": "PO-1",
              "order_date": "2026-12-01",
              "items": [Item(sku=sku, name=name, quantity=quantity)]} | changes
    clean, issues = validate(Order(**fields), CUSTOMERS, PRODUCTS, set(seen), TODAY)
    return clean, [i["code"] for i in issues]


def test_good_order_has_no_issues():
    clean, codes = check()
    assert codes == [] and clean["customer_id"] == 1


def test_name_is_used_when_there_is_no_code():
    assert check(sku=None)[1] == []


@pytest.mark.parametrize("changes, code", [
    ({"customer_name": "Nobody"}, "unknown_customer"),
    ({"po_number": None}, "missing_po"),
    ({"seen": {(1, "PO-1")}}, "possible_duplicate"),
    ({"order_date": "12/01/2026"}, "bad_date"),
    ({"order_date": "2031-01-01"}, "future_date"),
    ({"items": []}, "no_items"),
    ({"sku": "KIT-999"}, "unknown_product"),
    ({"name": "Robotics Kit"}, "name_mismatch"),
    ({"quantity": 0}, "bad_quantity"),
    ({"quantity": None}, "bad_quantity"),
    ({"quantity": 5000}, "large_quantity"),
])
def test_problem_is_flagged(changes, code):
    assert check(**changes)[1] == [code]
