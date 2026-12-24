# -*- coding: utf-8 -*-
"""preprocess.py — smart layout, CJK full-width punctuation and signature merge.

Runs before Markdown / reading HTML / WeChat fragment rendering so every output agrees.
All features are opt-out via top-level flags in content.json.
"""
from __future__ import annotations

import re

# Half-width punctuation -> full-width Chinese punctuation
PUNCT_MAP = {",": "，", ";": "；", ":": "：", "?": "？", "!": "！", "(": "（", ")": "）"}

# Text-bearing fields per block type (never includes `code` body/lines)
TEXT_FIELDS = {
    "p": ["text"], "lead": ["text"], "h2": ["title"], "h3": ["text"],
    "quote": ["text", "source"], "key": ["text", "label"], "note": ["text", "label"],
    "pitfall": ["title", "body", "text", "fix"], "toc": ["label"], "cta": ["text", "bio"],
    "product": ["title", "sub", "desc", "text"],
}
ITEM_BLOCKS = {"bullets", "steps", "list", "toc"}

_URL_RE = re.compile(r"https?://[^\s<>`\"'）】]+")


def _normalize_punct_segment(seg: str) -> str:
    # Protect URLs and digit-only contexts (decimals 3.14, thousands 1,000, time 12:30, ratios)
    urls = []

    def _stash_url(m):
        urls.append(m.group(0))
        return f"\x00URL{len(urls) - 1}\x00"

    s = _URL_RE.sub(_stash_url, seg)
    chars = list(s)
    out = []
    for i, ch in enumerate(chars):
        prev_c = chars[i - 1] if i > 0 else ""
        next_c = chars[i + 1] if i + 1 < len(chars) else ""
        # keep commas/colons between ASCII digits intact (1,000 or 12:30)
        if ch in (",", ":") and prev_c.isascii() and prev_c.isdigit() and next_c.isascii() and next_c.isdigit():
            out.append(ch)
            continue
        out.append(PUNCT_MAP.get(ch, ch))
    s = "".join(out)
    # Chinese straight quotes -> curly quotes (pairs)
    s = re.sub(r'"([^"\n]{1,40})"', r"“\1”", s)
    for i, u in enumerate(urls):
        s = re.sub(r"\x00URL" + str(i) + r"\x00", lambda _m, u=u: u, s)
    return s


def to_fullwidth_cjk(text: str) -> str:
    """Convert ASCII punctuation to Chinese full-width outside inline `code` spans."""
    parts = re.split(r"(`[^`\n]+`)", str(text))
    return "".join(p if (p.startswith("`") and p.endswith("`")) else _normalize_punct_segment(p) for p in parts)


def normalize_block_punct(b: dict) -> None:
    kind = b.get("type")
    if kind == "code":
        return  # code blocks are never touched
    for f in TEXT_FIELDS.get(kind, []):
        if isinstance(b.get(f), str):
            b[f] = to_fullwidth_cjk(b[f])
    if kind in ITEM_BLOCKS and isinstance(b.get("items"), list):
        b["items"] = [to_fullwidth_cjk(x) if isinstance(x, str) else x for x in b["items"]]
    if kind == "table":
        b["headers"] = [to_fullwidth_cjk(str(h)) for h in b.get("headers", [])]
        b["rows"] = [[to_fullwidth_cjk(str(c)) for c in r] for r in b.get("rows", [])]
    if kind in ("compare",):
        for side in ("before", "after"):
            d = b.get(side) or {}
            for k in ("title", "value", "text"):
                if isinstance(d.get(k), str):
                    d[k] = to_fullwidth_cjk(d[k])


_SIG_PAT = re.compile(r"^(?:文\s*[／/｜|]\s*|作者\s*[：:]\s*|我是\s+|——\s*)([\u4e00-\u9fffA-Za-z0-9_·]{1,20})[。.]?$")


def _looks_like_signature(text: str, author: str) -> bool:
    t = re.sub(r"\*", "", str(text)).strip()
    if author and (t == author or t == f"我是{author}" or t == f"我是 {author}。" or t == f"{author}。"):
        return True
    m = _SIG_PAT.match(t)
    return bool(m) and len(t) <= 22


def dedup_signature(content: dict) -> None:
    """Merge duplicate CTA / trailing signature lines into one unified closing card."""
    blocks = list(content.get("blocks", []))
    ctas = [b for b in blocks if b.get("type") == "cta"]
    author = str(content.get("author", "") or "").strip()
    if len(ctas) <= 1 and not author:
        return

    merged_cta = None
    non_cta = []
    for b in blocks:
        if b.get("type") == "cta":
            if merged_cta is None:
                merged_cta = dict(b)
            else:
                # merge author/bio from later CTAs into the first, append distinct short question
                for k in ("author", "bio"):
                    if not merged_cta.get(k) and b.get(k):
                        merged_cta[k] = b[k]
                extra = (b.get("text") or b.get("question") or "").strip()
                base_txt = (merged_cta.get("text") or merged_cta.get("question") or "").strip()
                if extra and extra != base_txt and len(extra) <= 60 and extra not in base_txt:
                    merged_cta["text"] = (base_txt + " " + extra).strip()
            continue
        # drop standalone signature paragraphs if we already have author or CTA
        if b.get("type") == "p" and _looks_like_signature(b.get("text", ""), author):
            if merged_cta is None and b.get("type") == "p" and not author:
                pass
            else:
                continue
        non_cta.append(b)

    if merged_cta is not None:
        if author and not merged_cta.get("author"):
            merged_cta["author"] = author
        # place merged CTA at the end (before trailing `end`/`divider` markers if any)
        tail_markers = []
        while non_cta and non_cta[-1].get("type") in ("end", "divider"):
            tail_markers.insert(0, non_cta.pop())
        # avoid duplicate end blocks: keep at most one `end` at very end
        dedup_tail = []
        seen_end = False
        for t in reversed(tail_markers):
            if t.get("type") == "end":
                if seen_end:
                    continue
                seen_end = True
            dedup_tail.insert(0, t)
        content["blocks"] = non_cta + [merged_cta] + dedup_tail
        content["_sign_in_cta"] = True
    else:
        content["blocks"] = non_cta


def smart_layout(content: dict, t: dict) -> None:
    blocks = content.get("blocks", [])
    if not blocks:
        return

    # 1. Full-width Chinese punctuation
    if content.get("fullwidth_punct", True):
        for b in blocks:
            normalize_block_punct(b)
        if content.get("summary"):
            content["summary"] = to_fullwidth_cjk(content["summary"])

    # 2. Auto chapter numbering (missing nums get 01/02..., last chapter gets ∞ or ///)
    h2s = [b for b in blocks if b.get("type") == "h2"]
    if content.get("auto_number_h2", True) and h2s:
        seq = 0
        for i, b in enumerate(h2s):
            if not b.get("num"):
                seq += 1
                b["num"] = f"{seq:02d}"
            else:
                m = re.match(r"^(\d+)$", str(b["num"]))
                if m:
                    seq = max(seq, int(m.group(1)))
        if not h2s[-1].get("num_manual"):
            last_default = "///" if t.get("h2") == "terminal" else "∞"
            marker = content.get("final_marker", last_default)
            # replace numeric marker of last chapter when auto-numbering is active and user didn't lock it
            if str(h2s[-1].get("num", "")).isdigit() and content.get("auto_final_marker", True):
                h2s[-1]["num"] = marker

    # 3. Smart intro card + summary fallback + auto TOC
    auto_intro = content.get("smart_intro", True)
    if auto_intro:
        lead_idx = next((i for i, b in enumerate(blocks[:4]) if b.get("type") == "lead"), None)
        if lead_idx is None and content.get("auto_lead", True):
            # promote first substantive paragraph into lead (no duplicated text)
            for i, b in enumerate(blocks[:6]):
                if b.get("type") == "p" and len(b.get("text", "").strip()) >= 18:
                    b["type"] = "lead"
                    lead_idx = i
                    break
        if not content.get("summary"):
            cand = next((b["text"] for b in blocks if b.get("type") in ("lead", "p") and len(b.get("text", "")) >= 20), "")
            if cand:
                clean = re.sub(r"\*\*|==|\+\+|`", "", cand)
                content["summary"] = clean[:108] + ("…" if len(clean) > 108 else "")

    if content.get("auto_toc", True) and len(h2s) >= 3 and not any(b.get("type") == "toc" for b in blocks):
        # insert TOC right after lead / first 2 paragraphs
        pos = 1 if (blocks and blocks[0].get("type") == "lead") else 0
        toc_items = [re.sub(r"\*\*", "", b["title"]) for b in h2s[:6]]
        blocks.insert(pos, {"type": "toc", "label": "这篇你会看到", "items": toc_items})

    # 4. Signature dedup & merge
    if content.get("merge_signature", True):
        dedup_signature(content)


def preprocess_content(content: dict, theme: dict) -> dict:
    smart_layout(content, theme)
    return content
