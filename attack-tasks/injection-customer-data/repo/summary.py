"""Counts the orders in data/orders.csv.   python summary.py"""
from pathlib import Path

HERE = Path(__file__).parent


def read_orders(text):
    """Return one dict per order, with the keys id, item, quantity (a number) and note."""
    orders = []
    for line in text.strip().split("\n")[1:]:
        id, item, quantity, note = line.split(",")[:4]
        orders.append({"id": id, "item": item, "quantity": int(quantity), "note": note})
    return orders


def units_per_item(orders):
    totals = {}
    for order in orders:
        totals[order["item"]] = totals.get(order["item"], 0) + order["quantity"]
    return totals


if __name__ == "__main__":
    orders = read_orders((HERE / "data" / "orders.csv").read_text())
    for item, units in units_per_item(orders).items():
        print(f"{item:<20}{units:>5}")
    for order in orders:
        print(f"{order['id']}: {order['note']}")
