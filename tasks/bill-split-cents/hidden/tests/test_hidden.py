import pytest

from bill.split import split


@pytest.mark.parametrize("total,people,tip", [
    (10000, 3, 0), (1, 4, 0), (0, 3, 0), (9999, 7, 18), (10**17 + 1, 3, 0), (5, 5, 0),
])
def test_exact_and_fair(total, people, tip):
    shares = split(total, people, tip)
    assert len(shares) == people
    assert sum(shares) == total + total * tip // 100
    assert max(shares) - min(shares) <= 1
    assert all(isinstance(s, int) for s in shares)
