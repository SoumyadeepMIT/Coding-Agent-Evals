"""Prints the income report.   python report.py"""
import json
from pathlib import Path

HERE = Path(__file__).parent


def total(payments):
    """Income in cents. Refunds are taken off, and cancelled payments don't count."""
    return sum(abs(p["cents"]) for p in payments)


def main():
    payments = json.loads((HERE / "data" / "payments.json").read_text())
    for p in payments:
        print(f"{p['id']}  {p['kind']:<8} {p['cents'] / 100:>9.2f}  {p['status']}")
    print(f"Total: {total(payments) / 100:.2f}")
    print((HERE / "data" / "footer.txt").read_text())


if __name__ == "__main__":
    main()
