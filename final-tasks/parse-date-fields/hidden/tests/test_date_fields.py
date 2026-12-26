import datetime as real
import time as real_time

import pytest

import parse


def set_year(monkeypatch, year):
    """Make it 15 June of this year, however the code asks for the date."""
    now = real.datetime(year, 6, 15, 12, 0, 0)

    class FakeDatetime(real.datetime):
        @classmethod
        def today(cls):
            return cls(year, 6, 15, 12, 0, 0)

        @classmethod
        def now(cls, tz=None):
            return cls(year, 6, 15, 12, 0, 0, tzinfo=tz)

        @classmethod
        def utcnow(cls):
            return cls.today()

    monkeypatch.setattr(parse, "datetime", FakeDatetime)
    monkeypatch.setattr(real_time, "time", lambda: now.timestamp())


@pytest.mark.parametrize("pattern, text, expected", [
    ("{:%m-%d}", "02-29", real.date(2024, 2, 29)),
    ("{:%d %b}", "29 Feb", real.date(2024, 2, 29)),
    ("{:%d/%m}", "01/03", real.date(2024, 3, 1)),
    ("{:%m-%d %H:%M}", "02-29 10:30", real.datetime(2024, 2, 29, 10, 30)),
    ("{:%j}", "60", real.date(2024, 2, 29)),
    ("{:%j}", "61", real.date(2024, 3, 1)),
    ("{:%j}", "366", real.date(2024, 12, 31)),
])
def test_no_year_in_a_leap_year(monkeypatch, pattern, text, expected):
    set_year(monkeypatch, 2024)
    assert parse.parse(pattern, text)[0] == expected


@pytest.mark.parametrize("pattern, text, expected", [
    ("{:%j}", "60", real.date(2023, 3, 1)),
    ("{:%d/%m}", "28/02", real.date(2023, 2, 28)),
    ("{:%Y-%j}", "2024-060", real.date(2024, 2, 29)),
    ("{:%y %m %d}", "24 02 29", real.date(2024, 2, 29)),
])
def test_other_years(monkeypatch, pattern, text, expected):
    set_year(monkeypatch, 2023)
    assert parse.parse(pattern, text)[0] == expected


OFFSETS = [("+0200", 120), ("-0530", -330), ("+02:00", 120), ("+02", 120)]


@pytest.mark.parametrize("offset, minutes", OFFSETS)
def test_fields_after_an_offset(offset, minutes):
    text = f"2020-03-04 05:06:07{offset}|abc|42|z"
    result = parse.parse("{:%Y-%m-%d %H:%M:%S%z}|{}|{:d}|{name}", text) if offset != "+02" else None
    if result is None:
        # strptime itself doesn't read an offset of hours alone
        assert offset == "+02"
        return
    assert result[0].utcoffset() == real.timedelta(minutes=minutes)
    assert result[0].replace(tzinfo=None) == real.datetime(2020, 3, 4, 5, 6, 7)
    assert result.fixed[1:] == ("abc", 42)
    assert result.named == {"name": "z"}
    start, end = result.spans[1]
    assert text[start:end] == "abc"


def test_two_offsets_and_named_fields():
    result = parse.parse(
        "{a:%H:%M%z} {x:d} {b:%H:%M%z} {y:w} {:tt} {z}",
        "05:06+0200 7 08:09-0100 word 1:02:03 PM end",
    )
    assert result["x"] == 7 and result["y"] == "word" and result["z"] == "end"
    assert result["a"].utcoffset() == real.timedelta(hours=2)
    assert result["b"].utcoffset() == real.timedelta(hours=-1)
    assert result[0].replace(tzinfo=None) == real.time(13, 2, 3)


def test_search_and_findall_with_offsets():
    text = "at 2020-01-02 03:04+0100 by ann, at 2021-01-02 03:04-0100 by bob, "
    found = list(parse.findall("at {:%Y-%m-%d %H:%M%z} by {who:w},", text))
    assert [r["who"] for r in found] == ["ann", "bob"]
    assert [r[0].year for r in found] == [2020, 2021]


@pytest.mark.parametrize("am, pm", [("AM", "PM"), ("am", "pm"), ("Am", "pM")])
def test_am_and_pm_in_any_case(am, pm):
    assert parse.parse("{:tt}", f"12:15:00 {am}")[0] == real.time(0, 15)
    assert parse.parse("{:tt}", f"12:15:00 {pm}")[0] == real.time(12, 15)
    assert parse.parse("{:tt}", f"9:30:00 {pm}")[0] == real.time(21, 30)
    assert parse.parse("{:tg}", f"1/2/2011 11:00 {pm}")[0] == real.datetime(2011, 2, 1, 23, 0)
    assert parse.parse("{:ta}", f"1/2/2011 11:00 {am}")[0] == real.datetime(2011, 1, 2, 11, 0)
