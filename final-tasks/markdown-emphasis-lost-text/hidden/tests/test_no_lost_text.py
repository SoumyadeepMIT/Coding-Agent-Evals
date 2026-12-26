"""Emphasis must never lose text.

emphasis_cases.json has lines made of letters, spaces, quotes, dots, * and _:
  lost      lines that lost text, with the CommonMark output
  lost_any  every line in the sample that lost text
  ok        lines that already gave the CommonMark output
"""
import html
import json
import random
import re
import unittest
from pathlib import Path

import markdown

CASES = json.loads((Path(__file__).parent / "emphasis_cases.json").read_text())


def text_of(rendered):
    return re.sub("[*_]", "", html.unescape(re.sub("<[^>]*>", "", rendered)))


class TestNoLostText(unittest.TestCase):
    maxDiff = None

    def check(self, cases):
        wrong = []
        for source, expected in cases:
            got = markdown.markdown(source)
            if got != expected:
                wrong.append((source, got, expected))
        self.assertEqual(wrong[:5], [])

    def test_lines_that_lost_text(self):
        self.check(CASES["lost"])

    def test_lines_that_were_right(self):
        self.check(CASES["ok"])

    def test_all_text_is_kept(self):
        rng = random.Random(2)
        parts = ["*", "*", "**", "_", "__", "***", "a", "b", " ", " c", '"', "."]
        lines = CASES["lost_any"] + [
            "a" + "".join(rng.choice(parts) for _ in range(rng.randint(4, 24))) + "z" for _ in range(6000)
        ]
        wrong = [s for s in lines if text_of(markdown.markdown(s)) != re.sub("[*_]", "", s)]
        self.assertEqual(wrong[:5], [])

    def test_two_lines_in_one_document(self):
        for source, expected in CASES["lost"][:40]:
            other, other_expected = CASES["ok"][0]
            self.assertEqual(
                markdown.markdown(source + "\n\n" + other), expected + "\n" + other_expected
            )
