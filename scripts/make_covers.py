# -*- coding: utf-8 -*-
"""make_covers.py — spec-driven WeChat cover generator (2.35:1 head image, 1:1 share card, optional 3:4).

Pure Pillow typography + vector shapes. No generative imagery. If a spec entry gives `bg`
(a local image), it is cover-cropped and scrimmed for legibility; without `bg`, a procedural
atmospheric background is drawn (navy aurora for `dark`, paper blocks for `cream`).

Usage:
    python make_covers.py --spec covers.json
    python make_covers.py --spec covers.json --out ./covers --only wide

Spec (see assets/covers.template.json):
{
  "out": ".",
  "covers": [
    {
      "file": "封面-公众号-2.35x1.jpg",
      "size": [2000, 851],                 // default by ratio: wide 2000x851, square 1080x1080, tall 1080x1440
      "theme": "dark",                     // dark | cream
      "bg": "bg-wide.png",                 // optional local image (relative to spec file)
      "bg_anchor": [0.5, 0.5],             // cover-crop anchor, 0..1
      "scrim": "left",                     // image backgrounds: left | bottom | both | none
      "kicker": "AI 时间错位", "kicker_en": "TIME LAG",
      "hero": "2027",
      "headline": ["AI 再快 {10 倍}？"],   // 1-2 lines; {...} renders in gold with glow (dark) / orange (cream)
      "sub": "我们活在三个年份里",
      "quote_pre": "马斯克在 X 上只回了一句",
      "quote": {"en": "“Sound about right”", "cn": "听起来差不多"},
      "footer": "ELAD GIL  /  2027 AI 预测",
      "badges": [{"big": "0.0001%", "text": "活在未来", "x": 0.82, "y": 0.2, "color": "gold"}]
    }
  ]
}
Badge coordinates are fractions of the canvas (x = left edge, y = top edge). `color`: gold | cyan | ivory.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

S = 2  # supersample factor

_FONT_ENV = {"sans": "WX_SANS_FONT", "serif": "WX_SERIF_FONT", "latin": "WX_LATIN_SERIF_FONT"}
_FONT_FALLBACKS = {
    "sans": [r"C:\Windows\Fonts\NotoSansSC-VF.ttf", r"C:\Windows\Fonts\msyh.ttc",
             "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "/System/Library/Fonts/PingFang.ttc"],
    "serif": [r"C:\Windows\Fonts\NotoSerifSC-VF.ttf", r"C:\Windows\Fonts\simsun.ttc",
              "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", "/System/Library/Fonts/Songti.ttc"],
    "latin": [r"C:\Windows\Fonts\NotoSerifSC-VF.ttf", r"C:\Windows\Fonts\georgiai.ttf",
              r"C:\Windows\Fonts\georgia.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf"],
}
_font_paths: dict[str, str] = {}


def _resolve_font(kind: str) -> str:
    if kind in _font_paths:
        return _font_paths[kind]
    env = os.environ.get(_FONT_ENV[kind])
    for cand in ([env] if env else []) + _FONT_FALLBACKS[kind]:
        if cand and Path(cand).exists():
            _font_paths[kind] = cand
            return cand
    raise FileNotFoundError(f"No font for {kind!r}. Set {_FONT_ENV[kind]} to a CJK font path.")


@lru_cache(maxsize=None)
def F(kind: str, px: float, weight: str = "Bold"):
    f = ImageFont.truetype(_resolve_font(kind), max(8, int(round(px * S))))
    if weight:
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
    return f


# --------------------------------------------------------------------------- palette
IVORY = (247, 243, 233)
GOLD = (255, 190, 97)
GOLD_SOFT = (255, 214, 155)
CYAN = (118, 226, 240)
MUTED = (196, 207, 220)
NAVY = (4, 9, 17)
ORANGE = (255, 90, 45)
ORANGE_DEEP = (214, 66, 28)
INK = (22, 20, 18)
PAPER = (246, 240, 228)
LINE = (224, 214, 196)

BADGE_COLORS = {"gold": GOLD, "cyan": CYAN, "ivory": (232, 229, 222)}


# --------------------------------------------------------------------------- text engine (design-space coords -> supersampled layer)
def _metrics(text: str, f):
    l, t, r, b = f.getbbox(text)
    return l, t, r - l, b - t


def measure(text: str, f, tracking: float = 0.0) -> float:
    if not text:
        return 0.0
    if tracking:
        return sum(f.getlength(ch) for ch in text) / S + tracking * (len(text) - 1)
    return f.getlength(text) / S


def draw_text(layer: Image.Image, x: float, y: float, text: str, f, fill, *, tracking: float = 0.0,
              shadow: bool = False, glow=None, anchor_right: bool = False):
    """Draw text so its visible top-left is at design-space (x, y). Returns (x, y, w, h)."""
    if not text:
        return (x, y, 0, 0)
    px, py = x * S, y * S
    if tracking:
        widths = [f.getlength(ch) for ch in text]
        total = sum(widths) + tracking * S * (len(text) - 1)
        if anchor_right:
            px -= total
        if glow or shadow:
            # draw onto a temp layer so shadow/glow work with tracking too
            pad = 80
            tmp = Image.new("RGBA", (int(total) + pad * 2, f.size * 2 + pad * 2), (0, 0, 0, 0))
            td = ImageDraw.Draw(tmp)
            cx = pad
            for ch, w in zip(text, widths):
                td.text((cx, pad), ch, font=f, fill=fill)
                cx += w + tracking * S
            box = tmp.getchannel("A").getbbox()
            if not box:
                return (x, y, 0, 0)
            glyph = tmp.crop(box)
            # a cropped glyph's visible top-left is (0, 0): composite so that it lands on (px, py)
            gx, gy = int(round(px)), int(round(py))
            _composite_fx(layer, glyph, gx, gy, shadow, glow)
            return (gx / S, gy / S, glyph.width / S, glyph.height / S)
        else:
            cx = px
            d = ImageDraw.Draw(layer)
            for ch, w in zip(text, widths):
                d.text((cx, py), ch, font=f, fill=fill)
                cx += w + tracking * S
            return (x, y, total / S, f.size / S)
    l, t, w, h = _metrics(text, f)
    if anchor_right:
        px -= w
    gx, gy = int(round(px - l)), int(round(py - t))
    if glow or shadow:
        # tight glyph layer (visible top-left at 0,0), composited so the visible top-left lands on (px, py)
        glyph = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(glyph).text((-l, -t), text, font=f, fill=fill)
        _composite_fx(layer, glyph, int(round(px)), int(round(py)), shadow, glow)
    else:
        ImageDraw.Draw(layer).text((gx, gy), text, font=f, fill=fill)
    return (px / S, py / S, w / S, h / S)


def _composite_fx(layer, glyph: Image.Image, gx: int, gy: int, shadow: bool, glow):
    if glow:
        gl = Image.new("RGBA", (glyph.width + 80, glyph.height + 80), (0, 0, 0, 0))
        gi = Image.new("RGBA", glyph.size, tuple(glow[:3]) + (0,))
        gi.putalpha(glyph.getchannel("A").point(lambda v: int(v * (glow[3] / 255))))
        gl.alpha_composite(gi, (40, 40))
        gl = gl.filter(ImageFilter.GaussianBlur(18 * S / 2))
        layer.alpha_composite(gl, (gx - 40, gy - 40))
    if shadow:
        sh = Image.new("RGBA", (glyph.width + 80, glyph.height + 80), (0, 0, 0, 0))
        shade = Image.new("RGBA", glyph.size, (0, 0, 0, 255))
        shade.putalpha(glyph.getchannel("A"))
        sh.alpha_composite(shade, (40, 40))
        sh = sh.filter(ImageFilter.GaussianBlur(6 * S))
        sh.putalpha(sh.getchannel("A").point(lambda v: int(v * 0.62)))
        layer.alpha_composite(sh, (gx - 40, gy - 40 + int(5 * S)))
    layer.alpha_composite(glyph, (gx, gy))


def _rich_parts(s: str):
    return [p for p in re.split(r"(\{[^{}]*\})", s) if p]


def plain(s: str) -> str:
    return s.replace("{", "").replace("}", "")


def rich_width(parts, f_base, f_hi, tracking=0.0) -> float:
    return sum(measure(p[1:-1] if p.startswith("{") else p, f_hi if p.startswith("{") else f_base, tracking)
               for p in parts)


def draw_rich(layer, x, y, s, f_base, f_hi, fill, fill_hi, *, tracking=0.0, shadow=False, glow=None):
    """Draw one line with {...} in f_hi/fill_hi. Returns end x."""
    cx = x
    for p in _rich_parts(s):
        if p.startswith("{"):
            b = draw_text(layer, cx, y, p[1:-1], f_hi, fill_hi, shadow=shadow, glow=glow, tracking=tracking)
        else:
            b = draw_text(layer, cx, y, p, f_base, fill, shadow=shadow, glow=glow, tracking=tracking)
        # spacing between mixed-size segments: align by baseline-like offset
        cx += b[2]
    return cx


# --------------------------------------------------------------------------- backgrounds
def gradient(size, stops, vertical=True):
    """Linear gradient. stops: [(pos 0..1, (r,g,b,a)), ...] -> RGBA image of `size`."""
    w, h = size
    stops = sorted(stops)
    n = h if vertical else w
    pos = np.linspace(0.0, 1.0, n) if n > 1 else np.zeros(1)
    line = np.zeros((n, 4), dtype=np.float32)
    line[:] = stops[-1][1]
    line[pos <= stops[0][0]] = stops[0][1]
    for j in range(len(stops) - 1):
        p0, c0 = stops[j]
        p1, c1 = stops[j + 1]
        mask = (pos >= p0) & (pos <= p1)
        k = np.zeros(n, dtype=np.float32)
        k[mask] = (pos[mask] - p0) / (p1 - p0) if p1 > p0 else 0.0
        for c in range(4):
            line[mask, c] = c0[c] + (c1[c] - c0[c]) * k[mask]
    line[pos >= stops[-1][0]] = stops[-1][1]
    arr = np.repeat(line[:, None, :], w, axis=1) if vertical else np.repeat(line[None, :, :], h, axis=0)
    return Image.fromarray(np.clip(arr + 0.5, 0, 255).astype(np.uint8), "RGBA")


def overlay(base: Image.Image, stops, vertical=True, box=None):
    w, h = base.size
    x0, y0, x1, y1 = box or (0, 0, w, h)
    if x1 <= x0 or y1 <= y0:
        return
    base.alpha_composite(gradient((x1 - x0, y1 - y0), stops, vertical), (x0, y0))


def cover_fit(im: Image.Image, size, anchor=(0.5, 0.5)) -> Image.Image:
    tw, th = size
    sw, sh = im.size
    scale = max(tw / sw, th / sh)
    nw, nh = max(tw, int(round(sw * scale))), max(th, int(round(sh * scale)))
    im = im.resize((nw, nh), Image.LANCZOS)
    left = int(round((nw - tw) * anchor[0]))
    top = int(round((nh - th) * anchor[1]))
    return im.crop((left, top, left + tw, top + th))


def _radial_glow(layer: Image.Image, cx, cy, rx, ry, color, strength=1.0):
    """Soft elliptical glow drawn additively onto an RGBA layer (pixel coords)."""
    w, h = layer.size
    x0, x1 = max(0, int(cx - rx)), min(w, int(cx + rx))
    y0, y1 = max(0, int(cy - ry)), min(h, int(cy + ry))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2
    a = np.clip(1 - d, 0, 1) ** 2 * strength
    patch = np.zeros((y1 - y0, x1 - x0, 4), dtype=np.float32)
    patch[..., 0], patch[..., 1], patch[..., 2] = color
    patch[..., 3] = a * 255
    base = np.asarray(layer, dtype=np.float32)
    reg = base[y0:y1, x0:x1]
    pa = patch[..., 3:4] / 255.0
    reg[..., :3] = reg[..., :3] * (1 - pa) + patch[..., :3] * pa
    reg[..., 3:4] = np.clip(reg[..., 3:4] + patch[..., 3:4], 0, 255)
    base[y0:y1, x0:x1] = reg
    layer.paste(Image.fromarray(np.clip(base, 0, 255).astype(np.uint8), "RGBA"))


def procedural_dark(W: int, H: int) -> Image.Image:
    """Navy atmosphere: horizon glow on the right, perspective grid, rising exponential curve, particles."""
    bg = gradient((W, H), [(0.0, (5, 11, 24, 255)), (0.45, (7, 22, 40, 255)), (0.78, (12, 58, 72, 255)), (1.0, (10, 34, 52, 255))])
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    _radial_glow(glow, W * 0.84, H * 0.30, W * 0.34, H * 0.95, (255, 150, 54), 0.85)
    _radial_glow(glow, W * 0.86, H * 0.22, W * 0.10, H * 0.50, (255, 236, 190), 0.95)
    _radial_glow(glow, W * 0.62, H * 0.62, W * 0.35, H * 0.55, (30, 150, 170), 0.35)
    bg = Image.alpha_composite(bg, glow)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = np.random.default_rng(2027)
    # star/particle field
    for _ in range(int(W * H / 5200)):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        r = rng.uniform(0.6, 2.4) * S
        a = int(rng.uniform(30, 120))
        col = (255, 214, 150, a) if x > W * 0.45 else (170, 215, 240, a)
        d.ellipse((x - r, y - r, x + r, y + r), fill=col)
    # horizon grid (vertical + horizontal lines fading toward left)
    hz = int(H * 0.66)
    for i in range(64):
        t = (i / 63) ** 1.9
        gx = W * 0.50 + t * W * 0.56
        a = int(18 + 70 * t)
        d.line((gx, hz, gx, H), fill=(255, 190, 110, a), width=max(1, S // 2))
    for i in range(14):
        t = (i / 13) ** 1.6
        gy = hz + t * (H - hz)
        a = int(10 + 46 * t)
        d.line((W * 0.46, gy, W, gy), fill=(255, 190, 110, a), width=max(1, S // 2))
    # rising exponential curve to the top-right
    pts = []
    x0, x1 = W * 0.55, W * 0.94
    for i in range(121):
        t = i / 120
        x = x0 + (x1 - x0) * t
        y = H * 0.86 - (H * 0.62) * (math.exp(t * 3.6) - 1) / (math.exp(3.6) - 1)
        pts.append((x, y))
    for wdt, alpha in [(int(26 * S), 26), (int(14 * S), 60), (int(6 * S), 150), (int(3 * S), 255)]:
        d.line(pts, fill=(255, 170, 80, alpha), width=wdt, joint="curve")
    out = Image.alpha_composite(bg, layer.filter(ImageFilter.GaussianBlur(0.6 * S)))
    # crisp curve highlight on top
    top = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(top).line(pts, fill=(255, 226, 170, 235), width=int(2.4 * S), joint="curve")
    out = Image.alpha_composite(out, top.filter(ImageFilter.GaussianBlur(0.4 * S)))
    # vignette left for text
    overlay(out, [(0.0, (3, 7, 14, 150)), (0.42, (3, 7, 14, 70)), (0.60, (3, 7, 14, 0))], vertical=False)
    overlay(out, [(0.0, (3, 7, 14, 0)), (0.70, (3, 7, 14, 30)), (1.0, (3, 7, 14, 120))], vertical=True)
    return out


def procedural_cream(W: int, H: int) -> Image.Image:
    """Warm paper with dot grid, offset colour blocks and a bold orange bar (editorial look)."""
    rng = np.random.default_rng(7)
    base = np.clip(np.array(PAPER, dtype=np.float32).reshape(1, 1, 3) + rng.normal(0, 2.0, (H, W, 1)), 0, 255).astype(np.uint8)
    bg = Image.fromarray(base, "RGB").convert("RGBA")
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    step = int(58 * S / 2)
    for y in range(step, H, step):
        for x in range(step, W, step):
            r = 1.6 * S / 2
            d.ellipse((x - r, y - r, x + r, y + r), fill=(214, 203, 184, 255))
    # right-side sun / ring motif (kept lower-right so the headline area stays clean)
    cx, cy, R = W * 0.885, H * 0.64, min(W, H) * 0.24
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(255, 90, 45, 255))
    d.ellipse((cx - R * 0.62, cy - R * 0.62, cx + R * 0.62, cy + R * 0.62), fill=(255, 205, 72, 255))
    d.ellipse((cx - R * 0.26, cy - R * 0.26, cx + R * 0.26, cy + R * 0.26), fill=(244, 238, 225, 255))
    # ink block + stripe
    d.rectangle((W * 0.66, H * 0.76, W * 0.985, H * 0.985), fill=(22, 20, 18, 255))
    d.rectangle((W * 0.03, H * 0.955, W * 0.60, H * 0.962), fill=(255, 90, 45, 255))
    out = Image.alpha_composite(bg, layer)
    # soft left fade so text stays crisp over dots
    overlay(out, [(0.0, (246, 240, 228, 235)), (0.50, (246, 240, 228, 140)), (0.66, (246, 240, 228, 0))], vertical=False)
    return out


def image_bg(src: Image.Image, size, anchor, scrim: str) -> Image.Image:
    W, H = size
    base = cover_fit(src.convert("RGB"), (W, H), anchor).convert("RGBA")
    if scrim in ("left", "both"):
        overlay(base, [(0.0, (3, 7, 14, 150)), (0.40, (3, 7, 14, 80)), (0.58, (3, 7, 14, 0))], vertical=False)
        overlay(base, [(0.0, (2, 5, 11, 130)), (0.12, (2, 5, 11, 30)), (0.22, (2, 5, 11, 0))], vertical=False, box=(0, 0, int(W * 0.24), H))
    if scrim in ("bottom", "both"):
        overlay(base, [(0.0, (3, 7, 14, 0)), (0.60, (3, 7, 14, 35)), (1.0, (3, 7, 14, 150))], vertical=True, box=(0, int(H * 0.66), W, H))
    overlay(base, [(0.0, (3, 7, 14, 95)), (0.18, (3, 7, 14, 0))], vertical=True, box=(0, 0, W, int(H * 0.23)))
    return base


# --------------------------------------------------------------------------- cover layout
def _scaled_lines(text, max_w, kind, weight, start_px, min_px, tracking=0.0):
    """Shrink a single rich line until it fits max_w. Returns (base_font, hi_font)."""
    px = start_px
    while px > min_px:
        fb, fh = F(kind, px, weight), F(kind, px * 1.04, weight)
        if rich_width(_rich_parts(text), fb, fh, tracking) <= max_w:
            return fb, fh
        px -= 2
    return F(kind, min_px, weight), F(kind, min_px * 1.04, weight)


def build_cover(spec: dict, base_dir: Path) -> Image.Image:
    theme = spec.get("theme", "dark")
    size = spec.get("size")
    ratio = spec.get("ratio")
    if not size:
        if ratio == "1:1":
            size = [1080, 1080]
        elif ratio == "3:4":
            size = [1080, 1440]
        else:
            size = [2000, 851]
    W0, H0 = int(size[0]), int(size[1])
    W, H = W0 * S, H0 * S
    wide = W0 / H0 >= 1.55

    bg_name = spec.get("bg")
    bg_path = (base_dir / bg_name) if bg_name else None
    if bg_path and bg_path.exists():
        anchor = tuple(spec.get("bg_anchor", [0.5, 0.5]))
        base = image_bg(Image.open(bg_path), (W, H), anchor, spec.get("scrim", "left" if wide else "bottom"))
    elif theme == "cream":
        base = procedural_cream(W, H)
    else:
        base = procedural_dark(W, H)

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cream = theme == "cream"
    c_main = INK + (255,) if cream else IVORY + (255,)
    c_sub = (58, 52, 44, 255) if cream else IVORY + (245,)
    c_gold = ORANGE + (255,) if cream else GOLD + (255,)
    c_kick = INK + (255,) if cream else IVORY + (255,)
    c_kick_en = ORANGE_DEEP + (255,) if cream else GOLD + (255,)
    c_muted = (92, 84, 72, 255) if cream else MUTED + (235,)
    c_foot = (96, 88, 76, 235) if cream else (213, 222, 235, 150)
    c_glow = None if cream else (255, 154, 42, 110)
    shadow = not cream and bg_path is not None  # keep procedural dark crisp; real photos get text shadow

    # design units: wide scales with height (reference 1000), square/tall scales with width (reference 1080)
    k = (H0 / 1000.0) if wide else (W0 / 1080.0)
    X = round((116 if wide else 72) * k)

    kicker, kicker_en = spec.get("kicker", ""), spec.get("kicker_en", "")
    hero = str(spec.get("hero", ""))
    headline = spec.get("headline", []) or []
    sub = str(spec.get("sub", ""))
    quote = spec.get("quote") or {}
    quote_pre = str(spec.get("quote_pre", ""))
    footer = str(spec.get("footer", ""))
    badges = spec.get("badges", []) or []

    if wide:
        y_kick = 88 * k
        y_hero = 150 * k
        hero_px = 252 * k
        y_head = 396 * k
        head_px = 146 * k
        y_sub = 560 * k
        sub_px = 84 * k
        y_qpre = 730 * k
        qpre_px = 31 * k
        y_pill = 786 * k
        pill_h = 86 * k
        pill_en_px, pill_cn_px = 45 * k, 36 * k
        y_foot = H0 - 68 * k
        foot_px = 23 * k
        head_max_w = (W0 - X - 120 * k) if not badges else (W0 - X - 260 * k)
        head_gap = 16 * k
    else:
        top = 0.0 if H0 / W0 < 1.2 else 0.0
        y_kick = 64 * k
        y_hero = 104 * k
        hero_px = 208 * k
        y_head = 296 * k
        head_px = 106 * k
        y_sub = 408 * k
        sub_px = 60 * k
        y_qpre = 490 * k
        qpre_px = 28 * k
        y_pill = 532 * k
        pill_h = 70 * k
        pill_en_px, pill_cn_px = 37 * k, 31 * k
        y_foot = H0 - 56 * k
        foot_px = 22 * k
        head_max_w = W0 - X - 56 * k
        head_gap = 12 * k

    # kicker: gold/ink bar + text + hairline + latin tag
    if kicker or kicker_en:
        kf = F("sans", 35 * k, "Bold")
        d.rectangle((X * S, (y_kick + 5 * k) * S, (X + 7 * k) * S, (y_kick + 38 * k) * S), fill=c_kick_en)
        bx = X + 26 * k
        if kicker:
            b = draw_text(layer, bx, y_kick + 1 * k, kicker, kf, c_kick, tracking=2 * k)
            bx += b[2] + 26 * k
        if kicker_en:
            d.line(((bx * S), (y_kick + 22 * k) * S, (bx + 26 * k) * S, (y_kick + 22 * k) * S), fill=c_kick_en[:3] + (210,), width=max(2, int(2 * S * k)))
            draw_text(layer, bx + 42 * k, y_kick + 4 * k, kicker_en, F("sans", 28 * k, "Medium"), c_kick_en, tracking=5 * k)

    # hero (giant serif number / year)
    if hero:
        hf = F("serif", hero_px, "Black")
        while measure(hero, hf) > head_max_w and hero_px > 60 * k:
            hero_px -= 4 * k
            hf = F("serif", hero_px, "Black")
        draw_text(layer, X - 4 * k, y_hero, hero, hf, c_main, shadow=shadow)

    # headline lines (rich)
    yy = y_head
    for ln in headline[:2]:
        parts = _rich_parts(ln)
        px = head_px
        while px > 40 * k:
            fb, fh = F("sans", px, "Black"), F("sans", px * 1.04, "Black")
            if rich_width(parts, fb, fh) <= head_max_w:
                break
            px -= 3 * k
        draw_rich(layer, X, yy, ln, F("sans", px, "Black"), F("sans", px * 1.04, "Black"), c_main, c_gold,
                  shadow=shadow, glow=c_glow)
        yy += px * 1.16 + head_gap

    # sub line (flows below headline so 1- or 2-line headlines never collide)
    if sub:
        px = sub_px
        while measure(sub, F("sans", px, "Bold"), 3 * k) > head_max_w and px > 30 * k:
            px -= 2 * k
        sy = max(y_sub, yy + (8 if wide else 2) * k)
        draw_text(layer, X, sy, sub, F("sans", px, "Bold"), c_sub, tracking=3 * k, shadow=shadow)
        content_bottom = sy + px * 1.2
    else:
        content_bottom = yy

    # quote pre + pill (flows below sub)
    if quote and (quote.get("en") or quote.get("cn")):
        if quote_pre:
            qy = max(y_qpre, content_bottom + (40 if wide else 26) * k)
            draw_text(layer, X, qy, quote_pre, F("sans", qpre_px, "Medium"), c_muted, tracking=1 * k)
            d.rounded_rectangle(((X) * S, (qy + qpre_px * 1.75) * S, (X + 72 * k) * S, (qy + qpre_px * 1.75 + 3 * k) * S), radius=2 * S, fill=c_gold[:3] + (150,))
            py = qy + qpre_px * 1.75 + (22 if wide else 18) * k
        else:
            py = max(y_qpre, content_bottom + 24 * k) + 10 * k
        en, cn = str(quote.get("en", "")), str(quote.get("cn", ""))
        f_en, f_cn = F("latin", pill_en_px, "Black"), F("sans", pill_cn_px, "Medium")
        wen, wcn = measure(en, f_en), measure(cn, f_cn)
        pad_l, pad_r, mid = 26 * k, 30 * k, (18 * k if en and cn else 0)
        pill_w = pad_l + wen + mid + wcn + pad_r
        ph = pill_h
        if cream:
            d.rounded_rectangle((X * S, py * S, (X + pill_w) * S, (py + ph) * S), radius=18 * k * S, fill=(22, 20, 18, 255))
            en_fill, cn_fill, out_col = GOLD + (255,), IVORY + (255,), None
        else:
            d.rounded_rectangle((X * S, py * S, (X + pill_w) * S, (py + ph) * S), radius=17 * k * S, fill=(7, 13, 24, 196), outline=GOLD + (140,), width=max(2, int(2 * S * k * 0.5)))
            en_fill, cn_fill, out_col = GOLD + (255,), IVORY + (255,), None
        cx = X + pad_l
        if en:
            l, t, w, h = _metrics(en, f_en)
            draw_text(layer, cx, py + (ph - h / S) / 2, en, f_en, en_fill)
            cx += wen + mid
        if cn:
            l, t, w, h = _metrics(cn, f_cn)
            draw_text(layer, cx, py + (ph - h / S) / 2, cn, f_cn, cn_fill)

    # footer mark
    if footer:
        draw_text(layer, X - (4 * k if wide else 0), y_foot, footer, F("sans", foot_px, "Medium"), c_foot, tracking=3 * k)

    # badges
    for bd in badges[:5]:
        col = BADGE_COLORS.get(str(bd.get("color", "gold")), GOLD)
        big, cap = str(bd.get("big", "")), str(bd.get("text", ""))
        f_big = F("sans", 42 * k, "Black")
        f_cap = F("sans", 27 * k, "Medium")
        bw, cw = measure(big, f_big), measure(cap, f_cap)
        box_w = max(bw, cw) + 34 * k
        box_h = 94 * k
        sx, sy = float(bd.get("x", 0.8)) * W0, float(bd.get("y", 0.2)) * H0
        sx = min(sx, W0 - box_w - 12 * k)
        sy = min(sy, H0 - box_h - 12 * k)
        fill = (246, 240, 228, 245) if cream else (4, 9, 17, 184)
        outline = col + (150,) if not cream else INK + (60,)
        d.rounded_rectangle((sx * S, sy * S, (sx + box_w) * S, (sy + box_h) * S), radius=14 * k * S, fill=fill, outline=outline, width=max(2, int(2 * S * k * 0.5)))
        draw_text(layer, sx + 17 * k, sy + 12 * k, big, f_big, col + (255,) if not cream else (ORANGE_DEEP if col != CYAN else (15, 102, 106)) + (255,))
        draw_text(layer, sx + 17 * k, sy + 56 * k, cap, f_cap, c_main)

    out = Image.alpha_composite(base, layer).convert("RGB")
    return out.resize((W0, H0), Image.LANCZOS)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate WeChat covers from a JSON spec")
    ap.add_argument("--spec", required=True, help="covers spec JSON")
    ap.add_argument("--out", default=None, help="output folder (default: spec's 'out' or spec folder)")
    ap.add_argument("--only", default="", help="comma separated cover indexes (1-based) or file stems")
    args = ap.parse_args(argv)

    spec_path = Path(args.spec).resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8-sig"))
    base_dir = spec_path.parent
    out = Path(args.out).resolve() if args.out else (base_dir / spec.get("out", ".")).resolve()
    out.mkdir(parents=True, exist_ok=True)
    covers = spec.get("covers", [])
    if not covers:
        raise SystemExit("spec has no covers")
    only = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else None
    for i, c in enumerate(covers, 1):
        fname = c["file"]
        if only and str(i) not in only and Path(fname).stem not in only:
            continue
        img = build_cover(c, base_dir)
        target = out / fname
        if target.suffix.lower() in (".jpg", ".jpeg"):
            img.save(target, quality=92, subsampling=0, optimize=True, progressive=True)
        else:
            img.save(target, optimize=True)
        print("saved", fname, img.size, f"{target.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
