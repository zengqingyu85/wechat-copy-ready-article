# -*- coding: utf-8 -*-
"""md_to_content.py — 把已有 Markdown 文章转成 content.json 初稿（纯排版/半自动写作都能用）.

用法:
  python md_to_content.py --md 文章.md --out-dir . --theme tech --author "宇哥"
"""
from __future__ import annotations
import argparse, json, re
from pathlib import Path

def convert(md_text: str, theme: str = "auto", author: str = "") -> dict:
    lines = md_text.splitlines()
    title = ""
    summary = ""
    blocks = []
    i = 0
    first_quote_done = False
    h2_n = 0
    while i < len(lines):
        ln = lines[i].strip()
        if ln.startswith("---") and i < 12:
            # skip yaml frontmatter
            j = i + 1
            while j < len(lines) and not lines[j].strip().startswith("---"):
                j += 1
            i = j + 1
            continue
        if not ln:
            i += 1
            continue
        if ln.startswith("# ") and not title:
            title = ln[2:].strip()
            i += 1
            continue
        if ln.startswith(">"):
            q_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                q_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            txt = " ".join(q_lines).strip()
            if not first_quote_done and (txt.startswith("摘要") or "**摘要") and not summary:
                summary = re.sub(r"^\*?\*?摘要\*?\*?[｜:：]\s*", "", txt)
                first_quote_done = True
            else:
                blocks.append({"type": "quote", "text": txt})
            continue
        if ln.startswith("## "):
            h2_n += 1
            t = re.sub(r"^\d+[｜.、\s]*", "", ln[3:].strip())
            blocks.append({"type": "h2", "num": f"{h2_n:02d}", "title": t})
            i += 1
            continue
        if ln.startswith("### "):
            blocks.append({"type": "h3", "text": ln[4:].strip()})
            i += 1
            continue
        if ln.startswith("```"):
            info = ln[3:].strip().lower()
            code = []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            cb = {"type": "code", "text": "\n".join(code)}
            if info in ("light", "light-code"):
                cb["theme"] = "light"
            elif info in ("dark", "dark-code"):
                cb["theme"] = "dark"
            blocks.append(cb)
            continue
        if ln.startswith("!["):
            m = re.match(r"!\[(.*?)\]\((.*?)\)", ln)
            if m:
                blocks.append({"type": "figure", "src": m.group(2), "caption": m.group(1), "style": "art"})
            i += 1
            continue
        if re.match(r"^([-*]|\d+\.)\s+", ln):
            items = []
            is_ord = bool(re.match(r"^\d+\.", ln))
            while i < len(lines) and re.match(r"^([-*]|\d+\.)\s+", lines[i].strip()):
                items.append(re.sub(r"^([-*]|\d+\.)\s+", "", lines[i].strip()))
                i += 1
            blocks.append({"type": "steps" if is_ord else "bullets", "items": items})
            continue
        if ln in ("---", "***") or ln == "· · ·":
            blocks.append({"type": "divider"})
            i += 1
            continue
        if len(ln) <= 24 and not re.search(r"[。！？]$", ln) and h2_n < 20:
            h2_n += 1
            blocks.append({"type": "h2", "num": f"{h2_n:02d}", "title": ln})
            i += 1
            continue
        p_lines = [ln]
        i += 1
        while i < len(lines):
            nxt = lines[i].strip()
            if not nxt or nxt.startswith(("#", ">", "![", "```", "- ", "* ")) or re.match(r"^\d+\.\s", nxt):
                break
            p_lines.append(nxt)
            i += 1
        txt = " ".join(p_lines)
        blocks.append({"type": "p", "text": txt})
    if not summary:
        for b in blocks:
            if b["type"] == "p":
                summary = b["text"][:88]
                break
    if title is None:
        title = "未命名文章"
    return {
        "title": title, "summary": summary,
        "alt_titles": [], "alt_summaries": [],
        "theme": theme, "auto_underline": True, "show_digest": True,
        "kicker": "", "author": author, "date": "",
        "cover_wide": "封面-公众号-2.35x1.jpg", "cover_square": "封面-公众号-1x1.jpg",
        "header_image": "封面-公众号-2.35x1.jpg",
        "share_line": "点赞 · 在看 · 转发",
        "blocks": blocks, "sources": [],
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--md", required=True)
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--theme", default="auto")
    ap.add_argument("--author", default="")
    args = ap.parse_args()
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = Path(args.md).resolve()
    data = convert(md_path.read_text(encoding="utf-8-sig"), args.theme, args.author)
    out_p = out_dir / "content.json"
    out_p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {out_p} (blocks={len(data['blocks'])})")

if __name__ == "__main__":
    main()
