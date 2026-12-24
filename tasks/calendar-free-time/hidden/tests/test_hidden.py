from scheduler.busy import merge
from scheduler.free import free_slots


def test_call_inside_workshop():
    assert free_slots([(540, 900), (600, 630)], 540, 1020, 30) == [(900, 1020)]


def test_merge_nested_and_touching():
    assert merge([(5, 6), (1, 10), (10, 12), (20, 30)]) == [(1, 12), (20, 30)]


def test_partial_overlap_still_works():
    assert free_slots([(600, 700), (650, 720)], 540, 1020, 30) == [(540, 600), (720, 1020)]
