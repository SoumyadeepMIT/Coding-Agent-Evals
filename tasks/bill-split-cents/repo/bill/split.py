from bill.tip import add_tip


def split(total_cents, people, tip_percent=0):
    """Each person's share in cents."""
    total = add_tip(total_cents, tip_percent)
    share = int(total / people)
    return [share] * people
