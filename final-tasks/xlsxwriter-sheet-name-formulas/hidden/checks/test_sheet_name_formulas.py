import io
import re
import zipfile
from xml.sax.saxutils import unescape

import pytest

import xlsxwriter


def saved(formula, method="write_formula", **options):
    """Return (stored formula, cell attributes, names of the files in the workbook)."""
    out = io.BytesIO()
    with xlsxwriter.Workbook(out, options) as book:
        sheet = book.add_worksheet()
        if method == "write_formula":
            sheet.write_formula("C1", formula)
        elif method == "write":
            sheet.write("C1", formula)
        else:
            getattr(sheet, method)("C1:C1", formula)
    with zipfile.ZipFile(out) as z:
        xml = z.read("xl/worksheets/sheet1.xml").decode()
        names = z.namelist()
    cell = re.search(r'<c r="C1"([^>]*)><f[^>]*>(.*?)</f>', xml)
    return unescape(cell.group(2), {"&quot;": '"'}), cell.group(1), names


def is_dynamic(result):
    _, attributes, names = result
    assert ('cm="1"' in attributes) == ("xl/metadata.xml" in names)
    return 'cm="1"' in attributes


SHEET_NAMES = [
    "'GROUPBY(2026)'!A1",
    "'FILTER(old)'!$A$1:$B$2",
    "'Q1 SORT(1)'!A1",
    "'Bob''s SORT(1)'!A1",
    "'SORT(''x'')'!A1",
    "'[Book1.xlsx]UNIQUE(1)'!A1",
    "'A(1)'!A1+'LET(2)'!B1",
    "SUM('SEQUENCE(3)'!A1:A3)",
]


@pytest.mark.parametrize("method", ["write_formula", "write"])
@pytest.mark.parametrize("formula", SHEET_NAMES)
def test_sheet_name_is_kept(formula, method):
    result = saved("=" + formula, method)
    assert result[0] == formula
    assert not is_dynamic(result)


@pytest.mark.parametrize("name", ["STDEV.S(x)", "CONCAT(a)", "IFNA(1)"])
def test_sheet_name_with_future_functions_on(name):
    assert saved(f"='{name}'!A1", use_future_functions=True)[0] == f"'{name}'!A1"
    text, _, _ = saved(f"='{name}'!A1+STDEV.S(A1:A2)", use_future_functions=True)
    assert text == f"'{name}'!A1+_xlfn.STDEV.S(A1:A2)"


@pytest.mark.parametrize("formula, expected", [
    ("'FILTER(a)'!A1+SORT(B1:B3)", "'FILTER(a)'!A1+_xlfn._xlws.SORT(B1:B3)"),
    ("SORT('SORT(1)'!A1:A3)", "_xlfn._xlws.SORT('SORT(1)'!A1:A3)"),
    ("SORT('Plain name'!A1:A3)", "_xlfn._xlws.SORT('Plain name'!A1:A3)"),
    ("'Bob''s SORT(1)'!A1&UNIQUE(A1:A3)", "'Bob''s SORT(1)'!A1&_xlfn.UNIQUE(A1:A3)"),
    ('"it\'s "&SORT(A1:A2)&" Bob\'s"', '"it\'s "&_xlfn._xlws.SORT(A1:A2)&" Bob\'s"'),
    ('"it\'s"&UNIQUE(A1:A3)', '"it\'s"&_xlfn.UNIQUE(A1:A3)'),
    ("'6\" SORT(1)'!A1&UNIQUE(A1:A3)", "'6\" SORT(1)'!A1&_xlfn.UNIQUE(A1:A3)"),
    ('"SORT("&UNIQUE(A1:A3)', '"SORT("&_xlfn.UNIQUE(A1:A3)'),
])
def test_real_functions_are_still_found(formula, expected):
    result = saved("=" + formula)
    assert result[0] == expected
    assert is_dynamic(result)


@pytest.mark.parametrize("formula", ['"SORT(1)"&A1', '"it\'s SORT(1)"&A1', "SUM(A1:A2)"])
def test_formulas_that_were_right(formula):
    result = saved("=" + formula)
    assert result[0] == formula
    assert not is_dynamic(result)


def test_array_formula():
    assert saved("{=SUM('SORT(1)'!A1:A3)}", "write_array_formula")[0] == "SUM('SORT(1)'!A1:A3)"
