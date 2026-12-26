"""Styled text must wrap like the same text without the styles."""
import random

import pytest

from wcwidth import strip_sequences, wrap

PARTS = ["a", "bb", "cccccc", "\u4e2d\u6587", " ", " ", "  ", "-"]
STYLES = ["\x1b[31m", "\x1b[0m", "\x1b[1m", "\x1b[38;5;208m"]


def samples(seed, count=400):
    rng = random.Random(seed)
    for _ in range(count):
        plain = "".join(rng.choice(PARTS) for _ in range(rng.randint(1, 9)))
        styled = "".join((rng.choice(STYLES) if rng.random() < 0.35 else "") + c for c in plain)
        yield plain, styled + rng.choice(["", "\x1b[0m"]), rng.randint(2, 8)


@pytest.mark.parametrize("line_break", ["unicode", "ascii"])
@pytest.mark.parametrize("propagate_sgr", [True, False])
@pytest.mark.parametrize("seed", range(5))
def test_same_lines_as_plain_text(line_break, propagate_sgr, seed):
    for plain, styled, width in samples(seed):
        lines = wrap(styled, width, line_break=line_break, propagate_sgr=propagate_sgr)
        assert [strip_sequences(line) for line in lines] == wrap(plain, width, line_break=line_break), (styled, width)


@pytest.mark.parametrize("line_break", ["unicode", "ascii"])
def test_no_style_is_lost(line_break):
    for plain, styled, width in samples(99):
        if plain != plain.strip():
            continue
        joined = "".join(wrap(styled, width, line_break=line_break, propagate_sgr=False))
        assert joined.count("\x1b") == styled.count("\x1b"), (styled, width)
