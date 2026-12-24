# -*- coding: utf-8 -*-
"""make_visuals.py — 封面与正文配图生成器（纯 Pillow 矢量排版，不用 AI 生图，数字永不画错）.

封面: 4 种模板 contrast / data / split / minimal，一次输出 2.35:1 (2000x851)、1:1 (1080x1080)、
      3:4 (1080x1440) 三种尺寸 + 200px 缩略可读性自检图。
配图: bar 对比条形图 | breakdown 分段拆解 | compare 前后对比卡 | flow 流程图 | cards 要点卡片 | poster 金句海报

用法:
  python make_visuals.py covers --spec covers.json
  python make_visuals.py figure --kind bar --spec fig.json --out images/fig1.png
  python make_visuals.py auto --md 文章.md --content content.json --out assets   # 从 markdown 自动产配图
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

S = 2  # supersample for crisp typography

PALETTES = {
    "tech": {
        "bg": "#07131F", "panel": "#102A3B", "panel2": "#163A50", "ink": "#F0F9FF", "body": "#B9D7E2",
        "muted": "#7FA1B2", "accent": "#42E8E0", "accent2": "#C9FF4E", "warn": "#FF6B57", "line": "#1F4358",
        "light_bg": "#F3F8FA", "light_card": "#FFFFFF", "light_ink": "#12202E", "light_body": "#3D5366",
    },
    "paper": {
        "bg": "#171614", "panel": "#262420", "panel2": "#35312B", "ink": "#FFF8EA", "body": "#E8DFCE",
        "muted": "#B4A995", "accent": "#FFCD48", "accent2": "#FF5A2D", "warn": "#FF5A2D", "line": "#3A362F",
        "light_bg": "#F7F1E4", "light_card": "#FFFDF8", "light_ink": "#1B1917", "light_body": "#4A4238",
    },
    "red": {
        "bg": "#1C1917", "panel": "#2A2422", "panel2": "#3A2A28", "ink": "#FFF7ED", "body": "#E7DDD5",
        "muted": "#B5A79E", "accent": "#EF4444", "accent2": "#FCA5A5", "warn": "#F97316", "line": "#433936",
        "light_bg": "#FEF2F2", "light_card": "#FFFFFF", "light_ink": "#18181B", "light_body": "#52525B",
    },
    "graphite": {
        "bg": "#18181B", "panel": "#27272A", "panel2": "#3F3F46", "ink": "#FAFAFA", "body": "#D4D4D8",
        "muted": "#A1A1AA", "accent": "#E4E4E7", "accent2": "#52525B", "warn": "#71717A", "line": "#3F3F46",
        "light_bg": "#F4F4F5", "light_card": "#FFFFFF", "light_ink": "#18181B", "light_body": "#52525B",
    },
}
PALETTES["olive"] = {**PALETTES["paper"], "accent": "#ED7B2F", "accent2": "#F5A463", "bg": "#1E1F23", "panel": "#2A2C31"}


def hex_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))


_FONT_CACHE = {}


def font_path(kind: str = "sans") -> str:
    env = os.environ.get("WX_SANS_FONT" if kind == "sans" else "WX_SERIF_FONT")
    cands = [env] if env else []
    if kind == "sans":
        cands += [
            r"C:\Windows\Fonts\NotoSansSC-VF.ttf",
            r"C:\Windows\Fonts\msyh.ttc",
            r"C:\Windows\Fonts\Dengb.ttf",
            r"D:\AlibabaPuHuiTi-3\AlibabaPuHuiTi-3-105-Heavy\AlibabaPuHuiTi-3-105-Heavy.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/System/Library/Fonts/PingFang.ttc",
        ]
    elif kind == "mono":
        cands += [r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\CascadiaMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"]
    else:
        cands += [
            r"C:\Windows\Fonts\NotoSerifSC-VF.ttf",
            r"C:\Windows\Fonts\simsun.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
            "/System/Library/Fonts/Songti.ttc",
        ]
    for c in cands:
        if c and Path(c).exists():
            return c
    raise FileNotFoundError("找不到中文字体，请设置环境变量 WX_SANS_FONT 指向中文字体 ttf")


def F(size: float, kind: str = "sans", weight: str = "Bold"):
    key = (kind, int(round(size * S)), weight)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    f = ImageFont.truetype(font_path(kind), max(8, int(round(size * S))))
    if weight:
        try:
            f.set_variation_by_name(weight)
        except Exception:
            pass
    _FONT_CACHE[key] = f
    return f


def tw(text: str, f) -> float:
    if not text:
        return 0
    l, _, r, _ = f.getbbox(text)
    return (r - l) / S


def wrap_lines(text: str, f, max_w: float) -> list[str]:
    out = []
    for para in str(text).split("\n"):
        cur = ""
        for ch in para:
            if cur and tw(cur + ch, f) > max_w:
                out.append(cur)
                cur = ch
            else:
                cur += ch
        out.append(cur)
    return out


class ScaledDraw:
    """Wraps PIL ImageDraw so ALL drawing coordinates are logical pixels (1x)."""
    def __init__(self, draw, s=S):
        self.d = draw
        self.s = s

    def text(self, xy, text, font=None, fill=None):
        self.d.text((int(xy[0] * self.s), int(xy[1] * self.s)), text, font=font, fill=fill)

    def line(self, xy, fill=None, width=1):
        pts = [(int(x * self.s), int(y * self.s)) for x, y in xy]
        self.d.line(pts, fill=fill, width=max(1, int(width * self.s)))

    def rectangle(self, box, fill=None, outline=None, width=1):
        b = [int(v * self.s) for v in box]
        self.d.rectangle(b, fill=fill, outline=outline, width=max(1, int(width * self.s)))

    def rounded_rectangle(self, box, radius=10, fill=None, outline=None, width=1):
        b = [int(v * self.s) for v in box]
        self.d.rounded_rectangle(b, radius=int(radius * self.s), fill=fill, outline=outline, width=max(1, int(width * self.s)))


def draw_text(draw, xy, text: str, f, color, tracking: float = 0):
    x, y = xy
    fill = hex_rgb(color) if isinstance(color, str) else color
    if tracking == 0:
        draw.text((int(x), int(y)), str(text), font=f, fill=fill)
        return
    for ch in str(text):
        draw.text((int(x), int(y)), ch, font=f, fill=fill)
        x += tw(ch, f) + tracking


def rrect(draw, box, r, fill, outline=None, width=1):
    draw.rounded_rectangle([float(v) for v in box], radius=r, fill=hex_rgb(fill) if isinstance(fill, str) else fill,
                           outline=hex_rgb(outline) if isinstance(outline, str) else outline, width=width)


def fit_font_size(text: str, max_w: float, start: int, minimum: int = 28, kind: str = "sans"):
    size = start
    while size > minimum:
        f = F(size, kind)
        if max(tw(ln, f) for ln in str(text).split("\n")) <= max_w:
            return size, f
        size -= 2
    return minimum, F(minimum, kind)


def save_canvas(im: Image.Image, path: Path, fmt="PNG"):
    path.parent.mkdir(parents=True, exist_ok=True)
    out = im.resize((im.width // S, im.height // S), Image.Resampling.LANCZOS)
    if fmt.upper() in ("JPG", "JPEG") or path.suffix.lower() in (".jpg", ".jpeg"):
        out = out.convert("RGB")
        out.save(path, "JPEG", quality=94, optimize=True, progressive=True)
    else:
        out.save(path, "PNG", optimize=True)
    return out


# ===========================================================================
# 封面（4 模板 × 3 尺寸独立构图）
# ===========================================================================
def make_cover_one(spec: dict, w: int, h: int, out_path: Path) -> Image.Image:
    pal = PALETTES.get(spec.get("palette", "tech"), PALETTES["tech"])
    template = spec.get("template", "contrast")  # contrast | data | split | minimal
    bg_hex = spec.get("bg_color", pal["bg"])
    dark_text = bg_hex.lower() in ("#f7f1e4", "#f3f8fa", "#fef2f2", "#f4f4f5", "#ffffff")
    ink = spec.get("ink_color") or ("#12202E" if dark_text else pal["ink"])
    body = spec.get("body_color") or ("#3D5366" if dark_text else pal["body"])
    panel = "#E6F2F5" if dark_text else pal["panel"]

    im = Image.new("RGB", (w * S, h * S), hex_rgb(bg_hex))
    draw = ScaledDraw(ImageDraw.Draw(im))
    kicker = spec.get("kicker", "科技观察")
    badge = spec.get("badge", "")
    hero = spec.get("hero", "")
    headline = spec.get("headline") or spec.get("title") or ""
    hl_line = spec.get("headline_hl") or ""
    sub = spec.get("sub", "")
    footer = spec.get("footer", "")
    stats = spec.get("stats", [])
    is_wide = w / h > 1.8
    is_square = 0.95 <= w / h <= 1.05
    mx = int(w * (0.055 if is_wide else 0.08))

    # subtle grid for tech feel
    grid_c = hex_rgb(pal["line"] if not dark_text else "#DCE8EE")
    for gx in range(0, w * S, 90 * S):
        draw.line([(gx / S, 0), (gx / S, h)], fill=grid_c, width=1)
    for gy in range(0, h * S, 90 * S):
        draw.line([(0, gy / S), (w, gy / S)], fill=grid_c, width=1)
    # redraw solid bg to mute grid, leaving border strip accent
    rrect(draw, [0, 0, w * S, 14 * S], 0, pal["accent"])

    def draw_kicker(x, y, maxw):
        f_k = F(24 if is_wide else 26)
        txt = kicker
        if badge:
            txt += "  ·  " + badge
        draw_text(draw, (x, y), txt, f_k, pal["accent"] if not dark_text else "#0E7C86", tracking=3)
        return y + 46

    if template == "contrast":
        left_w = int(w * (0.54 if is_wide else 0.84))
        y = draw_kicker(mx, int(h * (0.10 if is_wide else 0.08)), left_w)
        if hero:
            hf_size, hf = fit_font_size(hero, left_w, int(h * (0.24 if is_wide else 0.14)), 38, "sans")
            draw_text(draw, (mx - 4, y), hero, hf, pal["accent"] if not dark_text else "#0E7C86")
            y += int(hf_size * 1.25) + 12
        h_size = int(h * (0.10 if is_wide else 0.064))
        hl_lines = (headline.split("\n") if isinstance(headline, str) else list(headline))
        for ln in hl_lines:
            fs, hf = fit_font_size(ln, left_w, h_size, 26)
            draw_text(draw, (mx, y), ln, hf, ink)
            y += int(fs * 1.38)
        if hl_line:
            fs, hf = fit_font_size(hl_line, left_w - 20, h_size, 26)
            bw_txt = tw(hl_line, hf)
            rrect(draw, [mx, y, mx + bw_txt + 28, y + fs + 20], 10, pal["accent"])
            draw_text(draw, (mx + 14, y + 6), hl_line, hf, bg_hex if not dark_text else "#FFFFFF")
            y += int(fs * 1.45)
        if sub and y < h * 0.82:
            sf = F(24 if is_wide else 26)
            for ln in wrap_lines(sub, sf, left_w)[:2]:
                draw_text(draw, (mx, y + 6), ln, sf, body)
                y += 38
        if is_wide:
            px0, px1 = int(w * 0.62), int(w * 0.95)
            py0, py1 = int(h * 0.12), int(h * 0.86)
        else:
            px0, px1 = mx, w - mx
            py0 = min(max(int(y + 28), int(h * 0.50)), int(h * 0.58))
            py1 = int(h * 0.88)
        if py1 - py0 > 110:
            rrect(draw, [px0, py0, px1, py1], 24, panel)
            items = stats[:3] if stats else [(spec.get("stat1", "55 分钟"), spec.get("stat1_label", "原流程耗时")), (spec.get("stat2", "54.6 秒"), spec.get("stat2_label", "优化之后"))]
            n = len(items)
            cell_h = (py1 - py0 - 24) / n
            for i, item in enumerate(items):
                val, lab = item[0], item[1]
                yy = py0 + 16 + i * cell_h
                if i > 0:
                    draw.line([(px0 + 24, yy - 4), (px1 - 24, yy - 4)], fill=hex_rgb(pal["line"] if not dark_text else "#C8DCE4"), width=2)
                _, vf = fit_font_size(str(val), px1 - px0 - 48, int(min(44, cell_h * 0.38)), 20)
                draw_text(draw, (px0 + 26, yy), val, vf, (pal["accent2"] if not dark_text else pal["accent"]) if i == n - 1 else ink)
                draw_text(draw, (px0 + 28, yy + vf.size / S + 4), lab, F(19), body)
    elif template == "data":
        y = draw_kicker(mx, int(h * 0.08), w - 2 * mx)
        cards_h = int(h * 0.36 if is_wide else h * 0.30)
        cy = y + 16
        n = max(1, len(stats[:3])) if stats else 2
        cw = (w - 2 * mx - (n - 1) * 28) / n
        for i, it in enumerate((stats[:3] if stats else [("55 min", "优化前"), ("54.6 s", "优化后")])):
            x0 = mx + i * (cw + 28)
            hl = (i == n - 1)
            rrect(draw, [x0, cy, x0 + cw, cy + cards_h], 26, pal["accent"] if hl else panel)
            vf = F(int(cards_h * (0.42 if is_wide else 0.36)))
            v_str = it[0] if isinstance(it, (list, tuple)) else it.get("value", "")
            l_str = it[1] if isinstance(it, (list, tuple)) else it.get("label", "")
            draw_text(draw, (x0 + 28, cy + cards_h * 0.20), v_str, vf, bg_hex if hl and not dark_text else (pal["accent"] if not hl else ink))
            draw_text(draw, (x0 + 30, cy + cards_h * 0.68), l_str, F(24), bg_hex if hl and not dark_text else body)
        yy = cy + cards_h + int(h * 0.06)
        fs, hf = fit_font_size(headline, w - 2 * mx, int(h * 0.11), 26)
        draw_text(draw, (mx, yy), headline, hf, ink)
        if sub:
            draw_text(draw, (mx, yy + fs + 20), sub, F(24 if is_wide else 26), body)
    elif template == "split":
        band_h = int(h * 0.44)
        rrect(draw, [0, band_h, w * S, h * S], 0, panel if not dark_text else "#EAF3F6")
        y = draw_kicker(mx, int(h * 0.09), w - 2 * mx)
        _, hf = fit_font_size(headline, w - 2 * mx, int(h * (0.12 if is_wide else 0.085)), 30)
        draw_text(draw, (mx, y + 10), headline, hf, ink)
        if sub:
            draw_text(draw, (mx, band_h + 50), sub, F(28 if is_wide else 32), body)
        if hero:
            yb = band_h + (int(h * 0.20) if not is_wide else int(h * 0.16))
            _, bf = fit_font_size(hero, w - 2 * mx, int(h * (0.22 if is_wide else 0.14)), 48)
            draw_text(draw, (mx, yb), hero, bf, pal["accent"] if not dark_text else "#0E7C86")
    else:  # minimal
        y = draw_kicker(mx, int(h * 0.16), w - 2 * mx)
        _, hf = fit_font_size(headline, w - 2 * mx, int(h * (0.13 if is_wide else 0.09)), 32)
        lines = headline.split("\n")
        for ln in lines:
            draw_text(draw, (mx, y + 20), ln, hf, ink)
            y += int(hf.size / S * 1.3)
        draw.rectangle([mx, int(y + 14), mx + 90, int(y + 20)], fill=hex_rgb(pal["accent"]))
        if sub:
            draw_text(draw, (mx, y + 44), sub, F(28), body)
        if hero:
            draw_text(draw, (mx, int(h * 0.68)), hero, F(int(h * 0.13)), pal["accent"])

    if footer:
        draw_text(draw, (mx, h - 54 if is_wide else h - 62), footer, F(20), pal["muted"] if not dark_text else "#6B7F8C", tracking=1)
    return save_canvas(im, out_path, "JPG" if out_path.suffix.lower() in (".jpg", ".jpeg") else "PNG")


def make_cover_set(spec: dict, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    wide = spec.get("wide", spec)
    sq = spec.get("square", spec)
    tall = spec.get("tall")
    results = {}
    w_path = out_dir / wide.get("file", "封面-公众号-2.35x1.jpg")
    make_cover_one({**spec, **wide}, 2000, 851, w_path)
    results["wide"] = str(w_path)
    s_path = out_dir / sq.get("file", "封面-公众号-1x1.jpg")
    make_cover_one({**spec, **sq, "template": sq.get("template", spec.get("square_template", spec.get("template", "contrast")))}, 1080, 1080, s_path)
    results["square"] = str(s_path)
    t_path = out_dir / (tall.get("file") if tall else "封面-竖版-3x4.jpg")
    make_cover_one({**spec, **(tall or {}), "template": (tall or {}).get("template", spec.get("tall_template", spec.get("template", "contrast")))}, 1080, 1440, t_path)
    results["tall"] = str(t_path)
    # thumbnail readability check
    thumb = Image.open(w_path).resize((200, 85), Image.Resampling.LANCZOS)
    t_thumb_path = out_dir / "_work" / "cover_200px_check.png"
    t_thumb_path.parent.mkdir(parents=True, exist_ok=True)
    thumb.save(t_thumb_path)
    results["thumb_check"] = str(t_thumb_path)
    return results


# ===========================================================================
# 正文配图（6 种数据图表，1080 宽）
# ===========================================================================
def _header(draw, w, title, subtitle, pal, light=True):
    bg = pal["light_bg"] if light else pal["bg"]
    ink = pal["light_ink"] if light else pal["ink"]
    body = pal["light_body"] if light else pal["body"]
    if subtitle:
        draw_text(draw, (56, 34), subtitle, F(21), pal["accent"] if not light else "#0E7C86", tracking=2)
    y = 72 if subtitle else 38
    for ln in wrap_lines(title, F(36), w - 112)[:2]:
        draw_text(draw, (56, y), ln, F(36), ink)
        y += 50
    return y + 10, ink, body


def make_figure(kind: str, spec: dict, out_path: Path, palette: str = "tech") -> Path:
    pal = PALETTES.get(palette, PALETTES["tech"])
    light = spec.get("light", True)
    W = 1080
    bg = pal["light_bg"] if light else pal["bg"]

    if kind == "bar":
        title = spec.get("title", "")
        sub = spec.get("subtitle", "")
        rows = spec.get("items", [])
        unit = spec.get("unit", "")
        h = max(420, 240 + len(rows) * 108)
        im = Image.new("RGB", (W * S, h * S), hex_rgb(bg))
        draw = ScaledDraw(ImageDraw.Draw(im))
        y, ink, body = _header(draw, W, title, sub, pal, light)
        max_v = max(float(r.get("value", 0)) for r in rows) or 1
        bar_max = W - 520
        for i, r in enumerate(rows):
            yy = y + 24 + i * 108
            draw_text(draw, (56, yy + 6), r.get("label", ""), F(24), ink)
            val = float(r.get("value", 0))
            bw = max(12, bar_max * val / max_v)
            color = r.get("color") or (pal["accent"] if r.get("highlight") else (pal["light_card"] if light else pal["panel"]))
            if not r.get("highlight"):
                color = "#B8CED6" if light else pal["panel2"]
            rrect(draw, [300, yy, 300 + bar_max, yy + 46], 12, "#E4EDF0" if light else pal["panel"])
            rrect(draw, [300, yy, 300 + bw, yy + 46], 12, color)
            vtext = r.get("display") or f"{r['value']:g}{unit}"
            draw_text(draw, (312 + bw + 10 if bw < bar_max - 80 else 300 + bw - tw(vtext, F(24)) - 14, yy + 6),
                      vtext, F(24), pal["accent"] if r.get("highlight") else ink)
        note = spec.get("note", "")
        if note:
            draw_text(draw, (56, h - 56), note, F(20), pal["light_body"] if light else pal["muted"])
        save_canvas(im, out_path)
        return out_path

    if kind == "breakdown":
        title = spec.get("title", "")
        segs = spec.get("segments", [])
        h = max(440, 250 + len(segs) * 100)
        im = Image.new("RGB", (W * S, h * S), hex_rgb(bg))
        draw = ScaledDraw(ImageDraw.Draw(im))
        y, ink, body = _header(draw, W, title, spec.get("subtitle", ""), pal, light)
        tot = sum(float(s.get("value", 0)) for s in segs) or 1
        bx, bw_tot, bh = 56, W - 112, 70
        cur = bx
        for i, s in enumerate(segs):
            seg_w = bw_tot * float(s.get("value", 0)) / tot
            col = s.get("color") or (pal["warn"] if i == 0 and len(segs) > 1 else pal["accent"])
            rrect(draw, [cur, y, cur + max(4, seg_w - 4), y + bh], 10, col)
            if seg_w > 130:
                draw_text(draw, (cur + 14, y + 18), f"{s.get('value')}{s.get('unit', '')}", F(26), "#07131F")
            cur += seg_w
        ly = y + bh + 40
        for i, s in enumerate(segs):
            yy = ly + i * 100
            col = s.get("color") or (pal["warn"] if i == 0 and len(segs) > 1 else pal["accent"])
            rrect(draw, [56, yy + 8, 76, yy + 28], 5, col)
            draw_text(draw, (94, yy), s.get("label", ""), F(26), ink)
            right_txt = s.get("note") or f"{s.get('value')}{s.get('unit', '')}（{float(s.get('value', 0)) / tot * 100:.1f}%）"
            rf = F(26)
            draw_text(draw, (W - 56 - tw(right_txt, rf), yy), right_txt, rf, col if i == 0 else ink)
        save_canvas(im, out_path)
        return out_path

    if kind == "compare":
        title = spec.get("title", "")
        be, af = spec.get("before", {}), spec.get("after", {})
        H = spec.get("height", 620)
        im = Image.new("RGB", (W * S, H * S), hex_rgb(bg))
        draw = ScaledDraw(ImageDraw.Draw(im))
        y, ink, body = _header(draw, W, title, spec.get("subtitle", ""), pal, light)
        card_h = H - (y - 56) - 56
        cw = (W - 112 - 90) / 2
        for idx, d in enumerate([be, af]):
            x0 = 56 + idx * (cw + 90)
            hl = idx == 1
            rrect(draw, [x0, y, x0 + cw, y + card_h], 28, pal["panel"] if hl else pal["light_card"])
            if not hl:
                draw.rounded_rectangle([x0, y, x0 + cw, y + card_h], radius=28, fill=None, outline=hex_rgb('#DCE7EE'), width=2)
            draw_text(draw, (x0 + 34, y + 32), d.get("title", "优化前" if idx == 0 else "优化后"), F(26), pal["body"] if hl else pal["light_body"])
            vf_size, vf = fit_font_size(d.get("value", ""), cw - 60, int(card_h * 0.26), 40)
            draw_text(draw, (x0 + 34, y + 90), d.get("value", ""), vf, pal["accent"] if hl else ink)
            ty = y + 100 + vf.size / S + 24
            for ln in wrap_lines(d.get("text", ""), F(23), cw - 68)[:4]:
                draw_text(draw, (x0 + 34, ty), ln, F(23), pal["body"] if hl else pal["light_body"])
                ty += 36
        if spec.get("delta"):
            df = F(34)
            dtxt = spec["delta"]
            rrect(draw, [W / 2 - tw(dtxt, df) / 2 - 26, y + card_h / 2 - 32, W / 2 + tw(dtxt, df) / 2 + 26, y + card_h / 2 + 32], 32, pal["accent"])
            draw_text(draw, (W / 2 - tw(dtxt, df) / 2, y + card_h / 2 - 22), dtxt, df, "#07131F")
        save_canvas(im, out_path)
        return out_path

    if kind == "flow":
        steps = spec.get("steps", [])
        title = spec.get("title", "")
        H = spec.get("height", 660 if len(steps) <= 4 else 920)
        im = Image.new("RGB", (W * S, H * S), hex_rgb(bg))
        draw = ScaledDraw(ImageDraw.Draw(im))
        y, ink, body = _header(draw, W, title, spec.get("subtitle", ""), pal, light)
        n = len(steps)
        card_h = min(120, (H - y - 80) / max(1, n) - 18)
        for i, st in enumerate(steps):
            t_st = st if isinstance(st, dict) else {"title": str(st).split("：")[0], "text": str(st).split("：", 1)[-1]}
            yy = y + 14 + i * (card_h + 18)
            rrect(draw, [56, yy, W - 56, yy + card_h], 20, pal["light_card"])
            rrect(draw, [76, yy + 20, 76 + 60, yy + 20 + 60], 30, pal["panel"])
            nf = F(26)
            nstr = f"{i + 1:02d}"
            draw_text(draw, (106 - tw(nstr, nf) / 2, yy + 32), nstr, nf, pal["accent"])
            draw_text(draw, (158, yy + 16), t_st.get("title", ""), F(26), ink)
            for ln in wrap_lines(t_st.get("text", ""), F(21), W - 240)[:2]:
                draw_text(draw, (158, yy + 54), ln, F(21), body)
        save_canvas(im, out_path)
        return out_path

    if kind == "cards":
        cards = spec.get("items", [])
        title = spec.get("title", "")
        cols = spec.get("cols", 2)
        rows_n = math.ceil(len(cards) / cols)
        H = 220 + rows_n * 190
        im = Image.new("RGB", (W * S, H * S), hex_rgb(bg))
        draw = ScaledDraw(ImageDraw.Draw(im))
        y, ink, body = _header(draw, W, title, spec.get("subtitle", ""), pal, light)
        cw = (W - 112 - (cols - 1) * 24) / cols
        for i, c in enumerate(cards):
            rr, cc = divmod(i, cols)
            x0 = 56 + cc * (cw + 24)
            yy = y + 12 + rr * 190
            rrect(draw, [x0, yy, x0 + cw, yy + 168], 20, pal["light_card"])
            draw.rectangle([x0, yy, x0 + 8, yy + 168], fill=hex_rgb(pal["accent"]))
            draw_text(draw, (x0 + 26, yy + 22), c.get("tag") or f"0{i + 1}", F(20), pal["accent"] if not light else "#0E7C86")
            _, tf = fit_font_size(c.get("title", ""), cw - 50, 26, 20)
            draw_text(draw, (x0 + 26, yy + 54), c.get("title", ""), tf, ink)
            ty = yy + 96
            for ln in wrap_lines(c.get("text", ""), F(20), cw - 50)[:2]:
                draw_text(draw, (x0 + 26, ty), ln, F(20), body)
                ty += 30
        save_canvas(im, out_path)
        return out_path

    # poster: vertical quote card
    H = 1440
    im = Image.new("RGB", (W * S, H * S), hex_rgb(pal["bg"]))
    draw = ScaledDraw(ImageDraw.Draw(im))
    draw.rectangle([0, 0, W, 16], fill=hex_rgb(pal["accent"]))
    draw_text(draw, (90, 140), spec.get("kicker", "一句话总结"), F(30), pal["accent"], tracking=4)
    q = spec.get("text") or spec.get("quote", "")
    qf = F(64 if len(q) < 40 else 54)
    y = 320
    for ln in wrap_lines(q, qf, W - 180)[:8]:
        draw_text(draw, (90, y), ln, qf, pal["ink"])
        y += 96
    draw.rectangle([90, y + 40, 210, y + 52], fill=hex_rgb(pal["accent"]))
    if spec.get("sub"):
        for ln in wrap_lines(spec["sub"], F(32), W - 180)[:3]:
            y += 70
            draw_text(draw, (90, y + 20), ln, F(32), pal["body"])
    draw_text(draw, (90, H - 150), spec.get("footer", ""), F(26), pal["muted"], tracking=2)
    save_canvas(im, out_path)
    return out_path


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("covers")
    c.add_argument("--spec", required=True)
    c.add_argument("--out", default=None)
    f = sub.add_parser("figure")
    f.add_argument("--kind", required=True, choices=["bar", "breakdown", "compare", "flow", "cards", "poster"])
    f.add_argument("--spec", required=True)
    f.add_argument("--out", required=True)
    f.add_argument("--palette", default="tech")
    args = ap.parse_args()
    if args.cmd == "covers":
        spec_p = Path(args.spec).resolve()
        spec = json.loads(spec_p.read_text(encoding="utf-8-sig"))
        out = Path(args.out).resolve() if args.out else spec_p.parent
        res = make_cover_set(spec, out)
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        spec = json.loads(Path(args.spec).read_text(encoding="utf-8-sig"))
        p = make_figure(args.kind, spec, Path(args.out).resolve(), spec.get("palette", args.palette))
        print(f"saved {p}")


if __name__ == "__main__":
    main()
