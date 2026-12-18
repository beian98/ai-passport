#!/usr/bin/env python3
"""Host tests for tools/news: content validation, pack writing, font/charset consistency."""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import struct
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "news"))

import news_pack  # noqa: E402

SAMPLE = json.loads((ROOT / "tests" / "news" / "sample_news.json").read_text(encoding="utf-8"))
BUILTIN_JSON = ROOT / "assets" / "news" / "builtin_news.json"
BUILTIN_PACK = ROOT / "assets" / "news" / "builtin_news.pack"


def read_pack(data: bytes):
    """Minimal reader mirroring main/news_pack.c, for round-trip checks."""
    assert data[:4] == b"NWP1"
    size, crc = struct.unpack_from("<II", data, 4)
    assert size == len(data) and crc == zlib.crc32(data[12:size])
    count, w, h = struct.unpack_from("<HHH", data, 12)
    items = []
    for i in range(count):
        text_off, img_off, text_len, stance, _, accent = struct.unpack_from("<IIHBBI", data, 32 + 16 * i)
        fields = data[text_off:text_off + text_len].split(b"\0")[:-1]
        items.append(([f.decode("utf-8") for f in fields], img_off, stance, accent))
    return (w, h), items


class ValidateTest(unittest.TestCase):
    def test_sample_is_valid(self) -> None:
        self.assertEqual(news_pack.validate(SAMPLE), [])

    def test_rejects_glyph_outside_font(self) -> None:
        doc = copy.deepcopy(SAMPLE)
        doc["items"][0]["title"] = "镕基测试"  # U+9555 is not in GB2312
        errors = news_pack.validate(doc)
        self.assertTrue(any("U+9555" in e for e in errors), errors)

    def test_rejects_overflowing_text(self) -> None:
        doc = copy.deepcopy(SAMPLE)
        doc["items"][0]["pages"]["chain"]["good"] = ["这个行业名字太长了"]
        doc["items"][1]["summary"] = "长" * 120
        errors = news_pack.validate(doc)
        self.assertTrue(any("chain.good[0]" in e for e in errors), errors)
        self.assertTrue(any("items[2].summary" in e for e in errors), errors)

    def test_rejects_bad_structure(self) -> None:
        doc = copy.deepcopy(SAMPLE)
        doc["items"][0]["stance"] = "bullish"
        doc["items"][0]["motif"] = "unicorn"
        del doc["items"][1]["pages"]["long"]
        errors = news_pack.validate(doc)
        for needle in ("stance", "motif", "pages.long"):
            self.assertTrue(any(needle in e for e in errors), (needle, errors))

    def test_line_wrap_matches_lvgl_rules(self) -> None:
        adv = {ord(c): 16.0 for c in "一二三四五六七八九十"} | {ord(c): 8.0 for c in "abc "}
        self.assertEqual(news_pack.count_lines("一二三四", adv, 64), 1)
        self.assertEqual(news_pack.count_lines("一二三四五", adv, 64), 2)
        # An ASCII word is not split while it fits on its own line.
        self.assertEqual(news_pack.count_lines("一二三abc", adv, 64), 2)


class PackTest(unittest.TestCase):
    @unittest.skipUnless(importlib.util.find_spec("PIL"), "Pillow not installed")
    def test_build_round_trip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            data = news_pack.build(SAMPLE, ROOT / "tests" / "news", Path(tmp))
            self.assertTrue((Path(tmp) / "01.png").is_file())
        (w, h), items = read_pack(data)
        self.assertEqual((w, h), (240, 112))
        fields, img_off, stance, accent = items[0]
        self.assertEqual(len(fields), 6 + 3 * 9)
        self.assertEqual(fields[1], SAMPLE["items"][0]["title"])
        self.assertEqual(img_off % 4, 0)
        self.assertEqual(len(data) - items[1][1], 240 * 112 * 2)
        self.assertEqual((stance, accent), (1, news_pack.ACCENTS["科技"]))

    def test_builtin_pack_matches_its_json(self) -> None:
        doc = json.loads(BUILTIN_JSON.read_text(encoding="utf-8"))
        self.assertEqual(news_pack.validate(doc), [])
        _, items = read_pack(BUILTIN_PACK.read_bytes())
        self.assertEqual(len(items), len(doc["items"]))
        for (fields, *_), it in zip(items, doc["items"]):
            self.assertEqual(fields[:6], [it[k] for k in
                                          ("category", "title", "verdict", "summary", "source", "date")],
                             "assets/news/builtin_news.pack is stale: rebuild it from the JSON")
            self.assertEqual(fields[6], it["pages"]["chain"]["text"])

    def test_pack_fits_partition(self) -> None:
        self.assertLessEqual(BUILTIN_PACK.stat().st_size, news_pack.news_partition()[1])


class FontTest(unittest.TestCase):
    def test_charset_equals_font_cmaps(self) -> None:
        charset = (ROOT / "assets" / "fonts" / "news_charset.txt").read_text(encoding="utf-8").rstrip("\n")
        for name in ("news_font_16", "news_font_24b"):
            src = (ROOT / "assets" / "fonts" / f"{name}.c").read_text(encoding="utf-8")
            cps = [int(cp, 16) for cp in re.findall(r"/\* U\+([0-9A-F]+) \*/", src)]
            self.assertEqual("".join(map(chr, cps)), charset, name)
            last = re.findall(r"\{(\d+), \d+, (\d+), (\d+), -?\d+, -?\d+\} /\* U\+", src)[-1]
            index, w, h = map(int, last)
            blob = (ROOT / "assets" / "fonts" / f"{name}.bin").stat().st_size
            self.assertEqual(blob, index + (w * h + 1) // 2, f"{name}.bin does not match its .c")


if __name__ == "__main__":
    unittest.main()
