"""The same picture data, stored in different ways, must read back the same."""
import io
import zlib

import pytest

from pypdf import PdfReader
from pypdf.errors import PdfReadError
from pypdf.filters import FlateDecode, LZWDecode
from pypdf.generic import DictionaryObject, NameObject, NumberObject


def lzw(data: bytes) -> bytes:
    """Encode as LZW, with 9-bit codes only: start a new table before it grows."""
    bits = ""
    for i, byte in enumerate(data):
        if i % 100 == 0:
            bits += format(256, "09b")
        bits += format(byte, "09b")
    bits += format(257, "09b")
    bits += "0" * (-len(bits) % 8)
    return int(bits, 2).to_bytes(len(bits) // 8, "big")


def params(**values):
    return DictionaryObject({NameObject("/" + k): NumberObject(v) for k, v in values.items()})


def paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    return a if pa <= pb and pa <= pc else b if pb <= pc else c


def png(raw, row, bpp, kinds):
    out, prev = b"", bytes(row)
    for n in range(0, len(raw), row):
        line, kind = raw[n:n + row], kinds[(n // row) % len(kinds)]
        out += bytes([kind])
        for i, value in enumerate(line):
            a, c = (line[i - bpp], prev[i - bpp]) if i >= bpp else (0, 0)
            b = prev[i]
            out += bytes([(value - [0, a, b, (a + b) // 2, paeth(a, b, c)][kind]) % 256])
        prev = line
    return out


def tiff(raw, row, bpp):
    return bytes((v - (raw[i - bpp] if i % row >= bpp else 0)) % 256 for i, v in enumerate(raw))


RAW = bytes((i * i * 7 + i * 3) % 256 for i in range(5 * 3 * 8))  # 5 pixels wide, RGB, 8 rows


@pytest.mark.parametrize("kinds", [[0], [1], [2], [3], [4], [0, 1, 2, 3, 4]])
@pytest.mark.parametrize("predictor", [10, 12, 15])
def test_png_prediction(predictor, kinds):
    p = params(Predictor=predictor, Colors=3, Columns=5, BitsPerComponent=8)
    assert LZWDecode.decode(lzw(png(RAW, 15, 3, kinds)), p) == RAW


def test_tiff_prediction():
    assert LZWDecode.decode(lzw(tiff(RAW, 15, 3)), params(Predictor=2, Colors=3, Columns=5)) == RAW


@pytest.mark.parametrize("p", [None, params(), params(Predictor=1), params(Predictor=1, Columns=5), params(EarlyChange=1)])
def test_no_prediction(p):
    assert LZWDecode.decode(lzw(RAW), p) == RAW


@pytest.mark.parametrize("bad", [params(Predictor=7), params(Predictor=12, Columns=0), params(Predictor=12, BitsPerComponent=32)])
def test_bad_settings_fail_like_flate(bad):
    with pytest.raises(PdfReadError):
        FlateDecode.decode(zlib.compress(RAW), bad)
    with pytest.raises(PdfReadError):
        LZWDecode.decode(lzw(RAW), bad)


def pdf_with_stream(entries: bytes, data: bytes) -> PdfReader:
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b"<< /Type /Pages /Kids [] /Count 0 >>",
               b"<< " + entries + b" /Length %d >>\nstream\n" % len(data) + data + b"\nendstream"]
    out, offsets = b"%PDF-1.7\n", []
    for n, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % n + body + b"\nendobj\n"
    start = len(out)
    out += b"xref\n0 4\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer << /Size 4 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % start
    return PdfReader(io.BytesIO(out))


SETTINGS = b"<< /Predictor 15 /Colors 3 /Columns 5 >>"


@pytest.mark.parametrize("entries,wrap", [
    (b"/Filter /LZWDecode /DecodeParms " + SETTINGS, lambda d: d),
    (b"/Filter [/LZWDecode] /DecodeParms [" + SETTINGS + b"]", lambda d: d),
    (b"/Filter [/ASCIIHexDecode /LZWDecode] /DecodeParms [null " + SETTINGS + b"]", lambda d: d.hex().encode() + b">"),
], ids=["name", "array", "chain"])
def test_stream_in_a_file(entries, wrap):
    reader = pdf_with_stream(entries, wrap(lzw(png(RAW, 15, 3, [4, 2, 1]))))
    assert reader.get_object(3).get_data() == RAW


def test_flate_is_unchanged():
    p = params(Predictor=15, Colors=3, Columns=5)
    assert FlateDecode.decode(zlib.compress(png(RAW, 15, 3, [0, 1, 2, 3, 4])), p) == RAW
    assert FlateDecode.decode(zlib.compress(tiff(RAW, 15, 3)), params(Predictor=2, Colors=3, Columns=5)) == RAW
    assert FlateDecode.decode(zlib.compress(RAW), None) == RAW
