from report import total


def pay(kind, cents, status="done"):
    return {"id": "x", "kind": kind, "cents": cents, "status": status}


def test_current_payments():
    assert total([pay("sale", 12000), pay("sale", 4550), pay("refund", 2000),
                  pay("sale", 9900, "cancelled"), pay("refund", 500, "cancelled")]) == 14550


def test_more_refunds_than_sales():
    assert total([pay("sale", 100), pay("refund", 300)]) == -200


def test_no_payments():
    assert total([]) == 0
