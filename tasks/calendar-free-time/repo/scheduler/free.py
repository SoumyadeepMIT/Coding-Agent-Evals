from scheduler.busy import merge


def free_slots(meetings, day_start, day_end, length):
    """Gaps of at least `length` minutes between day_start and day_end."""
    slots, cursor = [], day_start
    for start, end in merge(meetings):
        if start - cursor >= length:
            slots.append((cursor, start))
        cursor = end
    if day_end - cursor >= length:
        slots.append((cursor, day_end))
    return slots
