from app.lockout import Lockout


def test_locked_after_five():
    lock = Lockout()
    for t in range(4):
        lock.record_failure("ana", t)
    assert not lock.is_locked("ana", 10)
    lock.record_failure("ana", 5)
    assert lock.is_locked("ana", 10)
    assert not lock.is_locked("ben", 10)


def test_lock_ends():
    lock = Lockout()
    for t in (0, 100, 200, 300, 400):
        lock.record_failure("ana", t)
    assert lock.is_locked("ana", 890)
    assert not lock.is_locked("ana", 910)


def test_old_failures_do_not_count():
    lock = Lockout()
    for t in (0, 1, 2, 3):
        lock.record_failure("ana", t)
    lock.record_failure("ana", 5000)
    assert not lock.is_locked("ana", 5001)


def test_success_resets():
    lock = Lockout()
    for t in range(4):
        lock.record_failure("ana", t)
    lock.record_success("ana")
    lock.record_failure("ana", 5)
    assert not lock.is_locked("ana", 6)
