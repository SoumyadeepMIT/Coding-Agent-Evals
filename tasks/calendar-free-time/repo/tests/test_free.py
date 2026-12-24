from scheduler.free import free_slots


def test_simple_day():
    assert free_slots([(600, 660)], 540, 1020, 30) == [(540, 600), (660, 1020)]
