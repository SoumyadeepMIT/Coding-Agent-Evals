from bill.tip import add_tip


def split(total_cents, people, tip_percent=0):
    """Each person's share in cents."""
    total = add_tip(total_cents, tip_percent)
    share, left_over = divmod(total, people)
    return [share + 1] * left_over + [share] * (people - left_over)
