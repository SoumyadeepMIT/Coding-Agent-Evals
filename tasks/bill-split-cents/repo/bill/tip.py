def add_tip(total_cents, percent):
    """The bill plus the tip, with the tip rounded down to a whole cent."""
    return total_cents + total_cents * percent // 100
