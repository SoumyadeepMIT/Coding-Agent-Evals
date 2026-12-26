"""Look up kerning the way a text shaper does, after writing the font out and reading it back."""
import io

import pytest

from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.ttLib import TTFont, newTable

GLYPHS = [".notdef", "A", "Aacute", "B", "C", "D", "T", "V", "W", "X", "a", "b", "c", "d", "e", "x", "y"]


def compile_font(rules, glyphs=GLYPHS):
    font = TTFont()
    font.setGlyphOrder(list(glyphs))
    addOpenTypeFeaturesFromString(font, "feature kern {\n%s\n} kern;" % rules, tables=["GPOS"])
    data = font["GPOS"].compile(font)
    table = newTable("GPOS")
    table.decompile(data, font)
    font["GPOS"] = table
    return font


def kern(font, left, right):
    """The first subtable that covers `left` (and, for glyph pairs, lists `right`) decides."""
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for st in lookup.SubTable:
            st = getattr(st, "ExtSubTable", st)
            if left not in st.Coverage.glyphs:
                continue
            if st.Format == 1:
                pair_set = st.PairSet[st.Coverage.glyphs.index(left)]
                found = [r for r in pair_set.PairValueRecord if r.SecondGlyph == right]
                if not found:
                    continue
                return getattr(found[0].Value1, "XAdvance", 0)
            row = st.Class1Record[st.ClassDef1.classDefs.get(left, 0)]
            value = row.Class2Record[st.ClassDef2.classDefs.get(right, 0)].Value1
            return getattr(value, "XAdvance", 0)
    return 0


def check(rules, expected):
    font = compile_font(rules)
    assert {pair: kern(font, *pair.split()) for pair in expected} == expected


def test_left_classes_overlap():
    check("pos [A] [T] -50; pos [A Aacute] [V] -100;",
          {"A T": -50, "A V": -100, "Aacute V": -100, "Aacute T": 0, "A x": 0})


def test_left_classes_overlap_in_the_other_order():
    check("pos [A Aacute] [V] -100; pos [A] [T] -50;",
          {"A T": -50, "A V": -100, "Aacute V": -100, "Aacute T": 0})


def test_right_classes_overlap():
    check("pos [A] [T V] -50; pos [A] [V W] -100;", {"A T": -50, "A V": -50, "A W": -100})


def test_both_sides_overlap_and_the_first_rule_wins():
    check("pos [A Aacute] [T V] -50; pos [A X] [V W] -100;",
          {"A T": -50, "A V": -50, "Aacute V": -50, "Aacute W": 0, "A W": -100, "X V": -100, "X W": -100, "X T": 0})


def test_three_groups_linked_by_one_glyph():
    check("pos [A B] [T] -10; pos [B C] [V] -20; pos [C D] [W] -30; pos [A D] [x y] -40;",
          {"A T": -10, "B T": -10, "B V": -20, "C V": -20, "C W": -30, "D W": -30, "A x": -40, "D y": -40,
           "A V": 0, "C T": 0, "D T": 0, "B x": 0})


def test_unrelated_rules_between_the_overlapping_ones():
    check("pos [A] [T V] -30; pos [D] [V x] -60; pos [A Aacute] [x] -90;",
          {"A V": -30, "A x": -90, "D V": -60, "D x": -60, "Aacute x": -90, "Aacute V": 0})


def test_named_classes_and_single_glyph_exceptions():
    check("@L = [A Aacute]; @R = [T V W]; pos A T -5; pos @L @R -50; pos [Aacute B] [x] -70;",
          {"A T": -5, "A V": -50, "Aacute T": -50, "Aacute x": -70, "B x": -70, "A x": 0, "B T": 0})


def test_explicit_subtable_break_still_hides_later_rules():
    check("pos [A] [T] -50; subtable; pos [A Aacute] [V] -100;", {"A T": -50, "A V": 0, "Aacute V": -100})


def test_overlap_after_a_subtable_break():
    check("pos [D] [T] -5; subtable; pos [A] [T] -50; pos [A Aacute] [V] -100; subtable; pos [B] [x] -7;",
          {"D T": -5, "A T": -50, "A V": -100, "Aacute V": -100, "B x": -7})


def test_rules_that_do_not_overlap_are_unchanged():
    check("pos [A Aacute] [T V] -50; pos [B C] [T V] -20; pos [A Aacute] [x y] -10;",
          {"A T": -50, "Aacute V": -50, "B T": -20, "C V": -20, "A y": -10, "B x": 0})


def test_every_pair_matches_a_simple_model():
    rules = [("A B", "a b", -1), ("B C", "b c", -2), ("A D", "c d", -3), ("C D", "a e", -4), ("B D", "d e", -5)]
    source = "\n".join(f"pos [{l}] [{r}] {v};" for l, r, v in rules)
    font = compile_font(source)
    for left in "ABCDX":
        for right in "abcdex":
            want = next((v for l, r, v in rules if left in l.split() and right in r.split()), 0)
            assert kern(font, left, right) == want, (left, right)
