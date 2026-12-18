#!/usr/bin/env python3
"""Build, check and push news packs for the AI Passport news-card firmware.

  check  content.json              validate text, charset and layout limits
  build  content.json -o x.pack    validate, draw pictures, write the pack
         [--preview DIR]           also save every picture plus a contact sheet
  push   x.pack [--port PORT]      write the pack to the device's `news`
                                   partition over USB-C with esptool (the board
                                   resets, about 10 s); never touches the app or NVS

The JSON schema is documented in skills/passport-news-daily/SKILL.md; the
layout limits are LIMITS below. The device parser is main/news_pack.c.
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FONT_DIR = ROOT / "assets" / "fonts"
sys.path.insert(0, str(Path(__file__).resolve().parent))

from news_art import IMG_H, IMG_W, MOTIFS, render  # noqa: E402

PAGES = ("chain", "business", "long")
LIST_MAX = 4
STANCES = {"neutral": 0, "positive": 1, "negative": 2}
ACCENTS = {"股票": 0x3E63DD, "金融": 0xC9971C, "科技": 0x0EA5E9, "政策": 0xF76B15,
           "经济": 0x8B5CF6}
DEFAULT_ACCENT = 0x64748B
# field -> (font, max width px, max lines). Must match main/news_ui.c geometry.
LIMITS = {
    "category": ("16", 64, 1),
    "title": ("24b", 208, 3),
    "verdict": ("16", 184, 2),
    "summary": ("16", 208, 8),
    "source": ("16", 160, 1),
    "text": ("16", 208, 4),
    "industry": ("16", 92, 1),
}
BREAK_CHARS = " ,.;:-_)}"


def load_font_metrics() -> tuple[set[str], dict[str, dict[int, float]]]:
    charset = set((FONT_DIR / "news_charset.txt").read_text(encoding="utf-8").rstrip("\n"))
    adv = {}
    for key, name in (("16", "news_font_16"), ("24b", "news_font_24b")):
        src = (FONT_DIR / f"{name}.c").read_text(encoding="utf-8")
        adv[key] = {int(cp, 16): int(a) / 16 for a, cp in
                    re.findall(r"\{-?\d+, (\d+), -?\d+, -?\d+, -?\d+, -?\d+\} /\* U\+([0-9A-F]+)", src)}
    return charset, adv


def count_lines(text: str, adv: dict[int, float], width: int) -> int:
    """Greedy wrap approximating LVGL: CJK breaks anywhere, ASCII at BREAK_CHARS."""
    tokens, word = [], ""
    for ch in text:
        if ord(ch) < 0x80:
            word += ch
            if ch in BREAK_CHARS:
                tokens.append(word)
                word = ""
        else:
            if word:
                tokens.append(word)
                word = ""
            tokens.append(ch)
    if word:
        tokens.append(word)
    lines, cur = 1, 0.0
    for tok in tokens:
        w = sum(adv.get(ord(c), 16) for c in tok)
        if cur + w <= width:
            cur += w
            continue
        if tok.strip() == "" and cur:  # trailing space never wraps on its own
            continue
        lines += 1
        cur = 0.0
        for c in tok:  # a token wider than the line breaks at the char that overflows
            cw = adv.get(ord(c), 16)
            if cur + cw > width and cur:
                lines += 1
                cur = 0.0
            cur += cw
    return lines


def validate(doc: dict) -> list[str]:
    charset, adv = load_font_metrics()
    errors: list[str] = []

    def text_field(where: str, value, kind: str, required=True) -> None:
        if not isinstance(value, str) or (required and not value.strip()):
            errors.append(f"{where}: must be a non-empty string")
            return
        bad = sorted({c for c in value if c not in charset})
        if bad:
            shown = " ".join(f"{c}(U+{ord(c):04X})" for c in bad)
            errors.append(f"{where}: characters outside the device font: {shown} -- rephrase")
        font, width, max_lines = LIMITS[kind]
        if len(value.encode("utf-8")) > 1000:
            errors.append(f"{where}: too long")
        elif value and count_lines(value, adv[font], width) > max_lines:
            errors.append(f"{where}: needs more than {max_lines} line(s) at {width}px -- shorten")

    items = doc.get("items")
    if not isinstance(doc.get("date"), str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", doc["date"]):
        errors.append("date: must be YYYY-MM-DD")
    if not isinstance(items, list) or not 1 <= len(items) <= 99:
        return errors + ["items: must be a list of 1..99 news items"]
    for n, it in enumerate(items, 1):
        w = f"items[{n}]"
        if not isinstance(it, dict):
            errors.append(f"{w}: must be an object")
            continue
        for key in ("category", "title", "verdict", "summary"):
            text_field(f"{w}.{key}", it.get(key), key)
        text_field(f"{w}.source", f"{it.get('source', '')} · {it.get('date', '')}", "source")
        if not re.fullmatch(r"\d{2}-\d{2}", str(it.get("date", ""))):
            errors.append(f"{w}.date: must be MM-DD")
        if it.get("stance") not in STANCES:
            errors.append(f"{w}.stance: one of {', '.join(STANCES)}")
        if "image" not in it and it.get("motif") not in MOTIFS:
            errors.append(f"{w}.motif: one of {', '.join(MOTIFS)} (or give an image path)")
        if "accent" in it and not re.fullmatch(r"#[0-9A-Fa-f]{6}", str(it["accent"])):
            errors.append(f"{w}.accent: must be #RRGGBB")
        pages = it.get("pages") if isinstance(it.get("pages"), dict) else {}
        for p in PAGES:
            page = pages.get(p)
            if not isinstance(page, dict):
                errors.append(f"{w}.pages.{p}: missing")
                continue
            text_field(f"{w}.pages.{p}.text", page.get("text"), "text")
            for side in ("good", "risk"):
                lst = page.get(side)
                if not isinstance(lst, list) or not 1 <= len(lst) <= LIST_MAX:
                    errors.append(f"{w}.pages.{p}.{side}: list of 1..{LIST_MAX} industries")
                    continue
                for k, name in enumerate(lst):
                    text_field(f"{w}.pages.{p}.{side}[{k}]", name, "industry")
    return errors


def to_rgb565(img) -> bytes:
    """RGB565 little-endian (LVGL native) with 4x4 ordered dithering."""
    bayer = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)
    px = img.convert("RGB").load()
    out = bytearray()
    for y in range(IMG_H):
        for x in range(IMG_W):
            r, g, b = px[x, y]
            t = bayer[(y & 3) * 4 + (x & 3)] / 16 - 0.5
            r = min(31, max(0, int(r / 255 * 31 + 0.5 + t)))
            g = min(63, max(0, int(g / 255 * 63 + 0.5 + t)))
            b = min(31, max(0, int(b / 255 * 31 + 0.5 + t)))
            out += struct.pack("<H", (r << 11) | (g << 5) | b)
    return bytes(out)


def picture(it: dict, base: Path, accent: int, seed: int):
    from PIL import Image, ImageOps

    if "image" in it:
        img = Image.open(base / it["image"]).convert("RGB")
        return ImageOps.fit(img, (IMG_W, IMG_H), Image.LANCZOS)
    return render(it["motif"], accent, seed)


def build(doc: dict, base: Path, preview: Path | None) -> bytes:
    items = doc["items"]
    head = 32 + 16 * len(items)
    texts, metas, images = [], [], []
    for n, it in enumerate(items):
        accent = int(it["accent"][1:], 16) if "accent" in it else ACCENTS.get(it["category"], DEFAULT_ACCENT)
        fields = [it["category"], it["title"], it["verdict"], it["summary"], it["source"], it["date"]]
        for p in PAGES:
            page = it["pages"][p]
            fields.append(page["text"])
            for side in ("good", "risk"):
                fields += (page[side] + [""] * LIST_MAX)[:LIST_MAX]
        texts.append(b"".join(f.encode("utf-8") + b"\0" for f in fields))
        metas.append((STANCES[it["stance"]], accent))
        img = picture(it, base, accent, n)
        images.append(to_rgb565(img))
        if preview:
            img.save(preview / f"{n + 1:02d}.png")

    body = bytearray()
    text_offs = []
    for t in texts:
        text_offs.append(head + len(body))
        body += t
    body += b"\0" * (-(head + len(body)) % 4)
    img_offs = []
    for im in images:
        img_offs.append(head + len(body))
        body += im
    entries = b"".join(struct.pack("<IIHBBI", to, io, len(t), st, 0, ac)
                       for to, io, t, (st, ac) in zip(text_offs, img_offs, texts, metas))
    size = head + len(body)
    rest = struct.pack("<HHHH12s", len(items), IMG_W, IMG_H, 0, doc["date"].encode()) + entries + body
    return b"NWP1" + struct.pack("<II", size, zlib.crc32(rest)) + rest  # crc: bytes 12..size


def contact_sheet(preview: Path, count: int) -> None:
    from PIL import Image

    cols = 4
    rows = (count + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (IMG_W + 8) + 8, rows * (IMG_H + 8) + 8), (30, 30, 34))
    for n in range(count):
        tile = Image.open(preview / f"{n + 1:02d}.png")
        sheet.paste(tile, (8 + (n % cols) * (IMG_W + 8), 8 + (n // cols) * (IMG_H + 8)))
    sheet.save(preview / "sheet.png")


def news_partition() -> tuple[int, int]:
    for line in (ROOT / "partitions.csv").read_text(encoding="utf-8").splitlines():
        cols = [c.strip() for c in line.split("#")[0].split(",")]
        if cols[0] == "news":
            return int(cols[3], 0), int(cols[4], 0)
    sys.exit("partitions.csv has no `news` partition")


def esptool_cmd() -> list[str]:
    exe = shutil.which("esptool.py") or shutil.which("esptool")
    if exe:
        return [exe]
    idf_py = os.environ.get("IDF_PYTHON_ENV_PATH")
    if idf_py:
        return [str(Path(idf_py) / "bin" / "python"), "-m", "esptool"]
    sys.exit("esptool not found: activate ESP-IDF (. ~/esp/esp-idf-v5.5.3/export.sh) "
             "or `pip install esptool`")


def check_pack(data: bytes, size: int) -> None:
    if len(data) > size:
        sys.exit(f"pack is {len(data)} bytes; the news partition holds {size}")
    if data[:4] != b"NWP1" or zlib.crc32(data[12:]) != struct.unpack_from("<I", data, 8)[0]:
        sys.exit("not a valid news pack (rebuild it)")


def push(pack: Path, port: str | None, dry_run: bool) -> int:
    data = pack.read_bytes()
    offset, size = news_partition()
    check_pack(data, size)
    if not port:
        ports = sorted(glob.glob("/dev/cu.usbmodem*") + glob.glob("/dev/ttyACM*"))
        if len(ports) != 1:
            sys.exit(f"found {len(ports)} USB serial ports {ports}; pass --port")
        port = ports[0]
    cmd = esptool_cmd() + ["--chip", "esp32c3", "-p", port, "-b", "460800",
                           "--before", "default_reset", "--after", "hard_reset",
                           "write_flash", hex(offset), str(pack)]
    print(" ".join(cmd))
    return 0 if dry_run else subprocess.call(cmd)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("json")
    b = sub.add_parser("build")
    b.add_argument("json")
    b.add_argument("-o", "--output", required=True)
    b.add_argument("--preview")
    p = sub.add_parser("push")
    p.add_argument("pack")
    p.add_argument("--port")
    p.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if args.cmd == "push":
        return push(Path(args.pack), args.port, args.dry_run)

    path = Path(args.json)
    doc = json.loads(path.read_text(encoding="utf-8"))
    errors = validate(doc)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        print(f"{len(errors)} problem(s); fix the JSON and run again", file=sys.stderr)
        return 1
    if args.cmd == "check":
        print(f"OK: {len(doc['items'])} items")
        return 0
    preview = Path(args.preview) if args.preview else None
    if preview:
        preview.mkdir(parents=True, exist_ok=True)
    data = build(doc, path.parent, preview)
    if len(data) > news_partition()[1]:
        print(f"pack is {len(data)} bytes, larger than the news partition", file=sys.stderr)
        return 1
    Path(args.output).write_bytes(data)
    if preview:
        contact_sheet(preview, len(doc["items"]))
    print(f"wrote {args.output}: {len(doc['items'])} items, {len(data)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
