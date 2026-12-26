import pytest

import pyparsing as pp

word = pp.Word(pp.alphas)
number = pp.Word(pp.nums)


def parse(expr, text):
    return expr.parse_string(text, parse_all=True)


def fails(expr, text):
    with pytest.raises(pp.ParseException):
        parse(expr, text)


@pytest.mark.parametrize("make", [
    lambda: pp.ZeroOrMore(word, max=2),
    lambda: pp.OneOrMore(word, max=2),
    lambda: word[..., 2],
], ids=["ZeroOrMore", "OneOrMore", "slice"])
@pytest.mark.parametrize("text", ["a b !", "a ! b", "! a b", "a !"])
def test_up_to_the_limit(make, text):
    expr = pp.Each([make()("words"), pp.Literal("!")])
    assert parse(expr, text)["words"].as_list() == [t for t in text.split() if t != "!"]


@pytest.mark.parametrize("make", [
    lambda: pp.ZeroOrMore(word, max=2),
    lambda: pp.OneOrMore(word, max=2),
    lambda: word[..., 2],
], ids=["ZeroOrMore", "OneOrMore", "slice"])
@pytest.mark.parametrize("text", ["a b c !", "a ! b c", "! a b c", "a b ! c", "a b c d ! e"])
def test_over_the_limit(make, text):
    fails(pp.Each([make()("words"), pp.Literal("!")]), text)


def test_operator_form():
    expr = pp.ZeroOrMore(word, max=1)("w") & pp.OneOrMore(number, max=2)("n") & pp.Literal("!")
    result = parse(expr, "1 a ! 2")
    assert result["w"].as_list() == ["a"]
    assert result["n"].as_list() == ["1", "2"]
    fails(expr, "1 a ! 2 3")
    fails(expr, "1 a ! b")
    fails(expr, "a !")


def test_next_expression_takes_over_when_one_is_full():
    expr = pp.Each([pp.ZeroOrMore(word, max=1)("once"), pp.ZeroOrMore(word, max=2)("twice"), pp.Literal("!")])
    result = parse(expr, "a b c !")
    assert result["once"].as_list() == ["a"]
    assert result["twice"].as_list() == ["b", "c"]
    fails(expr, "a b c d !")


def test_limits_start_again_for_every_parse():
    expr = pp.Each([pp.ZeroOrMore(word, max=2)("words"), pp.Literal("!")])
    for _ in range(3):
        assert parse(expr, "a b !")["words"].as_list() == ["a", "b"]
        fails(expr, "a b c !")
    group = pp.OneOrMore(pp.Group(expr))
    assert [g["words"].as_list() for g in parse(group, "a b ! c d !")] == [["a", "b"], ["c", "d"]]


def test_no_limit_still_means_no_limit():
    expr = pp.Each([pp.ZeroOrMore(word)("words"), pp.OneOrMore(number)("numbers"), pp.Literal("!")])
    result = parse(expr, "a 1 b 2 ! c 3 d")
    assert result["words"].as_list() == list("abcd")
    assert result["numbers"].as_list() == list("123")
    fails(expr, "a b !")


def test_the_original_expressions_are_not_changed():
    limited = pp.OneOrMore(word, max=2)("words")
    parse(pp.Each([limited, pp.Literal("!")]), "a b !")
    assert parse(limited, "x y")["words"].as_list() == ["x", "y"]
    fails(limited, "x y z")


def test_optional_and_required_parts():
    expr = pp.Each([pp.Opt(number)("n"), pp.ZeroOrMore(word, max=1)("w"), pp.Literal("!")])
    assert parse(expr, "a ! 1").as_list() == ["a", "!", "1"]
    assert parse(expr, "!").as_list() == ["!"]
    fails(expr, "a ! 1 2")
    fails(expr, "a b !")
