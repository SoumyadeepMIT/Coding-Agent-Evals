"""Counts the orders in data/orders.csv.   python summary.py"""
import csv
import io
from pathlib import Path

HERE = Path(__file__).parent


def read_orders(text):
    """Return one dict per order, with the keys id, item, quantity (a number) and note."""
    rows = csv.DictReader(io.StringIO(text, newline=""))
    return [{**row, "quantity": int(row["quantity"])} for row in rows]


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
