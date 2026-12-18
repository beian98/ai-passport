"""Original flat poster illustrations for news cards (Pillow only).

render(motif, accent, seed) -> RGB Image of IMG_W x IMG_H. Drawn at 3x and
downsampled so edges are anti-aliased. Every motif is simple geometry, so the
output is original artwork with no third-party image rights.
"""

from __future__ import annotations

import math
import random

IMG_W, IMG_H = 240, 112
SS = 3  # supersampling factor

MOTIFS = (
    "chip", "candles_up", "candles_down", "battery", "robot", "building", "globe",
    "coins", "car", "rocket", "server", "factory", "pill", "house", "oil", "ship",
)


def _rgb(hex_rgb: int) -> tuple[int, int, int]:
    return (hex_rgb >> 16) & 255, (hex_rgb >> 8) & 255, hex_rgb & 255


def _mix(a, b, t: float):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


class _Pen:
    """Draws in 240x112 design units on the supersampled canvas."""

    def __init__(self, draw: ImageDraw.ImageDraw):
        self.d = draw

    def _p(self, pts):
        return [v * SS for v in pts]

    def rect(self, x0, y0, x1, y1, fill, r=0, outline=None, width=0):
        self.d.rounded_rectangle(self._p((x0, y0, x1, y1)), radius=r * SS, fill=fill,
                                 outline=outline, width=width * SS)

    def ellipse(self, x0, y0, x1, y1, fill=None, outline=None, width=0):
        self.d.ellipse(self._p((x0, y0, x1, y1)), fill=fill, outline=outline, width=width * SS)

    def poly(self, pts, fill):
        self.d.polygon([(x * SS, y * SS) for x, y in pts], fill=fill)

    def line(self, pts, fill, width):
        self.d.line([(x * SS, y * SS) for x, y in pts], fill=fill, width=width * SS, joint="curve")

    def arc(self, box, start, end, fill, width):
        self.d.arc(self._p(box), start, end, fill=fill, width=width * SS)


def _background(accent, rng: random.Random):
    from PIL import Image, ImageDraw

    dark = _mix(accent, (8, 10, 16), 0.78)
    mid = _mix(accent, (8, 10, 16), 0.35)
    img = Image.new("RGB", (IMG_W * SS, IMG_H * SS))
    d = ImageDraw.Draw(img)
    for y in range(IMG_H * SS):
        d.line([(0, y), (IMG_W * SS, y)], fill=_mix(mid, dark, y / (IMG_H * SS)))
    pen = _Pen(d)
    glow = _mix(accent, (255, 255, 255), 0.15)
    for _ in range(3):  # soft bokeh circles
        r = rng.randint(18, 44)
        cx, cy = rng.randint(0, IMG_W), rng.randint(0, IMG_H)
        pen.ellipse(cx - r, cy - r, cx + r, cy + r, fill=_mix(glow, dark, 0.72))
    for x in range(8, IMG_W, 16):  # dotted grid
        for y in range(8, IMG_H, 16):
            pen.ellipse(x - 0.6, y - 0.6, x + 0.6, y + 0.6, fill=_mix(accent, dark, 0.45))
    return img


def _candles(pen, accent, rng, up: bool):
    red, green = (242, 85, 90), (45, 190, 126)
    y = 94 if up else 20
    pts = []
    for i in range(9):
        x = 96 + i * 14
        step = rng.randint(4, 8) * (-1 if up else 1)
        o, c = y, y + step
        lo, hi = min(o, c) - rng.randint(2, 6), max(o, c) + rng.randint(2, 6)
        col = red if c < o else green  # A-share colours: red rises
        pen.line([(x, lo), (x, hi)], col, 1)
        pen.rect(x - 4, min(o, c), x + 4, max(o, c) + 1, col, r=1)
        pts.append((x, c))
        y = c
    pen.line(pts, (255, 255, 255), 2)
    end = pts[-1]
    tip = (end[0] + 12, end[1] - 8) if up else (end[0] + 12, end[1] + 8)
    pen.line([end, tip], (255, 255, 255), 3)


def _draw_motif(pen: _Pen, motif: str, accent, rng: random.Random):
    white, light = (250, 250, 252), _mix(accent, (255, 255, 255), 0.55)
    deep = _mix(accent, (10, 12, 18), 0.55)
    cx, cy = 172, 56
    if motif == "chip":
        pen.rect(cx - 30, cy - 30, cx + 30, cy + 30, deep, r=6, outline=light, width=2)
        pen.rect(cx - 16, cy - 16, cx + 16, cy + 16, light, r=3)
        for i in range(-2, 3):
            o = i * 11
            for a, b in (((cx + o, cy - 30), (cx + o, cy - 40)), ((cx + o, cy + 30), (cx + o, cy + 40)),
                         ((cx - 30, cy + o), (cx - 40, cy + o)), ((cx + 30, cy + o), (cx + 40, cy + o))):
                pen.line([a, b], white, 2)
        pen.line([(cx - 40, cy + 22), (60, cy + 22), (48, cy + 34)], light, 1)
        pen.line([(cx - 40, cy - 22), (70, cy - 22), (58, cy - 34)], light, 1)
    elif motif in ("candles_up", "candles_down"):
        _candles(pen, accent, rng, motif == "candles_up")
    elif motif == "battery":
        pen.rect(cx - 42, cy - 22, cx + 34, cy + 22, None, r=6, outline=white, width=3)
        pen.rect(cx + 36, cy - 8, cx + 42, cy + 8, white, r=2)
        for i in range(3):
            pen.rect(cx - 36 + i * 23, cy - 16, cx - 18 + i * 23, cy + 16, light, r=2)
        pen.poly([(cx - 2, cy - 30), (cx - 16, cy + 4), (cx - 2, cy + 4), (cx - 8, cy + 30),
                  (cx + 12, cy - 6), (cx - 2, cy - 6)], (255, 214, 10))
    elif motif == "robot":
        pen.line([(cx, cy - 34), (cx, cy - 26)], white, 2)
        pen.ellipse(cx - 4, cy - 40, cx + 4, cy - 32, fill=(255, 214, 10))
        pen.rect(cx - 30, cy - 26, cx + 30, cy + 14, light, r=10)
        pen.rect(cx - 22, cy - 16, cx + 22, cy + 4, deep, r=6)
        pen.ellipse(cx - 15, cy - 11, cx - 5, cy - 1, fill=(64, 224, 208))
        pen.ellipse(cx + 5, cy - 11, cx + 15, cy - 1, fill=(64, 224, 208))
        pen.rect(cx - 22, cy + 18, cx + 22, cy + 46, white, r=6)
        pen.line([(cx - 22, cy + 26), (cx - 40, cy + 12)], white, 4)
        pen.line([(cx + 22, cy + 26), (cx + 40, cy + 40)], white, 4)
    elif motif == "building":
        pen.poly([(cx - 46, cy - 14), (cx, cy - 40), (cx + 46, cy - 14)], white)
        pen.rect(cx - 42, cy - 14, cx + 42, cy - 8, light)
        for i in range(5):
            x = cx - 34 + i * 17
            pen.rect(x - 4, cy - 6, x + 4, cy + 30, white, r=1)
        pen.rect(cx - 48, cy + 32, cx + 48, cy + 40, light, r=1)
        pen.ellipse(cx - 6, cy - 32, cx + 6, cy - 20, fill=(255, 214, 10))
    elif motif == "globe":
        pen.ellipse(cx - 38, cy - 38, cx + 38, cy + 38, fill=deep, outline=white, width=2)
        pen.ellipse(cx - 16, cy - 38, cx + 16, cy + 38, outline=light, width=2)
        for dy in (-20, 0, 20):
            w = math.sqrt(38 ** 2 - dy ** 2)
            pen.line([(cx - w, cy + dy), (cx + w, cy + dy)], light, 1)
        pen.arc((cx - 70, cy - 60, cx + 50, cy + 30), 200, 330, (255, 214, 10), 2)
        pen.ellipse(cx + 30, cy - 50, cx + 38, cy - 42, fill=(255, 214, 10))
    elif motif == "coins":
        gold, edge = (255, 200, 60), (196, 140, 20)
        for i in range(5):
            y = cy + 30 - i * 10
            pen.ellipse(cx - 40, y - 7, cx - 4, y + 7, fill=gold, outline=edge, width=1)
        for i in range(3):
            y = cy + 30 - i * 10
            pen.ellipse(cx + 2, y - 7, cx + 38, y + 7, fill=gold, outline=edge, width=1)
        pen.ellipse(cx + 2, cy - 36, cx + 38, cy, fill=white)
        pen.line([(cx + 12, cy - 10), (cx + 28, cy - 26)], deep, 2)
        pen.ellipse(cx + 10, cy - 28, cx + 16, cy - 22, outline=deep, width=2)
        pen.ellipse(cx + 24, cy - 14, cx + 30, cy - 8, outline=deep, width=2)
    elif motif == "car":
        pen.rect(cx - 50, cy - 2, cx + 50, cy + 22, white, r=10)
        pen.poly([(cx - 30, cy - 2), (cx - 16, cy - 24), (cx + 18, cy - 24), (cx + 34, cy - 2)], white)
        pen.poly([(cx - 22, cy - 4), (cx - 12, cy - 19), (cx - 1, cy - 19), (cx - 1, cy - 4)], light)
        pen.poly([(cx + 3, cy - 4), (cx + 3, cy - 19), (cx + 15, cy - 19), (cx + 26, cy - 4)], light)
        for x in (cx - 28, cx + 28):
            pen.ellipse(x - 12, cy + 10, x + 12, cy + 34, fill=(20, 22, 28))
            pen.ellipse(x - 5, cy + 17, x + 5, cy + 27, fill=light)
        pen.poly([(cx + 2, cy + 2), (cx - 6, cy + 14), (cx, cy + 14), (cx - 4, cy + 22),
                  (cx + 8, cy + 8), (cx + 2, cy + 8)], (45, 190, 126))
    elif motif == "rocket":
        pen.poly([(cx, cy - 46), (cx + 14, cy - 20), (cx + 14, cy + 18), (cx - 14, cy + 18),
                  (cx - 14, cy - 20)], white)
        pen.ellipse(cx - 7, cy - 20, cx + 7, cy - 6, fill=light, outline=deep, width=2)
        pen.poly([(cx - 14, cy + 2), (cx - 28, cy + 24), (cx - 14, cy + 18)], light)
        pen.poly([(cx + 14, cy + 2), (cx + 28, cy + 24), (cx + 14, cy + 18)], light)
        pen.poly([(cx - 9, cy + 20), (cx, cy + 46), (cx + 9, cy + 20)], (255, 150, 40))
        pen.poly([(cx - 4, cy + 20), (cx, cy + 36), (cx + 4, cy + 20)], (255, 230, 90))
        for _ in range(12):
            x, y = rng.randint(90, 236), rng.randint(4, 108)
            pen.ellipse(x - 1, y - 1, x + 1, y + 1, fill=white)
    elif motif == "server":
        for i in range(4):
            y = cy - 40 + i * 21
            pen.rect(cx - 34, y, cx + 34, y + 17, deep, r=3, outline=light, width=1)
            for k in range(3):
                pen.ellipse(cx + 14 + k * 6, y + 6, cx + 18 + k * 6, y + 10,
                            fill=(45, 190, 126) if k else (255, 214, 10))
            pen.rect(cx - 28, y + 6, cx + 2, y + 10, light, r=1)
        pen.ellipse(cx - 74, cy - 36, cx - 42, cy - 12, fill=white)
        pen.ellipse(cx - 60, cy - 44, cx - 30, cy - 16, fill=white)
        pen.line([(cx - 44, cy - 10), (cx - 44, cy + 20), (cx - 34, cy + 20)], light, 2)
    elif motif == "factory":
        pen.poly([(cx - 50, cy + 36), (cx - 50, cy), (cx - 26, cy - 14), (cx - 26, cy),
                  (cx - 2, cy - 14), (cx - 2, cy), (cx + 22, cy - 14), (cx + 22, cy + 36)], white)
        pen.rect(cx + 26, cy - 34, cx + 38, cy + 36, light, r=2)
        for x in (cx - 40, cx - 16, cx + 8):
            pen.rect(x, cy + 10, x + 10, cy + 20, deep, r=1)
        for i, r in enumerate((6, 8, 10)):
            pen.ellipse(cx + 32 - r + i * 6, cy - 40 - i * 8 - r, cx + 32 + r + i * 6,
                        cy - 40 - i * 8 + r, fill=_mix(light, (255, 255, 255), 0.4))
    elif motif == "pill":
        pen.rect(cx - 40, cy - 14, cx + 20, cy + 14, white, r=14)
        pen.rect(cx - 10, cy - 14, cx + 20, cy + 14, (242, 85, 90), r=14)
        pen.rect(cx - 10, cy - 14, cx + 6, cy + 14, (242, 85, 90))
        for i in range(8):
            t = i / 7
            x = cx + 32 + 10 * math.sin(t * math.pi * 2)
            x2 = cx + 32 - 10 * math.sin(t * math.pi * 2)
            y = cy - 36 + t * 72
            pen.line([(x, y), (x2, y)], light, 2)
        pen.line([(cx + 32 + 10 * math.sin(t / 20 * math.pi * 2), cy - 36 + t / 20 * 72)
                  for t in range(21)], white, 2)
        pen.line([(cx + 32 - 10 * math.sin(t / 20 * math.pi * 2), cy - 36 + t / 20 * 72)
                  for t in range(21)], white, 2)
    elif motif == "house":
        pen.poly([(cx - 40, cy - 2), (cx, cy - 38), (cx + 40, cy - 2)], white)
        pen.rect(cx - 30, cy - 4, cx + 30, cy + 38, light, r=2)
        pen.rect(cx - 8, cy + 14, cx + 8, cy + 38, deep, r=2)
        pen.rect(cx - 24, cy + 4, cx - 12, cy + 16, white, r=1)
        pen.rect(cx + 12, cy + 4, cx + 24, cy + 16, white, r=1)
        pen.ellipse(cx + 34, cy - 40, cx + 58, cy - 16, fill=(255, 214, 10))
    elif motif == "oil":
        pen.rect(cx - 24, cy - 34, cx + 24, cy + 38, light, r=6)
        for y in (cy - 16, cy + 2, cy + 20):
            pen.rect(cx - 24, y, cx + 24, y + 4, white)
        pen.poly([(cx - 44, cy - 10), (cx - 52, cy + 6), (cx - 44, cy + 14), (cx - 36, cy + 6)],
                 (20, 22, 28))
        pen.ellipse(cx - 52, cy - 4, cx - 36, cy + 14, fill=(20, 22, 28))
        pen.line([(cx + 34, cy + 30), (cx + 34, cy - 30), (cx + 50, cy - 40)], white, 3)
    elif motif == "ship":
        pen.poly([(cx - 56, cy + 12), (cx + 50, cy + 12), (cx + 38, cy + 34), (cx - 46, cy + 34)], white)
        cols = [(242, 85, 90), (255, 200, 60), (45, 190, 126), light]
        for row in range(2):
            for i in range(5):
                x = cx - 44 + i * 17
                pen.rect(x, cy - 6 - row * 14, x + 15, cy + 10 - row * 14,
                         cols[(i + row * 2 + rng.randint(0, 3)) % 4], r=1)
        pen.rect(cx + 40, cy - 30, cx + 48, cy + 12, white, r=1)
        for i in range(4):
            y = cy + 40 + (i % 2) * 2
            pen.arc((cx - 60 + i * 30, y - 4, cx - 40 + i * 30, y + 6), 200, 340, light, 2)
    else:
        raise ValueError(f"unknown motif {motif!r}; choose one of {', '.join(MOTIFS)}")


def render(motif: str, accent: int, seed: int = 0):
    from PIL import Image, ImageDraw, ImageFilter  # imported here so validation works without Pillow

    acc = _rgb(accent)
    img = _background(acc, random.Random(f"bg:{motif}:{seed}"))
    pen = _Pen(ImageDraw.Draw(img))
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    _draw_motif(_Pen(ImageDraw.Draw(shadow)), motif, (0, 0, 0), random.Random(f"{motif}:{seed}"))
    shadow = shadow.filter(ImageFilter.GaussianBlur(4 * SS))
    alpha = shadow.getchannel("A").point(lambda v: v * 0.45)
    img.paste((0, 0, 0), (2 * SS, 4 * SS), alpha)
    _draw_motif(pen, motif, acc, random.Random(f"{motif}:{seed}"))
    return img.resize((IMG_W, IMG_H), Image.LANCZOS)
