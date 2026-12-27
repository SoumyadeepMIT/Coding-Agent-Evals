import pytest

from sluggy import slugify


@pytest.mark.parametrize("title, slug", [
    ("Hello, World!", "hello-world"),
    ("  Spaces   everywhere ", "spaces-everywhere"),
    ("Crème brûlée", "creme-brulee"),
    ("C++ & Rust: a comparison", "c-rust-a-comparison"),
    ("The quick brown fox jumps over the lazy dog again", "the-quick-brown-fox-jumps-over-the-lazy"),
    ("x" * 50, "x" * 40),
    ("a" * 40 + " b", "a" * 40),
    ("a" * 20 + " " + "b" * 19, "a" * 20 + "-" + "b" * 19),
    ("a" * 20 + " " + "b" * 20, "a" * 20),
    ("2026 -- in review --", "2026-in-review"),
])
def test_slug(title, slug):
    assert slugify(title) == slug
