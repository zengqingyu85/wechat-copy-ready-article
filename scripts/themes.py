# -*- coding: utf-8 -*-
"""themes.py — v2.1 theme registry with 5 genuinely distinct layout languages."""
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
        "id": "paper", "name": "编辑部米色", "scene": "深度长文、行业观察、观点解读（杂志特稿衬线风）",
        "paper": "#FFFDF8", "ink": "#2B241B", "body": "#3F382E", "muted": "#8A7D6B",
        "accent": "#B86B2B", "accent_dark": "#8F4F1A", "soft": "#F6EFE2", "soft_line": "#E4D6BE",
        "card": "#F6EFE2", "card_line": "#E4D6BE", "dark": "#2B241B", "dark_text": "#FAF4E8",
        "dark_hl": "#F0C987", "code_bg": "#2B241B", "code_text": "#EDE3D2", "code_key": "#F0C987",
        "underline": "border-bottom:2px solid #E8B878;font-weight:600;", "mark_bg": "#F7E3B5",
        "h2": "magazine", "font_h": SERIF,
    },
    "tech": {
        "id": "tech", "name": "科技终端蓝", "scene": "AI 实测、代码踩坑、工具教程、跑分复盘（极客终端风）",
        "paper": "#FFFFFF", "ink": "#0B1B2B", "body": "#263B4D", "muted": "#688496",
        "accent": "#00A8B5", "accent_dark": "#007C87", "soft": "#E9F8FA", "soft_line": "#BCEBF0",
        "card": "#F0F8FA", "card_line": "#CFE9ED", "dark": "#07131F", "dark_text": "#E2FBFD",
        "dark_hl": "#42E8E0", "code_bg": "#07131F", "code_text": "#D8F3F6", "code_key": "#42E8E0",
        "underline": "border-bottom:2px solid #42E8E0;font-weight:600;", "mark_bg": "#CFF7F9",
        "h2": "terminal", "font_h": SANS, "coral": "#E85545",
    },
    "graphite": {
        "id": "graphite", "name": "石墨极简风", "scene": "科技评论、设计审美、冷静观点（瑞士极简直角网格风）",
        "paper": "#FFFFFF", "ink": "#111111", "body": "#2B2B2B", "muted": "#767676",
        "accent": "#111111", "accent_dark": "#111111", "soft": "#F2F2F2", "soft_line": "#DCDCDC",
        "card": "#F6F6F6", "card_line": "#DDDDDD", "dark": "#111111", "dark_text": "#FFFFFF",
        "dark_hl": "#FFFFFF", "code_bg": "#161616", "code_text": "#EDEDED", "code_key": "#FFFFFF",
        "underline": "border-bottom:2px solid #111111;font-weight:700;", "mark_bg": "#E8E8E8",
        "h2": "swiss", "font_h": SANS,
    },
    "red": {
        "id": "red", "name": "正红评论风", "scene": "涨价/降价反转、行业博弈、力量感观点（报刊红评风）",
        "paper": "#FFFFFF", "ink": "#191919", "body": "#2A2A2A", "muted": "#7A7272",
        "accent": "#D92323", "accent_dark": "#B81414", "soft": "#FDF0F0", "soft_line": "#F6C5C5",
        "card": "#FDF5F5", "card_line": "#F1D3D3", "dark": "#9E1313", "dark_text": "#FFFFFF",
        "dark_hl": "#FFD6D6", "code_bg": "#1F1919", "code_text": "#F7ECEC", "code_key": "#FF8F8F",
        "underline": "border-bottom:2px solid #F3A3A3;font-weight:700;", "mark_bg": "#FBDADA",
        "h2": "broadsheet", "font_h": SERIF,
    },
    "olive": {
        "id": "olive", "name": "橄榄手记风", "scene": "内刊手记、案例复盘、踩坑清单（手账便签贴纸风）",
        "paper": "#FCFBF5", "ink": "#2D3326", "body": "#424A39", "muted": "#7B826E",
        "accent": "#6D8451", "accent_dark": "#4E6334", "soft": "#F3F1DC", "soft_line": "#DDE3C5",
        "card": "#F5F4E8", "card_line": "#E0E4CC", "dark": "#39472B", "dark_text": "#F9F8EE",
        "dark_hl": "#D8E8AE", "code_bg": "#2F3825", "code_text": "#EEF3E3", "code_key": "#D8E8AE",
        "underline": "border-bottom:2px solid #B9CC8F;font-weight:600;", "mark_bg": "#E6EEBF",
        "h2": "washi", "font_h": SANS,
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


STOPWORDS = {
    "这个", "一个", "我们", "你们", "他们", "大家", "自己", "什么", "为什么", "怎么", "怎样", "就是", "不是", "没有",
    "可以", "如果", "因为", "所以", "但是", "然后", "已经", "还是", "其实", "真的", "非常", "比较", "一下", "时候",
    "通过", "进行", "这种", "这些", "那些", "以及", "对于", "关于", "里面", "上面", "下面", "现在", "今天", "感觉",
}


def _plain_for_u(text: str) -> str:
    t = re.sub(r"`[^`\n]+`", " ", str(text))
    for k in ("**", "==", "++"):
        t = t.replace(k, "")
    return t.replace("<u>", "").replace("</u>", "")


def _auto_underline(text: str) -> list[str]:
    """Pick 1-3 keywords/numbers per paragraph to underline proactively."""
    out: list[str] = []

    def add(s: str):
        s = s.strip(" ，。、：；！？（）【】《》")
        if not s or s in out or s in STOPWORDS or len(s) > 16:
            return
        if len(out) < 3:
            out.append(s)

    for m in re.finditer(r"\*\*(.{2,16}?)\*\*", text):
        add(m.group(1))
        if len(out) >= 2:
            break
    for m in UNIT_RE.finditer(_plain_for_u(text)):
        add(m.group(0))
        if len(out) >= 2:
            break
    plain = _plain_for_u(text)
    if len(out) < 2 and len(plain.strip()) >= 8:
        segs = re.findall(r"[一-鿿]{2,6}", plain)
        for seg in segs:
            cleaned = re.sub(r"^(?:在|把|让|给|对|从|和|与|跟|的|了|是|有|做|用|看|说|里|这|那)", "", seg)
            cleaned = re.sub(r"(?:的|了|是|在|里|上|也|都|就|还|又|很|更|最)$", "", cleaned)
            if 2 <= len(cleaned) <= 6 and cleaned not in STOPWORDS and not cleaned.startswith("坑"):
                add(cleaned)
                break
        for m in re.finditer(r"\b[A-Za-z][A-Za-z0-9_+.-]{2,18}\b", plain):
            w = m.group(0)
            if w.lower() not in ("the", "and", "for", "with", "that", "this", "you", "are", "not", "can", "but", "all"):
                add(w)
                break
    return out[:3]


def inline_html(s: str, t: dict, ctx: str = "p", auto_u: bool = True) -> str:
    strong_style = f"font-weight:700;color:{t['accent_dark']};"
    if ctx == "dark":
        strong_style = f"font-weight:700;color:{t['dark_hl']};"
    raw = str(s)
    has_manual_u = any(k in raw for k in ("<u>", "++"))
    u_set = _auto_underline(raw) if (auto_u and ctx in ("p", "lead") and not has_manual_u) else []

    def _apply_u_plain(txt: str) -> str:
        if not txt:
            return ""
        if not u_set:
            return leaf(esc(txt))
        best_pos, best_ph = -1, None
        for ph in u_set:
            pos = txt.find(ph)
            if pos >= 0 and (best_pos < 0 or pos < best_pos):
                best_pos, best_ph = pos, ph
        if best_pos < 0 or not best_ph:
            return leaf(esc(txt))
        head = txt[:best_pos]
        tail = txt[best_pos + len(best_ph):]
        res = leaf(esc(head)) if head else ""
        res += leaf(esc(best_ph), t["underline"])
        res += _apply_u_plain(tail)
        return res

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
            bg = t["code_bg"] if ctx == "dark" else t["soft"]
            fg = t["dark_hl"] if ctx == "dark" else t["accent_dark"]
            out.append(leaf(esc(part[1:-1]), f"font-family:{MONO};font-size:13px;background-color:{bg};color:{fg};padding:2px 5px;border-radius:4px;white-space:nowrap;word-break:normal;"))
        else:
            out.append(_apply_u_plain(part))
    return "".join(out)


def p_st(t: dict, size: str = "16px", color: str | None = None, mb: str = "22px", bold: str = "400") -> str:
    return (f"margin:0 0 {mb};font-family:{SANS};font-size:{size};line-height:1.95;"
            f"letter-spacing:0.4px;color:{color or t['body']};font-weight:{bold};text-align:justify;")


def plain_text(s: str) -> str:
    for k in ("**", "==", "++", "`"):
        s = str(s).replace(k, "")
    return s.replace("<u>", "").replace("</u>", "").replace("\n", " ").strip()



# ===========================================================================
# 5 distinct h2 / quote / key / digest skeletons
# ===========================================================================
def render_h2_wx(b: dict, t: dict) -> str:
    num, title, en = b.get("num", ""), esc(b["title"]), esc(b.get("en", ""))
    mode = t["h2"]
    if mode == "magazine":
        num_line = f'<p style="margin:0 0 8px;font-family:{SERIF};font-size:13px;letter-spacing:4px;color:{t["accent"]};">{leaf("— CHAPTER " + num + " —")}</p>' if num else ""
        return (
            f'<section style="margin:46px 0 24px;padding:18px 0 16px;border-top:2px solid {t["ink"]};border-bottom:1px solid {t["soft_line"]};text-align:center;">'
            f'{num_line}'
            f'<p style="margin:0;font-family:{SERIF};font-size:23px;line-height:1.45;font-weight:700;letter-spacing:1px;color:{t["ink"]};">{leaf(title)}</p></section>'
        )
    if mode == "terminal":
        en_tag = f'<span leaf="" style="font-family:{MONO};font-size:11px;color:{t["dark_hl"]};margin-left:8px;">[ {en.upper()} ]</span>' if en else ""
        return (
            f'<section style="margin:36px 0 20px;padding:12px 16px;background-color:{t["dark"]};border-left:5px solid {t["accent"]};border-radius:4px;">'
            f'<p style="margin:0;line-height:1.4;">'
            f'{leaf("$ ", f"font-family:{MONO};color:{t["dark_hl"]};font-size:18px;font-weight:700;")}{leaf(esc(num) + " · " if num else "", f"font-family:{MONO};color:{t["dark_hl"]};font-size:16px;")}{leaf(title, f"font-family:{SANS};font-size:19px;color:{t["dark_text"]};")}{en_tag}</p></section>'
        )
    if mode == "swiss":
        label = f'<p style="margin:0 0 6px;font-family:{MONO};font-size:11px;letter-spacing:3px;color:{t["muted"]};">{leaf("SEC." + num + ((" / " + en.upper()) if en else ""))}</p>' if (num or en) else ""
        return (
            f'<section style="margin:48px 0 22px;padding:14px 0 0;border-top:5px solid {t["ink"]};">'
            f'{label}<p style="margin:0;font-family:{SANS};font-size:22px;line-height:1.4;font-weight:700;letter-spacing:0.5px;color:{t["ink"]};">{leaf(title)}</p></section>'
        )
    if mode == "broadsheet":
        num_box = f'<span leaf="" style="display:inline-block;background-color:{t["accent"]};color:#FFFFFF;font-family:{SERIF};font-size:18px;font-weight:700;padding:2px 10px;margin-right:10px;line-height:1.5;">{esc(num)}</span>' if num else ""
        return (
            f'<section style="margin:42px 0 20px;padding-bottom:12px;border-bottom:3px double {t["accent"]};">'
            f'<p style="margin:0;font-family:{SERIF};font-size:23px;line-height:1.45;font-weight:700;color:{t["ink"]};">{num_box}{leaf(title)}</p></section>'
        )
    tag = f'<span leaf="" style="display:inline-block;background-color:{t["accent"]};color:#FCFBF5;font-family:{SANS};font-size:13px;font-weight:700;padding:3px 10px;border-radius:3px 10px 3px 10px;margin-right:10px;letter-spacing:1px;">{esc(num)}</span>' if num else ""
    return (
        f'<section style="margin:38px 0 20px;background-color:{t["card"]};padding:13px 16px;border-bottom:3px dashed {t["accent"]};border-radius:8px;">'
        f'<p style="margin:0;font-family:{SANS};font-size:19px;line-height:1.5;color:{t["ink"]};font-weight:700;">{tag}{leaf(title)}</p></section>'
    )


def render_quote_wx(b: dict, t: dict) -> str:
    mode = t["h2"]
    cite = plain_text(b["source"]) if b.get("source") else ""
    if mode == "magazine":
        body = "<br>".join(inline_html(ln, t, "dark", False) for ln in str(b["text"]).split("\n"))
        cite_h = f'<p style="margin:12px 0 0;text-align:right;font-family:{SERIF};font-size:12px;color:{t["dark_hl"]};">{leaf("—— " + cite)}</p>' if cite else ""
        return (
            f'<section style="margin:30px 12px;padding:24px 20px;background-color:{t["dark"]};text-align:center;border-radius:2px;">'
            f'<p style="margin:0 0 8px;font-family:{SERIF};font-size:34px;line-height:1;color:{t["dark_hl"]};">{leaf("“")}</p>'
            f'<p style="margin:0;font-family:{SERIF};font-size:18px;line-height:1.85;color:{t["dark_text"]};letter-spacing:0.8px;">{body}</p>{cite_h}</section>'
        )
    if mode == "terminal":
        body = "<br>".join(inline_html(ln, t, "dark", False) for ln in str(b["text"]).split("\n"))
        cite_h = f'<p style="margin:10px 0 0;font-family:{MONO};font-size:11px;color:{t["dark_hl"]};">{leaf("// " + cite)}</p>' if cite else ""
        return (
            f'<section style="margin:26px 0;padding:18px 20px;background-color:{t["dark"]};border:1px solid #1F3D52;border-left:4px solid {t["accent"]};border-radius:4px;">'
            f'<p style="margin:0 0 10px;font-family:{MONO};font-size:11px;color:{t["dark_hl"]};letter-spacing:1px;">{leaf("/* QUOTE */")}</p>'
            f'<p style="margin:0;font-family:{SANS};font-size:17px;line-height:1.8;font-weight:600;color:{t["dark_text"]};">{body}</p>{cite_h}</section>'
        )
    if mode == "swiss":
        body = "<br>".join(inline_html(ln, t, "p", False) for ln in str(b["text"]).split("\n"))
        cite_h = f'<p style="margin:12px 0 0;font-family:{MONO};font-size:11px;color:{t["muted"]};">{leaf("— " + cite)}</p>' if cite else ""
        return (
            f'<section style="margin:28px 0;padding:20px 22px;background-color:{t["card"]};border-left:8px solid {t["ink"]};">'
            f'<p style="margin:0;font-family:{SANS};font-size:18px;line-height:1.75;font-weight:600;color:{t["ink"]};">{body}</p>{cite_h}</section>'
        )
    if mode == "broadsheet":
        body = "<br>".join(inline_html(ln, t, "p", False) for ln in str(b["text"]).split("\n"))
        cite_h = f'<p style="margin:12px 0 0;text-align:right;font-family:{SERIF};font-size:12px;color:{t["accent_dark"]};font-weight:700;">{leaf("—— " + cite)}</p>' if cite else ""
        return (
            f'<section style="margin:28px 0;padding:22px 20px;background-color:{t["paper"]};border:2px solid {t["accent"]};border-top:6px solid {t["accent"]};">'
            f'<p style="margin:0;font-family:{SERIF};font-size:18px;line-height:1.8;font-weight:700;color:{t["accent_dark"]};">{body}</p>{cite_h}</section>'
        )
    body = "<br>".join(inline_html(ln, t, "p", False) for ln in str(b["text"]).split("\n"))
    cite_h = f'<p style="margin:12px 0 0;text-align:right;font-size:12px;color:{t["accent_dark"]};">{leaf("✎ " + cite)}</p>' if cite else ""
    return (
        f'<section style="margin:28px 0;padding:20px;background-color:#EFF3E4;border-left:6px solid {t["accent"]};border-radius:14px 4px 14px 4px;">'
        f'<p style="margin:0 0 8px;font-size:12px;color:{t["accent_dark"]};letter-spacing:2px;">{leaf("手记摘录")}</p>'
        f'<p style="margin:0;font-family:{SERIF};font-size:18px;line-height:1.8;color:{t["ink"]};">{body}</p>{cite_h}</section>'
    )


def render_key_wx(b: dict, t: dict) -> str:
    label = esc(b.get("label", "划重点"))
    body = f'<p style="{p_st(t, "15px", t["ink"], "0px", "600")}">{inline_html(b["text"], t, "p", False)}</p>'
    mode = t["h2"]
    if mode == "swiss":
        return (f'<section style="margin:26px 0;padding:16px 18px;border:2px solid {t["ink"]};">'
                f'<p style="margin:0 0 8px;font-family:{MONO};font-size:12px;font-weight:700;color:{t["ink"]};letter-spacing:2px;">{leaf("[ " + label + " ]")}</p>{body}</section>')
    if mode == "terminal":
        return (f'<section style="margin:26px 0;padding:16px 18px;background-color:{t["soft"]};border-left:4px solid {t["accent"]};border-radius:2px;">'
                f'<p style="margin:0 0 8px;font-family:{MONO};font-size:12px;font-weight:700;color:{t["accent_dark"]};">{leaf(">> " + label)}</p>{body}</section>')
    if mode == "broadsheet":
        return (f'<section style="margin:26px 0;padding:16px 18px;background-color:{t["soft"]};border-radius:4px;">'
                f'<p style="margin:0 0 8px;"><span leaf="" style="background-color:{t["accent"]};color:#FFFFFF;font-size:11px;font-weight:700;padding:3px 10px;letter-spacing:2px;">{label}</span></p>{body}</section>')
    if mode == "washi":
        return (f'<section style="margin:26px 0;padding:18px;background-color:#FFF4D6;border-top:6px solid #E8C252;border-radius:4px 4px 14px 14px;">'
                f'<p style="margin:0 0 8px;font-size:13px;font-weight:700;color:#8A6414;">{leaf("★ " + label)}</p>{body}</section>')
    return (f'<section style="margin:28px 0;padding:18px 20px;background-color:{t["soft"]};border:3px double {t["accent"]};border-radius:2px;">'
            f'<p style="margin:0 0 10px;text-align:center;font-family:{SERIF};font-size:13px;font-weight:700;color:{t["accent_dark"]};letter-spacing:4px;">{leaf("【 " + label + " 】")}</p>{body}</section>')


def render_digest(content: dict, t: dict) -> str:
    label = esc(content.get("digest_label", "导读"))
    body = f'<p style="{p_st(t, "15px", t["body"], "0px")}">{inline_html(content["summary"], t, "p", False)}</p>'
    mode = t["h2"]
    if mode == "magazine":
        return (f'<section style="margin:0 0 30px;padding:18px 22px;background-color:{t["card"]};border-top:3px double {t["ink"]};border-bottom:3px double {t["ink"]};">'
                f'<p style="margin:0 0 10px;text-align:center;font-family:{SERIF};font-size:13px;letter-spacing:6px;color:{t["accent_dark"]};font-weight:700;">{leaf("· " + label + " ·")}</p>{body}</section>')
    if mode == "terminal":
        body_dark = f'<p style="{p_st(t, "14px", t["dark_text"], "0px")}">{inline_html(content["summary"], t, "dark", False)}</p>'
        return (f'<section style="margin:0 0 26px;padding:16px 18px;background-color:{t["dark"]};border-top:3px solid {t["accent"]};border-radius:6px;">'
                f'<p style="margin:0 0 10px;font-family:{MONO};font-size:12px;color:{t["dark_hl"]};">{leaf("$ cat digest.md  # " + label)}</p>{body_dark}</section>')
    if mode == "swiss":
        return (f'<section style="margin:0 0 28px;padding:16px 0 0;border-top:3px solid {t["ink"]};">'
                f'<p style="margin:0 0 10px;font-family:{MONO};font-size:11px;font-weight:700;letter-spacing:3px;color:{t["muted"]};">{leaf("ABSTRACT / " + label)}</p>{body}</section>')
    if mode == "broadsheet":
        return (f'<section style="margin:0 0 26px;padding:16px 18px;background-color:{t["soft"]};border-left:6px solid {t["accent"]};">'
                f'<p style="margin:0 0 8px;font-family:{SERIF};font-size:14px;font-weight:700;color:{t["accent"]};letter-spacing:2px;">{leaf("【" + label + "】")}</p>{body}</section>')
    return (f'<section style="margin:0 0 26px;padding:18px;background-color:{t["card"]};border:1px dashed {t["accent"]};border-radius:12px;">'
            f'<p style="margin:0 0 10px;font-size:12px;font-weight:700;color:{t["accent_dark"]};letter-spacing:2px;">{leaf("笔记 · " + label)}</p>{body}</section>')


def render_block_wx(b: dict, t: dict, img_src, dims: dict, auto_u: bool = True, h2_list: list | None = None) -> str:
    kind = b.get("type")
    mode = t["h2"]
    radius = "0" if mode == "swiss" else ("14px" if mode == "washi" else "8px")
    if kind == "p":
        return f'<p style="{p_st(t)}">{inline_html(b["text"], t, "p", auto_u)}</p>'
    if kind == "lead":
        if mode == "magazine":
            st = f"margin:0 0 26px;font-family:{SERIF};font-size:18px;line-height:1.85;letter-spacing:0.5px;color:{t['ink']};font-weight:700;text-align:justify;"
        elif mode == "terminal":
            st = f"margin:0 0 22px;font-family:{SANS};font-size:17px;line-height:1.85;color:{t['accent_dark']};font-weight:700;text-align:justify;"
        else:
            st = p_st(t, "17px", t["ink"], "22px", "600")
        return f'<p style="{st}">{inline_html(b["text"], t, "p", auto_u)}</p>'
    if kind == "h2":
        return render_h2_wx(b, t)
    if kind == "h3":
        if mode == "swiss":
            return f'<p style="margin:28px 0 12px;font-family:{SANS};font-size:16px;font-weight:700;color:{t["ink"]};">{leaf("■ " + plain_text(b["text"]))}</p>'
        chip = (f"display:inline-block;padding:3px 10px;background-color:{t['soft']};color:{t['accent_dark']};"
                f"font-family:{SANS};font-size:15px;font-weight:700;border-radius:{radius};")
        return f'<p style="margin:28px 0 12px;line-height:1.5;">{leaf(plain_text(b["text"]), chip)}</p>'
    if kind == "toc":
        items = b.get("items") or [x.get("title", "") for x in (h2_list or [])][:3]
        rows = "".join(
            f'<p style="margin:0 0 8px;font-family:{SANS};font-size:14px;line-height:1.7;color:{t["body"]};">'
            f'<span leaf="" style="font-weight:700;color:{t["accent"]};margin-right:10px;">{i:02d}</span>{inline_html(it, t, "p", False)}</p>'
            for i, it in enumerate(items, 1)
        )
        return (f'<section style="margin:0 0 28px;padding:18px 20px 12px;background-color:{t["card"]};border-top:3px solid {t["ink"]};border-radius:{radius};">'
                f'<p style="margin:0 0 12px;font-size:12px;font-weight:700;letter-spacing:2px;color:{t["muted"]};">{leaf(esc(b.get("label", "本文看点")))}</p>{rows}</section>')
    if kind == "quote":
        return render_quote_wx(b, t)
    if kind == "key":
        return render_key_wx(b, t)
    if kind == "note":
        tone = b.get("tone", "info")
        color = (t.get("coral") or t["accent_dark"]) if tone == "warn" else t["accent_dark"]
        bg = "#FFF7ED" if tone == "warn" else (t["card"] if tone == "cool" else t["soft"])
        label = esc(b.get("label") or b.get("title") or ("泼冷水" if tone == "cool" else "提示"))
        bst = "none" if mode == "swiss" else "border"
        border_str = "" if mode == "swiss" else f"border:1px solid {t['soft_line']};"
        return (
            f'<section style="margin:24px 0;padding:16px 18px;background-color:{bg};{border_str}border-left:4px solid {color};border-radius:{radius};">'
            f'<p style="margin:0 0 8px;font-family:{SANS};font-size:14px;font-weight:700;color:{color};">{leaf(label)}</p>'
            f'<p style="{p_st(t, "15px", t["body"], "0px")}">{inline_html(b["text"], t, "p", False)}</p></section>'
        )
    if kind == "pitfall":
        num = str(b.get("num", "!"))
        if mode == "terminal":
            badge_style = f'font-family:{MONO};background-color:{t["dark"]};color:{t["dark_hl"]};font-size:11px;font-weight:700;margin-right:10px;padding:2px 7px;border-radius:3px;'
            badge_txt = f"[{num}]"
        else:
            badge_style = f'display:inline-block;min-width:24px;height:24px;line-height:24px;text-align:center;border-radius:50%;background-color:{t["accent"]};color:#FFFFFF;font-size:12px;font-weight:700;margin-right:10px;'
            badge_txt = num
        fix_html = ""
        if b.get("fix"):
            fix_html = (f'<section style="margin:12px 0 0;padding:10px 12px;background-color:{t["soft"]};border-radius:4px;">'
                        f'<p style="{p_st(t, "14px", t["body"], "0px")}"><span leaf="" style="font-weight:700;color:{t["accent_dark"]};">怎么绕开：</span>{inline_html(b["fix"], t, "p", False)}</p></section>')
        body_txt = b.get("body") or b.get("text") or ""
        card_border = f"2px solid {t['ink']}" if mode == "swiss" else f"1px solid {t['card_line']}"
        return (
            f'<section style="margin:16px 0;padding:18px;background-color:{t["paper"]};border:{card_border};border-radius:{radius};">'
            f'<p style="margin:0 0 10px;font-family:{SANS};font-size:16px;line-height:1.5;color:{t["ink"]};font-weight:700;">'
            f'{leaf(badge_txt, badge_style)}{leaf(esc(b.get("title", "踩坑提醒")))}</p>'
            f'<p style="{p_st(t, "15px", t["body"], "0px")}">{inline_html(body_txt, t, "p", False)}</p>{fix_html}</section>'
        )
    if kind == "code":
        raw_lines = b.get("lines") or str(b.get("text", "")).split("\n")
        c_theme = b.get("theme", b.get("tone", "dark"))
        light_code = c_theme == "light"
        code_bg = "#F5F6F8" if light_code else t["code_bg"]
        code_fg = "#1F2937" if light_code else t["code_text"]
        hdr_border = "#E5E7EB" if light_code else "#1F3D52"
        hdr_fg = "#6B7280" if light_code else t["dark_hl"]
        def _fmt_code_line(ln: str) -> str:
            code_txt = esc(str(ln)).replace(" ", "&nbsp;")
            inner = code_txt if code_txt else "&nbsp;"
            return (f'<p style="margin:0;padding:0;font-family:{MONO};font-size:12.5px;line-height:1.8;color:{code_fg};text-align:left;white-space:pre;word-break:normal;overflow-wrap:normal;">'
                    f'<span leaf="" style="font-family:{MONO};font-size:12.5px;color:{code_fg};white-space:pre;word-break:normal;overflow-wrap:normal;">{inner}</span></p>')
        lines_html = "".join(_fmt_code_line(ln) for ln in raw_lines)
        if mode == "terminal" and not light_code:
            dots = "".join([
                leaf("●", "color:#FF5F56;margin-right:6px;font-size:12px;"),
                leaf("●", "color:#FFBD2E;margin-right:6px;font-size:12px;"),
                leaf("●", "color:#27C93F;margin-right:10px;font-size:12px;"),
            ])
            lbl = leaf(esc(b.get("label", "terminal")), f"font-family:{MONO};font-size:11px;color:{hdr_fg};")
            header = f'<p style="margin:0 0 12px;padding-bottom:8px;border-bottom:1px solid {hdr_border};line-height:1.4;">{dots}{lbl}</p>'
        else:
            hdr_parts = []
            if light_code:
                hdr_parts.append(leaf("●", "color:#FF5F56;margin-right:5px;font-size:10px;"))
                hdr_parts.append(leaf("●", "color:#FFBD2E;margin-right:5px;font-size:10px;"))
                hdr_parts.append(leaf("●", "color:#27C93F;margin-right:10px;font-size:10px;"))
            if b.get("label"):
                hdr_parts.append(leaf(esc(b["label"]), f"font-family:{MONO};font-size:11px;color:{hdr_fg};letter-spacing:1px;"))
            header = f'<p style="margin:0 0 10px;padding-bottom:8px;border-bottom:1px solid {hdr_border};line-height:1.4;">{"".join(hdr_parts)}</p>' if hdr_parts else ""
        outer_st = f"margin:24px 0;padding:16px 18px;background-color:{code_bg};border-radius:{radius};max-width:100%;overflow:hidden;"
        if light_code:
            outer_st += f"border:1px solid {t['card_line']};"
        return (f'<section style="{outer_st}">'
                f'<section style="margin:0;padding:0;overflow-x:auto;white-space:pre;">{header}{lines_html}</section></section>')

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
                f'<section style="padding:16px 8px;background-color:{bg};border-radius:{radius};text-align:center;">'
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
                    f'<section style="padding:18px 12px;background-color:{bg};border-radius:{radius};text-align:center;">'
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
        marker = "▪" if mode == "swiss" else ("✦" if mode == "washi" else "●")
        items = "".join(
            f'<p style="margin:0 0 10px;padding-left:1.4em;text-indent:-1.4em;font-family:{SANS};font-size:16px;'
            f'line-height:1.9;color:{t["body"]};text-align:justify;">'
            f'<span leaf="" style="color:{t["accent"]};font-weight:700;font-size:12px;">{marker}</span> {inline_html(x, t, "p", False)}</p>'
            for x in b.get("items", [])
        )
        return f'<section style="margin:0 0 22px;">{items}</section>'
    if kind == "steps":
        cards = []
        for i, x in enumerate(b.get("items", []), 1):
            if mode == "swiss":
                cards.append(
                    f'<section style="margin:0;padding:14px 0;border-bottom:1px solid {t["card_line"]};">'
                    f'<p style="margin:0;font-family:{SANS};font-size:15px;line-height:1.8;color:{t["ink"]};">'
                    f'{leaf(f"{i:02d}", f"font-family:{MONO};color:{t["muted"]};margin-right:14px;font-weight:700;")}{inline_html(x, t, "p", False)}</p></section>'
                )
            elif mode == "washi":
                cards.append(
                    f'<section style="margin:0 0 10px;padding:13px 16px;background-color:{t["card"]};border-radius:8px;">'
                    f'<p style="{p_st(t, "15px", t["ink"], "0px", "600")}"><span leaf="" style="color:{t["accent"]};margin-right:8px;font-size:16px;">☐</span>{inline_html(x, t, "p", False)}</p></section>'
                )
            else:
                badge = (f"display:inline-block;width:28px;height:28px;line-height:28px;text-align:center;border-radius:50%;"
                         f"background-color:{t['accent']};color:#FFFFFF;font-size:12px;font-weight:700;")
                cards.append(
                    f'<section style="margin:0 0 12px;padding:15px 18px;background-color:{t["card"]};border-radius:{radius};">'
                    f'<p style="{p_st(t, "15px", t["ink"], "0px", "600")}">{leaf(f"{i:02d}", badge)}<span leaf="" style="margin-left:10px;">{inline_html(x, t, "p", False)}</span></p></section>'
                )
        return f'<section style="margin:4px 0 24px;">{"".join(cards)}</section>'
    if kind == "figure":
        src, cap, style = b["src"], b.get("caption", ""), b.get("style", "art")
        alt = b.get("alt") or plain_text(cap)
        w = dims.get(src, (1080, 0))[0]
        if style == "poster":
            img_style = f"display:block;width:78%;height:auto;margin:0 auto;border-radius:{radius};"
            wrap = "margin:28px 0 24px;text-align:center;"
        elif style == "shot":
            width = "86%" if w < 700 else "100%"
            img_style = f"display:block;width:{width};height:auto;margin:0 auto;border-radius:{radius};"
            wrap = "margin:24px 0;text-align:center;"
        else:
            img_style = f"display:block;width:100%;height:auto;margin:0 auto;border-radius:{radius};"
            wrap = "margin:24px 0;text-align:center;"
        cap_txt = ("▲ " + esc(cap)) if mode in ("magazine", "broadsheet") else esc(cap)
        cap_html = (f'<p style="margin:10px 0 0;font-family:{SANS};font-size:12px;line-height:1.7;color:{t["muted"]};text-align:center;">'
                    f'{leaf(cap_txt)}</p>') if cap else ""
        is_gif = bool(b.get("gif")) or str(src).lower().split("?")[0].endswith(".gif")
        gif_badge = (
            '<p style="margin:0 0 8px;text-align:center;">'
            '<span leaf="" style="display:inline-block;background-color:#1F2937;color:#FFFFFF;font-family:Consolas,Menlo,monospace;font-size:11px;font-weight:700;letter-spacing:1px;padding:2px 8px;border-radius:4px;">GIF 动图</span></p>'
        ) if is_gif else ""
        return f'<section style="{wrap}">{gif_badge}<img src="{img_src(src)}" alt="{attr(alt)}" style="{img_style}">{cap_html}</section>'
    if kind in ("product", "badge"):
        name = b.get("title") or b.get("name") or ""
        sub = b.get("sub") or b.get("label") or "推荐产品"
        price = b.get("price", "")
        tags = b.get("tags") or b.get("badges") or []
        desc = b.get("desc") or b.get("text") or ""
        tag_html = "".join(
            f'<span leaf="" style="display:inline-block;background-color:{t["soft"]};color:{t["accent_dark"]};font-size:11px;font-weight:700;padding:2px 8px;margin:4px 6px 0 0;border-radius:4px;">{esc(x)}</span>'
            for x in (tags[:5] if isinstance(tags, list) else [tags])
        )
        price_html = f'<span leaf="" style="font-family:{SANS};font-size:20px;font-weight:700;color:{t["accent_dark"]};margin-left:12px;">{esc(str(price))}</span>' if price else ""
        sub_html = f'<p style="margin:0 0 8px;font-family:{SANS};font-size:11px;font-weight:700;letter-spacing:2px;color:{t["accent_dark"]};">{leaf("▍" + plain_text(sub))}</p>'
        desc_html = f'<p style="{p_st(t, "14px", t["body"], "6px")}">{inline_html(desc, t, "p", False)}</p>' if desc else ""
        tags_block = f'<p style="margin:4px 0 0;line-height:1.6;">{tag_html}</p>' if tag_html else ""
        return (
            f'<section style="margin:24px 0;padding:18px 20px;background-color:{t["paper"]};border:2px solid {t["accent"]};border-radius:{radius};">'
            f'{sub_html}<p style="margin:0;font-family:{SANS};font-size:19px;font-weight:700;color:{t["ink"]};line-height:1.45;">{inline_html(name, t, "p", False)}{price_html}</p>'
            f'{tags_block}{desc_html}</section>'
        )
    if kind == "cta":
        text = b.get("text") or b.get("question") or "欢迎评论区聊聊你的看法。"
        who = b.get("author") or ""
        who_html = f'<span leaf="" style="font-weight:700;color:{t["ink"]};">{esc("我是 " + who + "。")}</span>' if who else ""
        bio_html = (f'<p style="margin:0 0 12px;font-size:13px;line-height:1.7;color:{t["muted"]};text-align:center;">{leaf(esc(b["bio"]))}</p>') if b.get("bio") else ""
        return (
            f'<section style="margin:30px 0 20px;padding:22px 20px;background-color:{t["card"]};border-top:2px solid {t["accent"]};border-radius:{radius};">'
            f'<p style="{p_st(t, "15px", t["body"], "12px")}">{who_html}{inline_html(text, t, "p", False)}</p>'
            f'{bio_html}<p style="margin:0;text-align:center;font-size:12px;letter-spacing:3px;color:{t["muted"]};">{leaf("点赞 · 在看 · 转发")}</p></section>'
        )
    if kind == "divider":
        return f'<section style="margin:30px 0;text-align:center;"><p style="margin:0;font-size:13px;letter-spacing:8px;color:{t["muted"]};">{leaf("· · ·")}</p></section>'
    if kind == "end":
        return f'<p style="margin:34px 0 6px;text-align:center;font-size:12px;line-height:1.8;letter-spacing:4px;color:{t["muted"]};">{leaf("· 全 文 完 ·")}</p>'
    raise ValueError(f"unknown block type: {kind!r}")


def render_fragment_wx(content: dict, t: dict, img_src, dims: dict) -> str:
    auto_u = content.get("auto_underline", True)
    h2_list = [b for b in content.get("blocks", []) if b.get("type") == "h2"]
    parts = [f'<section style="font-family:{SANS};font-size:16px;line-height:1.9;letter-spacing:0.4px;color:{t["body"]};word-break:break-word;">']
    if content.get("kicker"):
        if t["h2"] == "swiss":
            k_html = f'<p style="margin:0 0 14px;font-family:{MONO};font-size:11px;letter-spacing:3px;color:{t["muted"]};">{leaf("CATEGORY / " + esc(content["kicker"]))}</p>'
        else:
            k_html = f'<p style="margin:0 0 14px;font-family:{SANS};font-size:12px;line-height:1.6;font-weight:700;letter-spacing:2.5px;color:{t["accent_dark"]};">{leaf(esc(content["kicker"]))}</p>'
        parts.append(k_html)
    if content.get("show_digest", True) and content.get("summary"):
        parts.append(render_digest(content, t))
    for b in content.get("blocks", []):
        parts.append(render_block_wx(b, t, img_src, dims, auto_u, h2_list))
    sources = content.get("sources", [])
    if sources:
        src_items = "".join(
            f'<p style="margin:0 0 8px;font-family:{SANS};font-size:12px;line-height:1.8;color:{t["muted"]};text-align:left;overflow-wrap:break-word;">{leaf(esc(s))}</p>'
            for s in sources
        )
        parts.append(
            f'<section style="margin:26px 0 10px;padding:18px 18px 10px;background-color:{t["card"]};border:1px solid {t["card_line"]};border-radius:8px;">'
            f'<p style="margin:0 0 8px;font-family:{SANS};font-size:13px;line-height:1.6;font-weight:700;color:{t["body"]};">{leaf("▍" + content.get("sources_title", "参考资料与说明"))}</p>{src_items}</section>'
        )
    has_cta = any(b.get("type") == "cta" for b in content.get("blocks", []))
    if content.get("share_line") and not has_cta:
        parts.append(f'<p style="margin:26px 0 6px;text-align:center;font-size:12px;line-height:1.6;letter-spacing:3px;color:{t["muted"]};">{leaf(esc(content["share_line"]))}</p>')
    sign = f'{content.get("author", "")} · {content.get("date", "")}'.strip(" ·")
    if sign and not (content.get("_sign_in_cta") and any(b.get("type") == "cta" and (b.get("author") or b.get("bio")) for b in content.get("blocks", []))):
        parts.append(f'<p style="margin:0 0 8px;text-align:center;font-size:11px;line-height:1.6;letter-spacing:1px;color:{t["muted"]};">{leaf(esc(sign))}</p>')
    parts.append("</section>")
    return "\n".join(parts)
