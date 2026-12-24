# -*- coding: utf-8 -*-
"""themes.py — v2.0 theme registry + WeChat-safe inline component renderer.

Rules (verified against WeChat paste + test_clipboard.js):
  * inline `style` only; no <style>, class, id, position, float, CSS vars, gradients
  * no display:flex / display:grid in fragment (WeChat strips them); columns use <table>
  * text nodes wrapped in <span leaf=""> so WeChat keeps styles on paste
  * solid hex/rgba backgrounds only (avoids darkmode-no-gradient)
"""
from __future__ import annotations

import html as html_lib
import re

SANS = "-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif"
SERIF = "'Noto Serif SC','Source Han Serif SC','Songti SC','STSong','SimSun',serif"
MONO = "Consolas,Menlo,Monaco,'Courier New',monospace"


def esc(s) -> str:
    return html_lib.escape(str(s), quote=False)


def attr(s) -> str:
    return html_lib.escape(str(s), quote=True)


def leaf(s: str, style: str = "") -> str:
    st = f' style="{attr(style)}"' if style else ""
    return f'<span leaf=""{st}>{s}</span>'


THEMES: dict[str, dict] = {
    "paper": {
        "id": "paper", "name": "编辑部米色", "scene": "深度长文、行业观察、方法论、观点解读（默认）",
        "paper": "#FFFDF8", "ink": "#1B1917", "body": "#2C2824", "muted": "#80766A",
        "accent": "#FF5A2D", "accent_dark": "#D8431B", "soft": "#FFF4DC", "soft_line": "#F3DFB4",
        "card": "#F7F1E4", "card_line": "#EADFBE", "dark": "#171614", "dark_text": "#FFF8EA",
        "dark_hl": "#FFCD48", "code_bg": "#1D1C1A", "code_text": "#E8E2D5", "code_key": "#FFCD48",
        "underline": "border-bottom:2px solid #FFB88C;font-weight:600;", "mark_bg": "#FFE9C7",
        "h2": "pill", "font_h": SERIF,
    },
    "tech": {
        "id": "tech", "name": "科技终端蓝", "scene": "AI 实测、代码踩坑、工具教程、跑分数据复盘",
        "paper": "#FFFFFF", "ink": "#0F1F30", "body": "#2C3E4E", "muted": "#6B7F8C",
        "accent": "#0E7C86", "accent_dark": "#0B5D65", "soft": "#EEF8F8", "soft_line": "#CBECEE",
        "card": "#F4F8FA", "card_line": "#DCE7EE", "dark": "#07131F", "dark_text": "#E6F6F8",
        "dark_hl": "#42E8E0", "code_bg": "#0B1B2B", "code_text": "#D5E7F2", "code_key": "#7AF0E4",
        "underline": "border-bottom:2px solid #42C9C4;font-weight:600;", "mark_bg": "#DDF7F4",
        "h2": "bar", "font_h": SANS, "accent2": "#C9FF4E", "coral": "#D94F3D",
    },
    "graphite": {
        "id": "graphite", "name": "石墨极简风", "scene": "科技评论、设计审美、高端品牌、冷静专业观点",
        "paper": "#FFFFFF", "ink": "#18181B", "body": "#3F3F46", "muted": "#71717A",
        "accent": "#52525B", "accent_dark": "#27272A", "soft": "#F4F4F5", "soft_line": "#E4E4E7",
        "card": "#FAFAFA", "card_line": "#E4E4E7", "dark": "#18181B", "dark_text": "#FAFAFA",
        "dark_hl": "#E4E4E7", "code_bg": "#18181B", "code_text": "#E4E4E7", "code_key": "#FAFAFA",
        "underline": "border-bottom:2px solid #52525B;font-weight:600;", "mark_bg": "#E4E4E7",
        "h2": "line", "font_h": SANS,
    },
    "red": {
        "id": "red", "name": "正红评论风", "scene": "行业格局、涨价/降价反转、力量感观点、深度拆解",
        "paper": "#FFFFFF", "ink": "#18181B", "body": "#27272A", "muted": "#71717A",
        "accent": "#DC2626", "accent_dark": "#B91C1C", "soft": "#FEF2F2", "soft_line": "#FECACA",
        "card": "#FAFAFA", "card_line": "#E5E7EB", "dark": "#1C1917", "dark_text": "#FFF7ED",
        "dark_hl": "#FCA5A5", "code_bg": "#1C1917", "code_text": "#F5F5F4", "code_key": "#FCA5A5",
        "underline": "border-bottom:2px solid #DC2626;font-weight:600;", "mark_bg": "#FEE2E2",
        "h2": "num", "font_h": SERIF,
    },
    "olive": {
        "id": "olive", "name": "橄榄手记风", "scene": "内刊手记、案例复盘、踩坑记录、系统性说明",
        "paper": "#FDFCF9", "ink": "#1E1F23", "body": "#36383D", "muted": "#78746C",
        "accent": "#ED7B2F", "accent_dark": "#C95F16", "soft": "#FFF6EC", "soft_line": "#F5D7B8",
        "card": "#F5F3EC", "card_line": "#E5E0D3", "dark": "#1E1F23", "dark_text": "#FAF8F2",
        "dark_hl": "#F5A463", "code_bg": "#1E1F23", "code_text": "#EFECE4", "code_key": "#F5A463",
        "underline": "border-bottom:2px solid #ED7B2F;font-weight:600;", "mark_bg": "#FBE6CF",
        "h2": "journal", "font_h": SANS,
    },
}

ALIASES = {
    "editorial": "paper", "cream": "paper", "default": "paper", "编辑部米色": "paper",
    "tech-dark": "tech", "terminal": "tech", "科技终端蓝": "tech",
    "mono": "graphite", "石墨极简": "graphite",
    "crimson": "red", "红白": "red", "正红": "red",
    "journal": "olive", "橄榄手记": "olive",
}

THEME_SCENES = [
    ("tech", ["实测", "踩坑", "代码", "教程", "工具", "渲染", "GPU", "Agent", "跑分", "提速", "效率", "脚本"]),
    ("red", ["涨价", "降价", "反转", "格局", "冲突", "博弈", "大战", "厮杀", "暴跌", "暴涨", "供货"]),
    ("graphite", ["设计", "审美", "品牌", "评论", "苹果", "Apple", "高端"]),
    ("olive", ["复盘", "手记", "清单", "SOP", "流程", "总结", "盘点"]),
]


def resolve_theme(key: str | None) -> dict:
    if not key:
        return THEMES["paper"]
    key = str(key).strip()
    return THEMES.get(ALIASES.get(key, key), THEMES["paper"])


def recommend_theme(text: str) -> tuple[str, str]:
    best, best_score = "paper", 0
    for tid, kws in THEME_SCENES:
        sc = sum(text.count(k) for k in kws)
        if sc > best_score:
            best, best_score = tid, sc
    return best, f"按正文题材关键词匹配「{THEMES[best]['name']}」（{THEMES[best]['scene']}）"


TOKEN_RE = re.compile(r"(\*\*.+?\*\*|==.+?==|\+\+.+?\+\+|<u>.+?</u>|`[^`\n]+`)")
UNIT_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?\s?(?:%|倍|毫秒|ms|秒|分钟|小时|元|美元|GB|TB|帧|字|张|条|万|亿)(?:[／/]秒)?")


def _auto_underline(text: str) -> list[str]:
    out: list[str] = []
    for m in re.finditer(r"\*\*(.{3,16}?)\*\*", text):
        s = m.group(1)
        if re.search(r"[一-鿿]", s) and not s.startswith("坑"):
            out.append(s)
        if len(out) >= 2:
            return out[:2]
    for m in UNIT_RE.finditer(text):
        s = m.group(0).strip()
        if s not in out:
            out.append(s)
        if len(out) >= 2:
            break
    return out[:2]


def inline_html(s: str, t: dict, ctx: str = "p", auto_u: bool = True) -> str:
    strong_style = f"font-weight:700;color:{t['accent_dark']};"
    if ctx in ("dark", "h2"):
        strong_style = f"font-weight:700;color:{t['dark_hl']};"
    raw = str(s)
    u_set = _auto_underline(raw) if (auto_u and ctx in ("p", "lead") and not any(k in raw for k in ("==", "<u>", "++"))) else []
    out: list[str] = []
    for part in TOKEN_RE.split(raw):
        if not part:
            continue
        if part.startswith("**") and part.endswith("**"):
            inner = part[2:-2]
            st = strong_style + (t["underline"] if inner in u_set else "")
            out.append(f'<strong style="{st}">{leaf(esc(inner))}</strong>')
        elif part.startswith("==") and part.endswith("=="):
            out.append(leaf(esc(part[2:-2]), f"background-color:{t['mark_bg']};padding:0 3px;border-radius:3px;font-weight:600;color:{t['ink']};"))
        elif part.startswith("++") and part.endswith("++"):
            out.append(leaf(esc(part[2:-2]), t["underline"]))
        elif part.startswith("<u>") and part.endswith("</u>"):
            out.append(leaf(esc(part[3:-4]), t["underline"]))
        elif part.startswith("`") and part.endswith("`"):
            bg = t["code_bg"] if ctx == "dark" else (t["soft"] if t["id"] != "tech" else "#E8F3F5")
            fg = t["dark_hl"] if ctx == "dark" else t["accent_dark"]
            out.append(leaf(esc(part[1:-1]), f"font-family:{MONO};font-size:14px;background-color:{bg};color:{fg};padding:2px 6px;border-radius:4px;"))
        else:
            rest = part
            if u_set:
                for ph in [p for p in u_set if UNIT_RE.fullmatch(p)]:
                    if ph in rest:
                        head, tail = rest.split(ph, 1)
                        if head:
                            out.append(leaf(esc(head)))
                        out.append(leaf(esc(ph), t["underline"]))
                        rest = tail
            if rest:
                out.append(leaf(esc(rest)))
    return "".join(out)


def p_st(t: dict, size: str = "16px", color: str | None = None, mb: str = "22px", bold: str = "400") -> str:
    return (f"margin:0 0 {mb};font-family:{SANS};font-size:{size};line-height:1.95;"
            f"letter-spacing:0.3px;color:{color or t['body']};font-weight:{bold};text-align:justify;")


def plain_text(s: str) -> str:
    for k in ("**", "==", "++", "`"):
        s = str(s).replace(k, "")
    return s.replace("<u>", "").replace("</u>", "").replace("\n", " ").strip()


def render_h2_wx(b: dict, t: dict) -> str:
    num, title, en = b.get("num", ""), esc(b["title"]), esc(b.get("en", ""))
    mode = t["h2"]
    if mode == "pill":
        chip = (f"display:inline-block;margin-right:10px;padding:2px 9px;border-radius:6px;"
                f"background-color:{t['ink']};color:{t['dark_hl']};font-family:{SANS};font-size:13px;"
                f"line-height:1.6;font-weight:700;letter-spacing:1px;vertical-align:middle;")
        nh = f'<span leaf="" style="{chip}">{esc(num)}</span>' if num else ""
        return (f'<section style="margin:42px 0 18px;">'
                f'<p style="margin:0;font-family:{t["font_h"]};font-size:22px;line-height:1.5;font-weight:700;color:{t["ink"]};">'
                f'{nh}{leaf(title)}</p></section>')
    if mode == "bar":
        sub = f'<p style="margin:6px 0 0;font-family:{SANS};font-size:11px;letter-spacing:2px;color:{t["muted"]};">{leaf(en.upper())}</p>' if en else ""
        nh = f'<span leaf="" style="color:{t["accent"]};margin-right:8px;font-size:14px;letter-spacing:1px;">{esc(num)}</span>' if num else ""
        return (f'<section style="margin:38px 0 18px;padding:2px 0 2px 13px;border-left:4px solid {t["accent"]};">'
                f'<p style="margin:0;font-family:{SANS};font-size:20px;line-height:1.45;font-weight:700;color:{t["ink"]};">{nh}{leaf(title)}</p>{sub}</section>')
    if mode == "num":
        nh = f'<span leaf="" style="color:{t["accent"]};margin-right:10px;">{esc(num)}</span>' if num else ""
        return (f'<section style="margin:44px 0 20px;border-bottom:1px solid {t["card_line"]};padding-bottom:12px;">'
                f'<p style="margin:0;font-family:{SERIF};font-size:22px;line-height:1.45;font-weight:700;color:{t["ink"]};">{nh}{leaf(title)}</p></section>')
    if mode == "journal":
        tag = f'<span leaf="" style="display:inline-block;background-color:{t["accent"]};color:#FFFFFF;font-size:11px;font-weight:700;padding:2px 8px;border-radius:3px;margin-right:10px;vertical-align:middle;letter-spacing:1px;">{esc(num)}</span>' if num else ""
        return (f'<section style="margin:40px 0 16px;background-color:{t["card"]};padding:12px 16px;border-left:4px solid {t["accent"]};border-radius:0 8px 8px 0;">'
                f'<p style="margin:0;font-family:{SANS};font-size:19px;line-height:1.5;font-weight:700;color:{t["ink"]};">{tag}{leaf(title)}</p></section>')
    nh = f'<span leaf="" style="display:block;font-family:{SANS};font-size:12px;color:{t["muted"]};letter-spacing:2px;margin-bottom:4px;">{esc(num)}</span>' if num else ""
    return (f'<section style="margin:46px 0 20px;">'
            f'<p style="margin:0;font-family:{SANS};font-size:21px;line-height:1.45;font-weight:700;color:{t["ink"]};">{nh}{leaf(title)}</p>'
            f'<p style="margin:10px 0 0;line-height:1px;">{leaf("　", f"display:inline-block;width:32px;height:3px;background-color:{t["ink"]};font-size:0;")}</p></section>')


def render_block_wx(b: dict, t: dict, img_src, dims: dict, auto_u: bool = True, h2_list: list | None = None) -> str:
    kind = b.get("type")
    if kind == "p":
        return f'<p style="{p_st(t)}">{inline_html(b["text"], t, "p", auto_u)}</p>'
    if kind == "lead":
        return f'<p style="{p_st(t, "17px", t["ink"], "22px", "600")}">{inline_html(b["text"], t, "p", auto_u)}</p>'
    if kind == "h2":
        return render_h2_wx(b, t)
    if kind == "h3":
        chip = (f"display:inline-block;padding:3px 10px;background-color:{t['soft']};color:{t['accent_dark']};"
                f"font-family:{SANS};font-size:15px;font-weight:700;border-radius:6px;border:1px solid {t['soft_line']};")
        return f'<p style="margin:28px 0 12px;line-height:1.5;">{leaf(inline_html(b["text"], t, "h2", False), chip)}</p>'
    if kind == "toc":
        items = b.get("items") or [x.get("title", "") for x in (h2_list or [])][:3]
        rows = "".join(
            f'<p style="margin:0 0 8px;font-family:{SANS};font-size:14px;line-height:1.7;color:{t["body"]};">'
            f'<span leaf="" style="font-weight:700;color:{t["accent"]};margin-right:10px;">{i:02d}</span>{inline_html(it, t, "p", False)}</p>'
            for i, it in enumerate(items, 1)
        )
        return (f'<section style="margin:0 0 28px;padding:18px 20px 12px;background-color:{t["card"]};border-top:3px solid {t["ink"]};border-radius:8px;">'
                f'<p style="margin:0 0 12px;font-size:12px;font-weight:700;letter-spacing:2px;color:{t["muted"]};">{leaf(esc(b.get("label", "本文看点")))}</p>'
                f'{rows}</section>')
    if kind == "quote":
        cite = (f'<p style="margin:14px 0 0;font-family:{SANS};font-size:12px;line-height:1.6;color:{t["dark_hl"]};">'
                f'{leaf("—— " + plain_text(b["source"]))}</p>') if b.get("source") else ""
        body = "<br>".join(inline_html(ln, t, "dark", False) for ln in str(b["text"]).split("\n"))
        return (f'<section style="margin:28px 0;padding:24px 22px 20px;background-color:{t["dark"]};'
                f'border-left:4px solid {t["accent"]};border-radius:8px;">'
                f'<p style="margin:0;font-family:{t["font_h"]};font-size:19px;line-height:1.75;font-weight:700;color:{t["dark_text"]};">{body}</p>{cite}</section>')
    if kind == "key":
        return (
            f'<section style="margin:28px 0;padding:18px 20px;background-color:{t["soft"]};'
            f'border:1px solid {t["soft_line"]};border-left:4px solid {t["accent"]};border-radius:8px;">'
            f'<p style="margin:0 0 10px;line-height:1.4;">{leaf(esc(b.get("label", "划重点")), f"display:inline-block;padding:2px 9px;border-radius:4px;background-color:{t["accent_dark"]};color:#FFFFFF;font-size:11px;font-weight:700;letter-spacing:2px;")}</p>'
            f'<p style="{p_st(t, "15px", t["ink"], "0px", "600")}">{inline_html(b["text"], t, "p", False)}</p></section>'
        )
    if kind == "note":
        tone = b.get("tone", "info")
        color = (t.get("coral") or t["accent_dark"]) if tone == "warn" else t["accent_dark"]
        bg = "#FFF7ED" if tone == "warn" else (t["card"] if tone == "cool" else t["soft"])
        line = "#FED7AA" if tone == "warn" else t["card_line"]
        label = esc(b.get("label") or b.get("title") or ("泼冷水" if tone == "cool" else "提示"))
        return (
            f'<section style="margin:24px 0;padding:16px 18px;background-color:{bg};border:1px solid {line};border-radius:10px;">'
            f'<p style="margin:0 0 8px;font-family:{SANS};font-size:14px;font-weight:700;color:{color};">{leaf("▍" + label)}</p>'
            f'<p style="{p_st(t, "15px", t["body"], "0px")}">{inline_html(b["text"], t, "p", False)}</p></section>'
        )
    if kind == "pitfall":
        num = str(b.get("num", "!"))
        badge = (f'display:inline-block;min-width:24px;height:24px;line-height:24px;text-align:center;border-radius:50%;'
                 f'background-color:{t["dark"]};color:{t["dark_hl"]};font-size:12px;font-weight:700;margin-right:10px;padding:0 4px;')
        fix_html = ""
        if b.get("fix"):
            fix_html = (f'<section style="margin:12px 0 0;padding:10px 12px;background-color:{t["soft"]};border-radius:6px;">'
                        f'<p style="{p_st(t, "14px", t["body"], "0px")}"><span leaf="" style="font-weight:700;color:{t["accent_dark"]};">怎么绕开：</span>{inline_html(b["fix"], t, "p", False)}</p></section>')
        body_txt = b.get("body") or b.get("text") or ""
        return (
            f'<section style="margin:16px 0;padding:18px;background-color:{t["paper"]};border:1px solid {t["card_line"]};border-radius:12px;">'
            f'<p style="margin:0 0 10px;font-family:{SANS};font-size:16px;line-height:1.5;color:{t["ink"]};font-weight:700;">'
            f'{leaf(num, badge)}{leaf(esc(b.get("title", "踩坑提醒")))}</p>'
            f'<p style="{p_st(t, "15px", t["body"], "0px")}">{inline_html(body_txt, t, "p", False)}</p>{fix_html}</section>'
        )
    if kind == "code":
        raw_lines = b.get("lines") or str(b.get("text", "")).split("\n")
        def _fmt_code_line(ln: str) -> str:
            stripped = ln.lstrip(" ")
            indent = "&nbsp;" * (len(ln) - len(stripped))
            body = esc(" ".join(stripped.split())) if stripped else ""
            inner = indent + body if body else "&nbsp;"
            return (f'<p style="margin:0;font-family:{MONO};font-size:12.5px;line-height:1.75;color:{t["code_text"]};text-align:left;word-break:normal;overflow-wrap:break-word;">'
                    f'<span leaf="" style="font-family:{MONO};font-size:12.5px;color:{t["code_text"]};word-break:normal;overflow-wrap:break-word;">{inner}</span></p>')
        lines_html = "".join(_fmt_code_line(ln) for ln in raw_lines)
        label_html = (f'<p style="margin:0 0 10px;font-family:{MONO};font-size:11px;color:{t["dark_hl"]};letter-spacing:1px;">'
                      f'{leaf(esc(b["label"]))}</p>') if b.get("label") else ""
        return (f'<section style="margin:24px 0;padding:16px 18px;background-color:{t["code_bg"]};border-left:4px solid {t["accent"]};border-radius:8px;">'
                f'{label_html}{lines_html}</section>')
    if kind == "stats":
        items = b.get("items", [])[:4]
        cols = max(1, len(items))
        cells = []
        for idx, it in enumerate(items):
            val, lab, sub, hl = (it.get("value", ""), it.get("label", ""), it.get("sub", ""), it.get("highlight", False)) if isinstance(it, dict) else (it[0], it[1], it[2] if len(it) > 2 else "", False)
            hl = hl or (idx == len(items) - 1 and b.get("highlight_last", True))
            bg = t["dark"] if hl else t["card"]
            fg_val = t["dark_hl"] if hl else t["ink"]
            fg_lab = t["dark_text"] if hl else t["muted"]
            sub_html = f'<p style="margin:6px 0 0;font-size:11px;color:{fg_lab};">{leaf(esc(sub))}</p>' if sub else ""
            cells.append(
                f'<td style="width:{100 // cols}%;padding:5px;vertical-align:top;">'
                f'<section style="padding:16px 8px;background-color:{bg};border-radius:10px;text-align:center;">'
                f'<p style="margin:0;font-size:23px;font-weight:700;color:{fg_val};line-height:1.25;">{leaf(esc(val))}</p>'
                f'<p style="margin:8px 0 0;font-size:12px;color:{fg_lab};line-height:1.5;">{leaf(esc(lab))}</p>{sub_html}</section></td>'
            )
        return (f'<section style="margin:24px 0;"><table style="width:100%;border-collapse:collapse;margin:0;" cellpadding="0" cellspacing="0"><tr style="margin:0;">'
                f'{"".join(cells)}</tr></table></section>')
    if kind == "compare":
        be, af = b.get("before", {}), b.get("after", {})
        def col(d, is_after):
            bg = t["dark"] if is_after else t["card"]
            vc = t["dark_hl"] if is_after else t["ink"]
            lc = t["dark_text"] if is_after else t["muted"]
            txt = inline_html(d.get("text", ""), t, "dark" if is_after else "p", False) if d.get("text") else ""
            return (f'<td style="width:46%;vertical-align:top;">'
                    f'<section style="padding:18px 12px;background-color:{bg};border-radius:12px;text-align:center;">'
                    f'<p style="margin:0 0 8px;font-size:12px;font-weight:700;color:{lc};letter-spacing:1px;">{leaf(esc(d.get("title", "")))}</p>'
                    f'<p style="margin:0;font-size:26px;font-weight:700;color:{vc};line-height:1.2;">{leaf(esc(d.get("value", "")))}</p>'
                    + (f'<p style="margin:10px 0 0;font-size:13px;line-height:1.6;color:{lc};">{txt}</p>' if txt else "")
                    + '</section></td>')
        return (f'<section style="margin:24px 0;"><table style="width:100%;border-collapse:collapse;margin:0;table-layout:fixed;" cellpadding="0" cellspacing="0"><tr style="margin:0;">'
                f'{col(be, False)}<td style="width:8%;text-align:center;color:{t["accent"]};font-weight:700;font-size:20px;">{leaf("→")}</td>{col(af, True)}'
                f'</tr></table></section>')
    if kind == "table":
        headers, rows = b.get("headers", []), b.get("rows", [])
        head_cells = "".join(
            f'<th style="padding:10px 8px;background-color:{t["dark"]};color:{t["dark_text"]};font-family:{SANS};font-size:13px;font-weight:700;text-align:left;">{leaf(esc(h))}</th>'
            for h in headers
        )
        tr_html = []
        for r_i, row in enumerate(rows):
            bg = t["card"] if r_i % 2 == 1 else t["paper"]
            tds = "".join(
                f'<td style="padding:10px 8px;background-color:{bg};color:{t["body"]};font-family:{SANS};font-size:13px;line-height:1.65;text-align:left;border-bottom:1px solid {t["card_line"]};">'
                f'{inline_html(str(c), t, "p", False)}</td>' for c in row
            )
            tr_html.append('<tr style="margin:0;">' + tds + '</tr>')
        return (f'<section style="margin:24px 0;overflow-x:auto;">'
                f'<table style="width:100%;border-collapse:collapse;margin:0;"><thead><tr style="margin:0;">{head_cells}</tr></thead><tbody>{"".join(tr_html)}</tbody></table></section>')
    if kind == "bullets":
        items = "".join(
            f'<p style="margin:0 0 10px;padding-left:1.4em;text-indent:-1.4em;font-family:{SANS};font-size:16px;'
            f'line-height:1.9;color:{t["body"]};text-align:justify;">'
            f'<span leaf="" style="color:{t["accent"]};font-weight:700;font-size:12px;">●</span> {inline_html(x, t, "p", False)}</p>'
            for x in b.get("items", [])
        )
        return f'<section style="margin:0 0 22px;">{items}</section>'
    if kind == "steps":
        cards = []
        for i, x in enumerate(b.get("items", []), 1):
            badge = (f"display:inline-block;width:30px;height:30px;line-height:30px;text-align:center;border-radius:50%;"
                     f"background-color:{t['ink']};color:{t['dark_hl']};font-size:13px;font-weight:700;")
            cards.append(
                f'<section style="margin:0 0 12px;padding:16px 18px;background-color:{t["card"]};border:1px solid {t["card_line"]};border-radius:12px;">'
                f'<p style="margin:0 0 8px;line-height:1.3;">{leaf(f"{i:02d}", badge)}</p>'
                f'<p style="{p_st(t, "15px", t["ink"], "0px", "600")}">{inline_html(x, t, "p", False)}</p></section>'
            )
        return f'<section style="margin:4px 0 24px;">{"".join(cards)}</section>'
    if kind == "figure":
        src, cap, style = b["src"], b.get("caption", ""), b.get("style", "art")
        alt = b.get("alt") or plain_text(cap)
        w = dims.get(src, (1080, 0))[0]
        if style == "poster":
            img_style = "display:block;width:78%;height:auto;margin:0 auto;border-radius:14px;"
            wrap = "margin:28px 0 24px;text-align:center;"
        elif style == "shot":
            width = "86%" if w < 700 else "100%"
            img_style = f"display:block;width:{width};height:auto;margin:0 auto;border-radius:10px;border:1px solid {t['card_line']};"
            wrap = "margin:24px 0;text-align:center;"
        else:
            img_style = f"display:block;width:100%;height:auto;margin:0 auto;border-radius:10px;border:1px solid {t['card_line']};"
            wrap = "margin:24px 0;text-align:center;"
        cap_html = (f'<p style="margin:10px 0 0;font-family:{SANS};font-size:12px;line-height:1.7;color:{t["muted"]};text-align:center;">'
                    f'{leaf(esc(cap))}</p>') if cap else ""
        return f'<section style="{wrap}"><img src="{img_src(src)}" alt="{attr(alt)}" style="{img_style}">{cap_html}</section>'
    if kind == "cta":
        text = b.get("text") or b.get("question") or "欢迎评论区聊聊你的看法。"
        who = b.get("author") or ""
        who_html = f'<span leaf="" style="font-weight:700;color:{t["ink"]};">{esc("我是 " + who + "。")}</span>' if who else ""
        bio_html = (f'<p style="margin:0 0 12px;font-size:13px;line-height:1.7;color:{t["muted"]};text-align:center;">{leaf(esc(b["bio"]))}</p>') if b.get("bio") else ""
        return (
            f'<section style="margin:30px 0 20px;padding:22px 20px;background-color:{t["card"]};border-top:2px solid {t["ink"]};border-radius:12px;">'
            f'<p style="{p_st(t, "15px", t["body"], "12px", "400", )}">{who_html}{inline_html(text, t, "p", False)}</p>'
            f'{bio_html}'
            f'<p style="margin:0;text-align:center;font-size:12px;letter-spacing:3px;color:{t["muted"]};">{leaf("点赞 · 在看 · 转发")}</p></section>'
        )
    if kind == "divider":
        return f'<section style="margin:30px 0;text-align:center;"><p style="margin:0;font-size:13px;letter-spacing:8px;color:{t["muted"]};">{leaf("· · ·")}</p></section>'
    if kind == "end":
        return f'<p style="margin:34px 0 6px;text-align:center;font-size:12px;line-height:1.8;letter-spacing:4px;color:{t["muted"]};">{leaf("· 全 文 完 ·")}</p>'
    raise ValueError(f"unknown block type: {kind!r}")


def render_fragment_wx(content: dict, t: dict, img_src, dims: dict) -> str:
    auto_u = content.get("auto_underline", True)
    h2_list = [b for b in content.get("blocks", []) if b.get("type") == "h2"]
    parts = [f'<section style="font-family:{SANS};font-size:16px;line-height:1.9;letter-spacing:0.3px;color:{t["body"]};word-break:break-word;">']
    if content.get("kicker"):
        parts.append(
            f'<p style="margin:0 0 14px;font-family:{SANS};font-size:12px;line-height:1.6;font-weight:700;'
            f'letter-spacing:2.5px;color:{t["accent_dark"]};">{leaf("▍" + content["kicker"])}</p>'
        )
    if content.get("show_digest", True) and content.get("summary"):
        parts.append(
            f'<section style="margin:0 0 26px;padding:16px 18px;background-color:{t["card"]};'
            f'border:1px solid {t["card_line"]};border-radius:12px;">'
            f'<p style="margin:0 0 8px;line-height:1.4;">{leaf(esc(content.get("digest_label", "导读")), f"display:inline-block;padding:2px 8px;border-radius:4px;background-color:{t["ink"]};color:{t["dark_hl"]};font-size:11px;font-weight:700;letter-spacing:2px;")}</p>'
            f'<p style="{p_st(t, "15px", t["body"], "0px")}">{inline_html(content["summary"], t, "p", False)}</p></section>'
        )
    for b in content.get("blocks", []):
        parts.append(render_block_wx(b, t, img_src, dims, auto_u, h2_list))
    sources = content.get("sources", [])
    if sources:
        src_items = "".join(
            f'<p style="margin:0 0 8px;font-family:{SANS};font-size:12px;line-height:1.8;color:{t["muted"]};text-align:left;overflow-wrap:break-word;">{leaf(esc(s))}</p>'
            for s in sources
        )
        parts.append(
            f'<section style="margin:26px 0 10px;padding:18px 18px 10px;background-color:{t["card"]};border:1px solid {t["card_line"]};border-radius:12px;">'
            f'<p style="margin:0 0 8px;font-family:{SANS};font-size:13px;line-height:1.6;font-weight:700;color:{t["body"]};">{leaf("▍" + content.get("sources_title", "参考资料与说明"))}</p>{src_items}</section>'
        )
    has_cta = any(b.get("type") == "cta" for b in content.get("blocks", []))
    if content.get("share_line") and not has_cta:
        parts.append(f'<p style="margin:26px 0 6px;text-align:center;font-size:12px;line-height:1.6;letter-spacing:3px;color:{t["muted"]};">{leaf(esc(content["share_line"]))}</p>')
    sign = f'{content.get("author", "")} · {content.get("date", "")}'.strip(" ·")
    if sign:
        parts.append(f'<p style="margin:0 0 8px;text-align:center;font-size:11px;line-height:1.6;letter-spacing:1px;color:{t["muted"]};">{leaf(esc(sign))}</p>')
    parts.append("</section>")
    return "\n".join(parts)
