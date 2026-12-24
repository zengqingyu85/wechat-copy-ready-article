# -*- coding: utf-8 -*-
"""wechat_builder.py — one JSON source -> Markdown + reading HTML + WeChat one-click-copy HTML.

What makes the copy page different from an ordinary web article
---------------------------------------------------------------
WeChat's editor strips <style>, <script>, class/id, position, pseudo-elements, CSS variables and
flex/grid when pasting. It keeps inline `style="..."` and re-uploads pasted base64 images to the
material library. So the copyable fragment built here uses ONLY inline styles, has no classes /
ids / scripts / positioning, and embeds every figure as a compressed JPEG data URI.

Usage:
    python wechat_builder.py --content content.json [--out .]

Outputs (in --out, default = folder of content.json):
    文章.md
    文章.html                  readable standalone version (classes + <style>, NOT for pasting)
    公众号一键复制版.html       open in Edge/Chrome -> click -> paste into WeChat editor
    发布信息.md                 titles, digests, covers, figure list, publishing steps
    _work/wechat-images/*.jpg   compressed JPEG copies used in the page (manual fallback)
    _work/wechat-build.json     build stats
"""
from __future__ import annotations

import argparse
import base64
import html as html_lib
import io
import json
import re
import shutil
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from preprocess import preprocess_content
from themes import (THEMES, resolve_theme, recommend_theme, render_fragment_wx,
                    render_block_wx, plain_text as plain_alt, esc as t_esc, SANS, SERIF, MONO)

# ---------------------------------------------------------------------------
# Inline style tokens (WeChat-safe: no variables, no gradients, no pseudo elements)
# ---------------------------------------------------------------------------
INK = "#1b1917"
BODY = "#2c2824"
MUTED = "#80766a"
ORANGE = "#ff5a2d"
ORANGE_DARK = "#d8431b"
GOLD = "#ffcd48"
GOLD_SOFT = "#ffe6a6"
CARD = "#f7f1e4"
CARD_LINE = "#eadfc8"
DARK = "#171614"

SANS = "-apple-system,BlinkMacSystemFont,'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif"
SERIF = "'Noto Serif SC','Source Han Serif SC','Songti SC','STSong','SimSun',serif"

S_ROOT = f"font-family:{SANS};font-size:16px;line-height:1.9;letter-spacing:0.3px;color:{BODY};word-break:break-word;"
S_P = f"margin:0 0 22px;font-size:16px;line-height:1.95;letter-spacing:0.3px;color:{BODY};text-align:justify;"
S_LEAD = f"margin:0 0 22px;font-size:18px;line-height:1.8;font-weight:bold;letter-spacing:0.2px;color:{INK};text-align:justify;"
S_STRONG_MARK = "font-weight:bold;color:#141210;background-color:#ffe6a6;"
S_STRONG_PLAIN = "font-weight:bold;color:#141210;"
S_STRONG_KEY = f"font-weight:bold;color:{ORANGE_DARK};"
A_LINE = "#e7ddca"

MAX_W = 1080
JPEG_QUALITY = 84


def esc(s: str) -> str:
    return html_lib.escape(str(s), quote=False)


def attr(s: str) -> str:
    return html_lib.escape(str(s), quote=True)


# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Theme-driven WeChat inline renderer (v2.0)
# ---------------------------------------------------------------------------
def inline_wx(s: str, strong_style: str) -> str:
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", lambda m: f'<strong style="{strong_style}">{m.group(1)}</strong>', s)
    s = re.sub(r"==(.+?)==", lambda m: f'<span style="background-color:#ffe6a6;padding:0 2px;">{m.group(1)}</span>', s)
    return s


def get_theme_for(content: dict, override: str | None = None) -> tuple[dict, str]:
    raw = override or content.get("theme")
    if raw and raw != "auto":
        t = resolve_theme(raw)
        return t, f"用户指定主题「{t['name']}」"
    text = content.get("title", "") + " " + " ".join(
        (b.get("title", "") + " " + b.get("text", "")) for b in content.get("blocks", [])[:12]
    )
    tid, reason = recommend_theme(text)
    return THEMES[tid], reason


def render_fragment(content: dict, img_src, dims: dict, theme: dict | None = None) -> str:
    t = theme or get_theme_for(content)[0]
    return render_fragment_wx(content, t, img_src, dims)


# ---------------------------------------------------------------------------
# Images: measure + compress + embed
# ---------------------------------------------------------------------------
def figure_blocks(content: dict) -> list[dict]:
    return [b for b in content.get("blocks", []) if b.get("type") == "figure"]


def measure_images(content: dict, base_dir: Path) -> dict:
    dims = {}
    for b in figure_blocks(content):
        src = b["src"]
        if src in dims or re.match(r"^https?://", src, re.I):
            continue
        p = base_dir / src
        if not p.exists():
            raise FileNotFoundError(f"figure image not found: {p}")
        with Image.open(p) as im:
            dims[src] = im.size
    return dims


def is_gif_src(src: str) -> bool:
    return str(src).lower().split("?")[0].endswith(".gif")


def compress_image(path: Path) -> bytes:
    """Flatten transparency onto white, cap width at MAX_W, save optimized progressive JPEG."""
    with Image.open(path) as im:
        if im.mode in ("RGBA", "LA", "P"):
            rgba = im.convert("RGBA")
            bg = Image.new("RGB", rgba.size, (255, 255, 255))
            bg.paste(rgba, mask=rgba.split()[-1])
            im = bg
        else:
            im = im.convert("RGB")
        if im.width > MAX_W:
            h = round(im.height * MAX_W / im.width)
            im = im.resize((MAX_W, h), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=JPEG_QUALITY, optimize=True, progressive=True)
        return buf.getvalue()


def build_embedded_images(content: dict, base_dir: Path, work_dir: Path) -> tuple[dict, dict, dict]:
    work_dir.mkdir(parents=True, exist_ok=True)
    uris, blobs, names = {}, {}, {}
    used = set()
    for b in figure_blocks(content):
        src = b["src"]
        if src in uris:
            continue
        if re.match(r"^https?://", src, re.I):
            names[src] = src
            continue
        stem = Path(src).stem or "image"
        gif_mode = is_gif_src(src) or b.get("gif")
        ext = "gif" if gif_mode else "jpg"
        name = f"{stem}.{ext}"
        k = 2
        while name.lower() in used:
            name = f"{stem}-{k}.{ext}"
            k += 1
        used.add(name.lower())
        if gif_mode:
            data = (base_dir / src).read_bytes()
            ext_uri = "data:image/gif;base64,"
        else:
            data = compress_image(base_dir / src)
            ext_uri = "data:image/jpeg;base64,"
        blobs[src] = data
        names[src] = name
        (work_dir / name).write_bytes(data)
        uris[src] = ext_uri + base64.b64encode(data).decode("ascii")
    return uris, blobs, names


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
FORBIDDEN = [
    (r"<style\b", "<style>"), (r"<script\b", "<script>"), (r"<link\b", "<link>"), (r"<iframe\b", "<iframe>"),
    (r"<canvas\b", "<canvas>"), (r"<svg\b", "<svg>"), (r"<video\b", "<video>"), (r"<audio\b", "<audio>"),
    (r"<div\b", "<div>"), (r"\sclass\s*=", "class="), (r"\sid\s*=", "id="), (r"position\s*:", "position:"),
    (r"(?<!text-)transform\s*:", "transform:"), (r"var\(--", "var(--"), (r"::", "::"),
    (r"linear-gradient|radial-gradient", "gradient"), (r"display\s*:\s*flex", "display:flex"),
    (r"display\s*:\s*grid", "display:grid"), (r"float\s*:", "float:"), (r"@media", "@media"),
    (r"@keyframes", "@keyframes"), (r"\sonclick\s*=", "onclick="), (r"javascript\s*:", "javascript:"),
]


def validate_fragment(fragment: str, img_count: int) -> dict:
    from html.parser import HTMLParser
    problems = [name for pat, name in FORBIDDEN if re.search(pat, fragment, re.I)]
    if problems:
        raise SystemExit("WeChat fragment contains forbidden tokens: " + repr(problems))
    n = len(re.findall(r"<img\b", fragment))
    if n < img_count:
        raise SystemExit(f"expected at least {img_count} images, found {n}")
    bad = [m[:80] for m in re.findall(r'<img[^>]+src="([^"]*)"', fragment) if not (m.startswith("data:image/") or m.startswith("https://"))]
    if bad:
        raise SystemExit("non-embedded image src: " + repr(bad))
    naked = re.findall(r"<(?:p|section|img|h3|blockquote|table|tr|td)\b(?![^>]*\bstyle=)[^>]*>", fragment)
    if naked:
        raise SystemExit("tags without inline style: " + repr(naked[:5]))

    class LeafCheck(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.stack = []
            self.leaf_depth = 0
            self.leaves = 0
            self.unwrapped = []

        def handle_starttag(self, tag, attrs):
            ad = dict(attrs)
            is_l = (tag == "span" and "leaf" in ad)
            if is_l:
                self.leaf_depth += 1
                self.leaves += 1
            self.stack.append((tag, is_l))

        def handle_endtag(self, tag):
            for i in range(len(self.stack) - 1, -1, -1):
                if self.stack[i][0] == tag:
                    for _, il in self.stack[i:]:
                        if il:
                            self.leaf_depth -= 1
                    del self.stack[i:]
                    break

        def handle_data(self, data):
            txt = data.strip()
            if txt and re.search(r"[一-鿿]", txt) and self.leaf_depth == 0:
                self.unwrapped.append(txt[:20])

    chk = LeafCheck()
    chk.feed(fragment)
    warnings = []
    if re.search(r"[一-鿿]", fragment) and chk.leaves == 0:
        raise SystemExit("Fragment lacks <span leaf> wrappers (WeChat paste will drop styles)")
    if chk.unwrapped:
        warnings.append(f"{len(chk.unwrapped)} unwrapped text nodes: {chk.unwrapped[:5]}")
    return {"span_leaf": chk.leaves, "warnings": warnings}


# ---------------------------------------------------------------------------
# One-click-copy page (page chrome uses classes ONLY outside #wx-article)
# ---------------------------------------------------------------------------
PAGE_HEAD = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>公众号一键复制版｜__TITLE__</title>
<style>
:root{color-scheme:light}
*{box-sizing:border-box}
body{margin:0;background:#e9e1d2;color:#1b1917;font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;line-height:1.7}
.bar{position:sticky;top:0;z-index:50;background:rgba(255,253,248,.95);border-bottom:1px solid #e4d8c2}
.bar-in{max-width:1000px;margin:0 auto;padding:12px 20px;display:flex;flex-wrap:wrap;align-items:center;gap:10px 10px}
.brand{font-weight:800;font-size:15px;letter-spacing:.4px;margin-right:auto;line-height:1.35}
.brand small{display:block;font-weight:500;font-size:12px;color:#80766a;letter-spacing:0}
button{font:inherit;font-size:13.5px;font-weight:700;border-radius:999px;padding:9px 16px;cursor:pointer;border:1px solid #d9ccb6;background:#fffdf8;color:#2c2824}
button:hover{border-color:#b8a98f}
button.primary{background:#ff5a2d;border-color:#ff5a2d;color:#fff;box-shadow:0 6px 16px rgba(255,90,45,.28)}
button.primary:hover{background:#e84c20}
button:active{transform:translateY(1px)}
.status{width:100%;font-size:13px;line-height:1.7;padding:2px 0 0;color:#2f6b4f;display:none}
.status.show{display:block}
.status.warn{color:#b3421c}
.stage{max-width:1000px;margin:0 auto;padding:26px 20px 60px}
.brief{background:#fffdf8;border:1px solid #e4d8c2;border-radius:16px;padding:20px 22px;margin-bottom:16px;box-shadow:0 10px 30px rgba(60,42,15,.06)}
.brief-h{font-size:13px;letter-spacing:2px;color:#80766a;margin:0 0 10px;font-weight:800}
.brief-row{display:grid;grid-template-columns:56px 1fr;gap:12px;padding:10px 0;border-top:1px dashed #e7dcc8}
.brief-row:first-of-type{border-top:0}
.brief-k{font-size:12px;font-weight:800;color:#d8431b;letter-spacing:1px;padding-top:3px}
.brief p{margin:0;font-size:14.5px;color:#2c2824}
.brief .ttl{font-weight:800;font-size:16px;color:#1b1917;line-height:1.65}
.covers{display:flex;gap:14px;flex-wrap:wrap;align-items:flex-end}
.covers figure{margin:0}
.covers img{display:block;border-radius:8px;border:1px solid #e4d8c2;max-width:100%;height:auto}
.covers .w{width:250px}.covers .s{width:100px}
.covers figcaption{font-size:11.5px;color:#80766a;margin-top:5px;line-height:1.6}
.steps{margin-top:12px;border-top:1px solid #eee4d3;padding-top:10px;font-size:13px;color:#5b5246}
.steps summary{cursor:pointer;font-weight:700;color:#3b342c;outline-offset:3px}
.steps ol{margin:8px 0 0;padding-left:20px}
.steps li{margin-bottom:5px}
.steps code{background:#f1e8d8;padding:1px 5px;border-radius:4px;font-size:12px}
.note{font-size:12.5px;color:#7d7365;margin:0 4px 10px;line-height:1.7;text-align:center}
.sheet{background:#fffdf8;max-width:677px;margin:0 auto;padding:30px 26px 34px;border-radius:14px;border:1px solid #e4d8c2;box-shadow:0 20px 50px rgba(60,42,15,.12)}
.sheet ::selection{background:#ffcd48;color:#1b1917}
@media (max-width:640px){
  .bar-in{padding:10px 14px}.brand{width:100%;margin:0 0 2px}
  .stage{padding:16px 12px 40px}
  .brief{padding:16px 14px;border-radius:14px}
  .brief-row{grid-template-columns:44px 1fr;gap:8px}
  .covers .w{width:200px}.covers .s{width:76px}
  .sheet{padding:20px 16px 26px;border-radius:12px}
}
@media print{.bar,.brief,.note{display:none} body{background:#fff} .stage{padding:0;max-width:none} .sheet{border:0;box-shadow:none;max-width:none;padding:0}}
</style>
</head>
<body>
<div class="bar">
  <div class="bar-in">
    <div class="brand">公众号一键复制版<small>正文 = 纯内联样式 + 内嵌图片，粘进公众号编辑器不丢版式</small></div>
    <button id="btn-copy" class="primary" type="button">复制正文（含__IMG_COUNT__张图）</button>
    <button id="btn-title" type="button">复制标题</button>
    <button id="btn-summary" type="button">复制摘要</button>
    <button id="btn-select" type="button">仅选中正文</button>
    <div id="status" class="status" role="status" aria-live="polite"></div>
  </div>
</div>
<main class="stage">
  <section class="brief">
    <p class="brief-h">发布信息（不在复制范围内）</p>
    <div class="brief-row"><span class="brief-k">标题</span><p id="title-text" class="ttl">__TITLE__</p></div>
    <div class="brief-row"><span class="brief-k">摘要</span><p id="summary-text">__SUMMARY__</p></div>
    <div class="brief-row"><span class="brief-k">封面</span>
      <div class="covers">__COVERS__</div>
    </div>
    <details class="steps" open>
      <summary>使用步骤（3 步）</summary>
      <ol>
        <li>公众号后台新建图文：用上方按钮复制并填写<strong>标题</strong>、<strong>摘要</strong>，上传<strong>封面</strong>（头图 2.35:1，分享卡片 1:1）。</li>
        <li>点橙色按钮「复制正文（含 __IMG_COUNT__ 张图）」。若浏览器拦截，改点「仅选中正文」，再按 <strong>Ctrl+C</strong>（Mac 用 ⌘+C）。</li>
        <li>切到公众号编辑器<strong>正文区</strong>，<strong>Ctrl+V</strong> 粘贴。图片会从剪贴板自动转存到公众号素材库，等 __IMG_COUNT__ 张图全部显示后再保存 / 预览。</li>
      </ol>
      <p style="margin:8px 0 0;color:#8a8072">正文已去掉 <code>&lt;style&gt;</code>、class、脚本、定位和伪元素，只保留公众号认的内联样式；标题、摘要、头图不在正文里，需在后台单独填写。若粘贴后图片没有自动上传（少见），删掉空白图位，用编辑器「图片」按钮按顺序上传 <code>_work/wechat-images/</code> 里的 __IMG_COUNT__ 张 JPG（文件名与正文图片一一对应）即可。</p>
    </details>
  </section>
  <p class="note">↓ 以下方框内是复制范围：全文 + __IMG_COUNT__ 张图（文字、图注、来源说明都在内），已内嵌图片数据</p>
  <div id="wx-article" class="sheet">
__FRAGMENT__
  </div>
  <p class="note" style="margin-top:16px">__FOOTER_NOTE__</p>
</main>
<script>
(function () {
  var article = document.getElementById('wx-article');
  var statusEl = document.getElementById('status');
  var imgCount = article.querySelectorAll('img').length;
  var timer = null;
  function say(msg, warn) {
    statusEl.textContent = msg;
    statusEl.className = 'status show' + (warn ? ' warn' : '');
    clearTimeout(timer);
    timer = setTimeout(function () { statusEl.className = 'status'; }, 9000);
  }
  function selectArticle() {
    var range = document.createRange();
    range.selectNodeContents(article);
    var sel = window.getSelection();
    sel.removeAllRanges();
    sel.addRange(range);
    return range;
  }
  function legacyCopyText(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.top = '-1000px';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (e) {}
    document.body.removeChild(ta);
    return ok;
  }
  function copyText(text, label) {
    function done(ok) {
      if (ok) { say('已复制' + label + '：' + text); }
      else { say('复制失败，请手动选中' + label + '复制。', true); }
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { done(true); }, function () { done(legacyCopyText(text)); });
    } else {
      done(legacyCopyText(text));
    }
  }
  async function copyRich() {
    var ok = false;
    selectArticle();
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    if (!ok && navigator.clipboard && window.ClipboardItem) {
      try {
        var html = article.innerHTML;
        var text = article.innerText;
        await navigator.clipboard.write([new ClipboardItem({
          'text/html': new Blob([html], { type: 'text/html' }),
          'text/plain': new Blob([text], { type: 'text/plain' })
        })]);
        ok = true;
      } catch (e) { ok = false; }
    }
    if (ok) {
      say('已复制正文（含 ' + imgCount + ' 张图）。切到公众号编辑器正文区，按 Ctrl+V（Mac 用 ⌘+V）；图片会自动上传，等全部显示后再保存。');
    } else {
      say('浏览器拦截了自动复制：正文已选中，请直接按 Ctrl+C（Mac 用 ⌘+C）。', true);
    }
  }
  document.getElementById('btn-copy').addEventListener('click', copyRich);
  document.getElementById('btn-title').addEventListener('click', function () {
    copyText(document.getElementById('title-text').textContent.trim(), '标题');
  });
  document.getElementById('btn-summary').addEventListener('click', function () {
    copyText(document.getElementById('summary-text').textContent.trim(), '摘要');
  });
  document.getElementById('btn-select').addEventListener('click', function () {
    selectArticle();
    say('已选中正文，请按 Ctrl+C（Mac 用 ⌘+C）复制，再到公众号编辑器正文区 Ctrl+V。');
  });
})();
</script>
</body>
</html>
"""


def _copy_cover(src: str | None, base_dir: Path, out_dir: Path) -> tuple[str | None, tuple[int, int] | None]:
    if not src:
        return None, None
    p = base_dir / src
    if not p.exists():
        return None, None
    name = p.name
    target = out_dir / name
    try:
        if p.resolve() != target.resolve():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)
    except OSError:
        pass
    with Image.open(p) as im:
        size = im.size
    return name, size


def covers_html(content: dict, base_dir: Path, out_dir: Path) -> str:
    figs = []
    wide = _copy_cover(content.get("cover_wide"), base_dir, out_dir)
    square = _copy_cover(content.get("cover_square"), base_dir, out_dir)
    if wide[0]:
        figs.append(
            f'<figure><img class="w" src="{attr(wide[0])}" alt="公众号头图 2.35:1 封面">'
            f'<figcaption>头图 2.35:1 · <code>{esc(wide[0])}</code> · {wide[1][0]}×{wide[1][1]}</figcaption></figure>'
        )
    if square[0]:
        figs.append(
            f'<figure><img class="s" src="{attr(square[0])}" alt="分享卡片 1:1 封面">'
            f'<figcaption>分享卡片 1:1 · <code>{esc(square[0])}</code> · {square[1][0]}×{square[1][1]}</figcaption></figure>'
        )
    if not figs:
        return '<p style="font-size:13px;color:#8a8072">未找到封面文件：请在后台手动上传 2.35:1 头图与 1:1 分享封面。</p>'
    return "".join(figs)


def build_paste_page(content: dict, base_dir: Path, out_dir: Path) -> tuple[str, dict]:
    dims = measure_images(content, base_dir)
    work_dir = out_dir / "_work" / "wechat-images"
    uris, blobs, names = build_embedded_images(content, base_dir, work_dir)
    theme = content.get("_resolved_theme") or get_theme_for(content)[0]
    fragment = render_fragment(content, lambda src: uris.get(src, src), dims, theme)
    n_embedded = len(re.findall(r'src="data:image/', fragment))
    vinfo = validate_fragment(fragment, n_embedded)
    stats_img_count = len(re.findall(r"<img\b", fragment))
    page = PAGE_HEAD
    page = page.replace("__TITLE__", esc(content.get("title", "")))
    page = page.replace("__SUMMARY__", esc(content.get("summary", "")))
    page = page.replace("__IMG_COUNT__", str(stats_img_count))
    page = page.replace("__COVERS__", covers_html(content, base_dir, out_dir))
    footer_note = content.get("footer_note") or (content.get("author", "") + " · 公众号图文发布").strip(" ·")
    page = page.replace("__FOOTER_NOTE__", esc(footer_note))
    page = page.replace("__FRAGMENT__", fragment)  # last: fragment text must never be re-scanned for placeholders
    stats = {
        "images": stats_img_count,
        "raw_kb": round(sum(len(v) for v in blobs.values()) / 1024),
        "fragment_chars": len(fragment),
        "image_files": names, "validation": vinfo, "theme": theme["id"], "theme_name": theme["name"],
    }
    return page, stats


# ---------------------------------------------------------------------------
# Markdown
# ---------------------------------------------------------------------------
def md_inline(s: str) -> str:
    return re.sub(r"==(.+?)==", r"<mark>\1</mark>", str(s))


def render_md_block(b: dict) -> str:
    kind = b.get("type")
    if kind in ("p", "lead"):
        return md_inline(b["text"])
    if kind == "h2":
        return f"## {b.get('num', '')}｜{b['title']}" if b.get("num") else f"## {b['title']}"
    if kind == "quote":
        lines = "  \n".join("> " + ln for ln in str(b["text"]).split("\n"))
        src = f"\n>\n> {b['source']}" if b.get("source") else ""
        return f"{lines}{src}"
    if kind == "key":
        return f"> **{b.get('label', '划重点')}｜** {md_inline(b['text'])}"
    if kind == "bullets":
        return "\n".join(f"- {md_inline(x)}" for x in b.get("items", []))
    if kind == "steps":
        return "\n".join(f"{i}. {md_inline(x)}" for i, x in enumerate(b.get("items", []), 1))
    if kind == "figure":
        alt = b.get("alt") or plain_alt(b.get("caption", ""))
        prefix = "[GIF] " if is_gif_src(b["src"]) else ""
        out = f"![{prefix}{alt}]({b['src']})"
        if b.get("caption"):
            out += f"\n\n*▲ {b['caption']}*"
        return out
    if kind == "h3":
        return "### " + b["text"]
    if kind == "code":
        lines = b.get("lines") or str(b.get("text", "")).split("\n")
        return "```\n" + "\n".join(lines) + "\n```"
    if kind == "note":
        return f"> **{b.get('label', '提示')}｜** {b['text']}"
    if kind == "pitfall":
        return f"**{b.get('num', '')} {b.get('title', '')}**\n\n{b.get('body') or b.get('text', '')}" + (f"\n\n**怎么绕开**：{b['fix']}" if b.get("fix") else "")
    if kind == "stats":
        return "\n".join(f"- **{i.get('value') if isinstance(i, dict) else i[0]}** {i.get('label') if isinstance(i, dict) else i[1]}" for i in b.get("items", []))
    if kind == "compare":
        be, af = b.get("before", {}), b.get("after", {})
        return f"- {be.get('title', '')}：{be.get('value', '')}（{be.get('text', '')}）\n- {af.get('title', '')}：{af.get('value', '')}（{af.get('text', '')}）"
    if kind == "table":
        hs = b.get("headers", [])
        lines = ["| " + " | ".join(hs) + " |", "| " + " | ".join(["---"] * len(hs)) + " |"]
        for r in b.get("rows", []):
            lines.append("| " + " | ".join(str(x) for x in r) + " |")
        return "\n".join(lines)
    if kind == "toc":
        return "\n".join(f"{i}. {x}" for i, x in enumerate(b.get("items", []), 1))
    if kind == "cta":
        return (f"我是 {b['author']}。\n\n" if b.get("author") else "") + (b.get("text") or b.get("question") or "") + "\n\n点赞 · 在看 · 转发"
    if kind in ("product", "badge"):
        tags = b.get("tags") or []
        tag_str = "  ".join(f"`{x}`" for x in tags) if isinstance(tags, list) else str(tags)
        return f"**{b.get('sub') or '产品推荐'}｜{b.get('title') or b.get('name', '')} {b.get('price', '')}**\n\n{tag_str}\n\n{b.get('desc') or b.get('text', '')}"
    if kind == "divider":
        return "---"
    if kind == "end":
        return "*· 全文完 ·*"
    raise ValueError(kind)


def build_md(content: dict) -> str:
    fm = (
        "---\n"
        f"title: {json.dumps(content.get('title', ''), ensure_ascii=False)}\n"
        f"summary: {json.dumps(content.get('summary', ''), ensure_ascii=False)}\n"
        f"author: {json.dumps(content.get('author', ''), ensure_ascii=False)}\n"
        f"original_author: {json.dumps(content.get('original_author', ''), ensure_ascii=False)}\n"
        f"wechat_cover: {json.dumps(content.get('cover_wide', '封面-公众号-2.35x1.jpg'), ensure_ascii=False)}\n"
        f"wechat_cover_square: {json.dumps(content.get('cover_square', '封面-公众号-1x1.jpg'), ensure_ascii=False)}\n"
        f"header_image: {json.dumps(content.get('header_image', ''), ensure_ascii=False)}\n"
        "---\n\n"
    )
    parts = []
    if content.get("header_image"):
        parts.append(f"![{content.get('cover_alt') or content.get('title', '')}]({content['header_image']})")
    parts.append(f"> **摘要｜** {content.get('summary', '')}")
    for b in content.get("blocks", []):
        parts.append(render_md_block(b))
    if content.get("sources"):
        parts.append("---\n\n### " + content.get("sources_title", "参考资料与说明") + "\n\n" + "\n\n".join(f"- {s}" for s in content["sources"]))
    sign = f"{content.get('author', '')} · {content.get('date', '')}".strip(" ·")
    if sign:
        parts.append(f"*{sign}*")
    return fm + "\n\n".join(parts) + "\n"


# ---------------------------------------------------------------------------
# Reading HTML (standalone; uses <style> + classes, NOT for pasting)
# ---------------------------------------------------------------------------
READING_CSS = r"""
:root{--paper:#fffdf8;--ink:#1b1917;--body:#2c2824;--muted:#80766a;--line:#e7ddca;--cream:#f6efe1;--orange:#ff5a2d;--orange-dark:#d8431b;--gold:#ffcd48;--teal:#0f666a;--dark:#171614;--serif:"Noto Serif SC","Source Han Serif SC","Songti SC","STSong","SimSun",serif;--sans:"Noto Sans SC","Source Han Sans SC","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;color:var(--ink);font-family:var(--sans);background-color:#ece4d4;background-image:radial-gradient(rgba(120,100,70,.18) 1px,transparent 1.2px);background-size:24px 24px;line-height:1.9;-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
::selection{background:var(--gold);color:#1b1917}
.progress{position:fixed;top:0;left:0;right:0;height:3px;z-index:99;pointer-events:none;background:transparent}
.progress i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--orange),var(--gold));border-radius:0 3px 3px 0;transition:width .08s linear}
.paper{max-width:760px;margin:0 auto;background:var(--paper);box-shadow:0 30px 80px rgba(60,42,15,.16);position:relative}
@media(min-width:820px){.paper{margin:32px auto 56px;border-radius:20px;overflow:hidden}}
.wx{padding-bottom:8px}.cover{margin:0;background:#0b1017}.cover img{display:block;width:100%;height:auto}.inner{padding:0 54px}
.head{padding:42px 0 6px}.kicker{display:inline-flex;align-items:center;gap:9px;font-size:13px;font-weight:800;letter-spacing:2.5px;color:var(--orange-dark)}
.kicker::before{content:"";width:5px;height:16px;border-radius:2px;background:var(--orange)}
h1{font-family:var(--serif);font-weight:900;font-size:clamp(29px,4.6vw,40px);line-height:1.36;letter-spacing:-.2px;margin:18px 0;color:var(--ink)}
h1>span{display:block}h1 .t2{color:#39332d}h1 .accent{color:var(--orange-dark)}
.meta{display:flex;flex-wrap:wrap;align-items:center;gap:6px 8px;font-size:13px;color:var(--muted);padding:0 0 22px;border-bottom:1px solid var(--line)}
.meta b{font-weight:700;color:#3e3730}.meta .dot{opacity:.5}
.digest{position:relative;margin:24px 0 6px;padding:18px 20px 17px;background:#f7f1e4;border:1px solid #eadfc8;border-radius:16px}
.digest-tag{display:inline-block;background:var(--ink);color:var(--gold);font-size:11.5px;font-weight:800;letter-spacing:2px;padding:4px 9px 3px;border-radius:6px;margin-bottom:9px}
.digest p{margin:0;font-size:15px;line-height:1.85;color:#3b342c;text-align:justify}
.copy{padding-top:12px}.copy>p{font-size:17px;line-height:2.02;letter-spacing:.2px;color:var(--body);margin:0 0 24px;text-align:justify;overflow-wrap:break-word}
.copy>p.lead{font-size:20px;line-height:1.85;font-weight:700;color:var(--ink);margin-bottom:22px}
.copy>p strong,.copy>p.lead strong{font-weight:700;color:#141210;background:linear-gradient(180deg,transparent 64%,rgba(255,205,72,.62) 64%);padding:0 1px;-webkit-box-decoration-break:clone;box-decoration-break:clone}
.copy mark{background:linear-gradient(180deg,transparent 55%,rgba(255,205,72,.8) 55%);color:inherit;padding:0 2px}
.copy h2{display:flex;align-items:center;gap:13px;margin:56px 0 24px;padding-top:6px;font-family:var(--serif);font-weight:900;font-size:clamp(23px,3.1vw,27px);line-height:1.45;color:var(--ink)}
.sec-num{flex:none;display:inline-flex;align-items:center;justify-content:center;min-width:40px;height:28px;padding:0 8px;border-radius:8px;background:var(--ink);color:var(--gold);font-family:var(--sans);font-size:13.5px;font-weight:900;letter-spacing:1px;transform:translateY(1px)}
.sec-title{flex:1;min-width:0}
.pull{position:relative;margin:34px 0;padding:30px 32px 26px;background:var(--dark);color:#fff8ea;border-radius:20px;overflow:hidden;box-shadow:0 16px 36px rgba(23,22,20,.18)}
.pull::before{content:"\201C";position:absolute;right:24px;top:-12px;font-family:Georgia,"Times New Roman",serif;font-size:150px;line-height:1;color:rgba(255,205,72,.13);pointer-events:none}
.pull::after{content:"";position:absolute;left:0;top:0;bottom:0;width:5px;background:linear-gradient(180deg,var(--orange),var(--gold))}
.pull p{position:relative;z-index:1;margin:0;font-family:var(--serif);font-weight:700;font-size:clamp(19px,2.5vw,23px);line-height:1.68;color:#fff8ea;letter-spacing:.2px}
.pull .hl{color:var(--gold)}.pull cite{display:block;margin-top:14px;position:relative;z-index:1;font-style:normal;font-family:var(--sans);font-size:13.5px;font-weight:500;color:#bdb4a3}
.key{margin:32px 0;padding:18px 22px;background:#fff4dc;border:1px solid #f3dfb4;border-left:5px solid var(--orange);border-radius:6px 16px 16px 6px}
.key-label{display:inline-block;font-size:11.5px;font-weight:900;letter-spacing:2px;color:#fff;background:var(--orange-dark);padding:3px 8px 2px;border-radius:5px;margin-bottom:8px}
.key p{margin:0;font-size:16.5px;line-height:1.9;font-weight:700;color:#2a2117;text-align:justify}.key strong{color:var(--orange-dark)}
.dots{list-style:none;margin:2px 0 26px;padding:0}.dots li{position:relative;font-size:17px;line-height:1.95;color:var(--body);padding-left:24px;margin-bottom:10px;text-align:justify}
.dots li::before{content:"";position:absolute;left:3px;top:13px;width:8px;height:8px;border-radius:50%;background:var(--orange)}
.dots strong{font-weight:700;color:#141210;background:linear-gradient(180deg,transparent 64%,rgba(255,205,72,.62) 64%);padding:0 1px;-webkit-box-decoration-break:clone;box-decoration-break:clone}
.steps{list-style:none;counter-reset:step;margin:4px 0 30px;padding:0;display:grid;gap:12px}
.steps li{counter-increment:step;position:relative;padding:16px 20px 16px 64px;background:#f7f1e4;border:1px solid #eadfc8;border-radius:16px;font-size:16.5px;line-height:1.8;font-weight:600;color:#2b251e}
.steps li::before{content:counter(step,decimal-leading-zero);position:absolute;left:18px;top:50%;transform:translateY(-50%);width:34px;height:34px;border-radius:50%;background:var(--ink);color:var(--gold);font-size:13px;font-weight:900;display:flex;align-items:center;justify-content:center}
.steps strong{font-weight:800;color:#141210}
.fig{margin:30px 0;text-align:center}.fig img{display:block;width:100%;height:auto}.fig.art img{border-radius:16px;box-shadow:0 12px 30px rgba(50,35,10,.12);border:1px solid rgba(120,100,70,.10)}
.fig.shot{max-width:540px;margin-left:auto;margin-right:auto}.fig.shot img{border-radius:18px;border:1px solid #e5dccb;box-shadow:0 10px 28px rgba(50,35,10,.08)}
.fig.poster{max-width:390px;margin-left:auto;margin-right:auto;margin-top:38px}.fig.poster img{border-radius:20px;box-shadow:0 18px 40px rgba(20,15,5,.22)}
.fig figcaption{margin-top:13px;font-size:13px;line-height:1.72;color:var(--muted);letter-spacing:.1px;padding:0 10px;text-align:center}
.endmark{display:flex;align-items:center;justify-content:center;gap:14px;margin:40px 0 6px;color:#a09684;font-size:12.5px;letter-spacing:4px}
.endmark::before,.endmark::after{content:"";height:1px;width:46px;background:linear-gradient(90deg,transparent,#d8ccb7)}.endmark::after{transform:scaleX(-1)}
.foot{padding:8px 0 30px}.source-box{margin-top:26px;padding:22px 24px 18px;background:#f4eee1;border:1px solid #e8dcc7;border-radius:16px}
.source-box h3{display:flex;align-items:center;gap:8px;margin:0 0 10px;font-size:13px;font-weight:800;letter-spacing:1.2px;color:#5a5145}.source-box h3 span{width:4px;height:13px;border-radius:2px;background:var(--orange)}
.source-box p{margin:0 0 8px;font-size:12.5px;line-height:1.85;color:#746a5c;text-align:left;overflow-wrap:break-word;word-break:break-word}.source-box p:last-child{margin-bottom:0}
.share-line{display:flex;align-items:center;justify-content:center;gap:16px;margin:34px 0 14px;color:#a59b8b;font-size:13px;letter-spacing:2px}
.share-line i{width:3px;height:3px;border-radius:50%;background:#c9beab}.sign{text-align:center;font-size:12px;color:#b0a695;letter-spacing:1.5px}
@media(max-width:680px){.inner{padding:0 22px}.head{padding-top:30px}h1{margin:15px 0}.digest{padding:15px 16px 14px;border-radius:14px}.digest p{font-size:14.5px}.copy>p{font-size:16.5px;line-height:1.95;margin-bottom:21px}.copy>p.lead{font-size:18.5px}.copy h2{margin:44px 0 20px;gap:10px}.sec-num{min-width:36px;height:25px;font-size:12.5px;border-radius:7px}.pull{padding:25px 22px 22px 26px;border-radius:18px;margin:28px 0}.key{padding:16px 17px;margin:28px 0}.key p{font-size:15.5px}.fig{margin:24px 0}.fig.shot{max-width:100%}.fig figcaption{font-size:12.5px;padding:0 2px}.dots li{font-size:16.5px}.steps li{padding:14px 16px 14px 56px;font-size:15.5px}.steps li::before{left:14px;width:31px;height:31px;font-size:12px}.source-box{padding:18px 17px 14px}.fig.poster{max-width:330px}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}.progress i{transition:none}}
@media print{body{background:#fff}.progress,.share-line,.endmark{display:none}.paper{box-shadow:none;margin:0;max-width:none;border-radius:0}.pull{box-shadow:none}}
"""
READING_JS = r"""(function(){var bar=document.getElementById('bar');var paper=document.querySelector('.paper');if(!bar||!paper)return;var ticking=false;function update(){ticking=false;var rect=paper.getBoundingClientRect();var total=paper.offsetHeight-window.innerHeight;var pct=total>0?-rect.top/total:0;pct=Math.max(0,Math.min(1,pct));bar.style.width=(pct*100).toFixed(2)+'%';}function onScroll(){if(!ticking){ticking=true;window.requestAnimationFrame(update);}}window.addEventListener('scroll',onScroll,{passive:true});window.addEventListener('resize',onScroll);window.addEventListener('load',update);update();})();"""


def render_reading_block(b: dict) -> str:
    kind = b.get("type")
    if kind in ("p", "lead"):
        cls = ' class="lead"' if kind == "lead" else ""
        s = esc(b["text"])
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"==(.+?)==", r"<mark>\1</mark>", s)
        s = re.sub(r"`([^`]+)`", r'<code style="background:#f1ece2;padding:1px 5px;border-radius:4px;font-size:0.9em;">\1</code>', s)
        s = re.sub(r"\+\+(.+?)\+\+", r"<u>\1</u>", s)
        return f"<p{cls}>{s}</p>"
    if kind == "h2":
        num = f'<span class="sec-num">{esc(b.get("num", ""))}</span>' if b.get("num") else ""
        return f'<h2>{num}<span class="sec-title">{esc(b["title"])}</span></h2>'
    if kind == "quote":
        s = esc(b["text"])
        s = re.sub(r"\*\*(.+?)\*\*", r'<span class="hl">\1</span>', s)
        s = "<br>".join(s.split("\n"))
        cite = f"<cite>{esc(b['source'])}</cite>" if b.get("source") else ""
        return f'<blockquote class="pull"><p>{s}</p>{cite}</blockquote>'
    if kind == "key":
        s = esc(b["text"])
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"==(.+?)==", r"<mark>\1</mark>", s)
        return f'<aside class="key"><span class="key-label">{esc(b.get("label", "划重点"))}</span><p>{s}</p></aside>'
    if kind in ("bullets", "steps"):
        def li(x):
            s = esc(x)
            s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
            return re.sub(r"==(.+?)==", r"<mark>\1</mark>", s)
        items = "".join(f"<li>{li(x)}</li>" for x in b.get("items", []))
        if kind == "bullets":
            return f'<ul class="dots">{items}</ul>'
        return f'<ol class="steps">{items}</ol>'
    if kind == "figure":
        style = b.get("style", "art")
        cls = {"art": "fig", "shot": "fig shot", "poster": "fig poster"}.get(style, "fig")
        alt = b.get("alt") or plain_alt(b.get("caption", ""))
        cap = f"<figcaption>{esc(b['caption'])}</figcaption>" if b.get("caption") else ""
        return f'<figure class="{cls}"><img src="{attr(b["src"])}" alt="{attr(alt)}" loading="lazy">{cap}</figure>'
    if kind == "h3":
        return f'<h3 style="font-size:18px;margin:26px 0 12px;">{esc(b["text"])}</h3>'
    if kind == "code":
        lines = b.get("lines") or str(b.get("text", "")).split("\n")
        code_txt = html_lib.escape("\n".join(lines))
        if b.get("theme") == "light" or b.get("tone") == "light":
            return f'<pre style="background:#F5F6F8;color:#1F2937;border:1px solid #E5E7EB;padding:16px;border-radius:10px;overflow-x:auto;white-space:pre;font-size:13px;line-height:1.75;"><code>{code_txt}</code></pre>'
        return f'<pre style="background:#171614;color:#f5f5f4;padding:16px;border-radius:10px;overflow-x:auto;white-space:pre;font-size:13px;line-height:1.75;"><code>{code_txt}</code></pre>'
    if kind == "note":
        return f'<aside class="key"><span class="key-label">{esc(b.get("label", "提示"))}</span><p>{esc(b["text"])}</p></aside>'
    if kind == "pitfall":
        return f'<aside class="key"><span class="key-label">{esc(b.get("title", "踩坑"))}</span><p>{esc(b.get("body") or b.get("text", ""))}</p>' + (f'<p>怎么绕开：{esc(b["fix"])}</p></aside>' if b.get("fix") else "</aside>")
    if kind == "stats":
        return '<ul class="dots">' + "".join(f'<li>{esc(i.get("value") if isinstance(i, dict) else i[0])} — {esc(i.get("label") if isinstance(i, dict) else i[1])}</li>' for i in b.get("items", [])) + '</ul>'
    if kind == "table":
        hs = b.get("headers", [])
        head = "<tr>" + "".join(f"<th>{esc(h)}</th>" for h in hs) + "</tr>"
        rows = "".join("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>" for r in b.get("rows", []))
        return f'<table style="width:100%;border-collapse:collapse;margin:20px 0;font-size:14px;">{head}{rows}</table>'
    if kind == "compare":
        be, af = b.get("before", {}), b.get("after", {})
        return (f'<div style="display:grid;grid-template-columns:1fr auto 1fr;gap:12px;align-items:center;margin:24px 0;">'
                f'<div style="padding:18px;background:#f7f1e4;border-radius:12px;text-align:center;"><div>{esc(be.get("title",""))}</div><div style="font-size:26px;font-weight:800;">{esc(be.get("value",""))}</div><div>{esc(be.get("text",""))}</div></div>'
                f'<div style="font-weight:800;color:var(--orange);">→</div>'
                f'<div style="padding:18px;background:#171614;color:#ffcd48;border-radius:12px;text-align:center;"><div>{esc(af.get("title",""))}</div><div style="font-size:26px;font-weight:800;">{esc(af.get("value",""))}</div><div>{esc(af.get("text",""))}</div></div></div>')
    if kind == "toc":
        return '<ol class="steps">' + "".join(f'<li>{esc(x)}</li>' for x in b.get("items", [])) + '</ol>'
    if kind in ("product", "badge"):
        tags = b.get("tags") or []
        chips = "".join(f'<span style="display:inline-block;background:#f7f1e4;padding:2px 8px;margin:4px 6px 0 0;border-radius:4px;font-size:12px;">{esc(str(x))}</span>' for x in (tags if isinstance(tags, list) else [tags]))
        return f'<aside class="key"><span class="key-label">{esc(b.get("sub") or "产品推荐")}</span><p style="font-size:18px;font-weight:800;">{esc(b.get("title") or b.get("name", ""))} <span style="color:#d8431b;">{esc(str(b.get("price", "")))}</span></p><p>{chips}</p><p>{esc(b.get("desc") or b.get("text", ""))}</p></aside>'
    if kind == "divider":
        return '<div class="endmark"><span>· · ·</span></div>'
    if kind == "cta":
        return f'<aside class="key"><span class="key-label">互动</span><p>{esc(b.get("text") or b.get("question") or "")}</p></aside>'
    if kind == "end":
        return '<div class="endmark"><span>全文完</span></div>'
    raise ValueError(kind)


def build_reading_html(content: dict) -> str:
    body = "\n".join(render_reading_block(b) for b in content.get("blocks", []))
    sources = "".join(f"<p>{esc(s)}</p>" for s in content.get("sources", []))
    meta = "".join(
        f'<span class="dot">·</span>{esc(k)} <b>{esc(v)}</b>' for k, v in content.get("meta", [])
    )
    cover = ""
    if content.get("header_image"):
        cover = f'<figure class="cover"><img src="{attr(content["header_image"])}" alt="{attr(content.get("cover_alt") or content.get("title", ""))}"></figure>'
    if content.get("title_html"):
        title_html = content["title_html"]
    elif content.get("title_lines"):
        cls = ["t1", "t2", "t3", "t3"]
        title_html = "".join(f'<span class="{cls[min(i, 3)]}">{ln}</span>' for i, ln in enumerate(content["title_lines"]))
    else:
        title_html = f'<span class="t1">{esc(content.get("title", ""))}</span>'
    share = content.get("share_line", "点赞 · 在看 · 转发")
    share_html = ""
    if share:
        share_html = '<div class="share-line">' + "<i></i>".join(f"<span>{esc(x.strip())}</span>" for x in share.split("·")) + "</div>"
    sign = f'{content.get("author", "")} · {content.get("date", "")}'.strip(" ·")
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(content.get("title", ""))}</title>
<meta name="description" content="{attr(content.get("summary", ""))}">
<meta name="author" content="{attr(content.get('author', ''))}">
<meta property="og:type" content="article">
<meta property="og:title" content="{attr(content.get('title', ''))}">
<meta property="og:description" content="{attr(content.get('summary', ''))}">
<style>
{READING_CSS}
</style>
</head>
<body>
<div class="progress" aria-hidden="true"><i id="bar"></i></div>
<main class="paper">
<article class="wx">
  {cover}
  <div class="inner">
    <header class="head">
      <div class="kicker">{esc(content.get("kicker", ""))}</div>
      <h1>{title_html}</h1>
      <div class="meta">{meta}</div>
      <div class="digest">
        <span class="digest-tag">摘要</span>
        <p>{esc(content.get("summary", ""))}</p>
      </div>
    </header>
    <section class="copy">
{body}
    </section>
    <footer class="foot">
      <div class="source-box">
        <h3><span></span>{esc(content.get("sources_title", "参考资料与说明"))}</h3>
        {sources}
      </div>
      {share_html}
      <div class="sign">{esc(sign)}</div>
    </footer>
  </div>
</article>
</main>
<script>
{READING_JS}
</script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# 发布信息.md
# ---------------------------------------------------------------------------
def img_size(base_dir: Path, src: str) -> str:
    try:
        with Image.open(base_dir / src) as im:
            return f"{im.width}×{im.height}"
    except Exception:
        return "—"


def build_publish_md(content: dict, base_dir: Path) -> str:
    title, summary = content.get("title", ""), content.get("summary", "")
    L = []
    th_name = content.get("_resolved_theme", {}).get("name", content.get("theme", "auto"))
    L.append(f"# 发布信息｜{title}\n")
    L.append(f"- 排版主题：{th_name}\n")
    L.append("## 一、标题\n")
    L.append(f"**主标题（{len(title)} 字）**\n")
    L.append(f"> {title}\n")
    alt_titles = content.get("alt_titles", [])
    if alt_titles:
        L.append("**备选标题**\n")
        for i, t in enumerate(alt_titles, 1):
            L.append(f"{i}. {t}（{len(t)} 字）")
        L.append("")
    L.append("## 二、摘要\n")
    L.append(f"**主摘要（{len(summary)} 字，微信上限 120 字）**\n")
    L.append(f"> {summary}\n")
    alt_sum = content.get("alt_summaries", [])
    if alt_sum:
        L.append("**备选摘要**\n")
        for s in alt_sum:
            L.append(f"- {s}")
        L.append("")
    L.append("## 三、作者与来源\n")
    if content.get("original_author"):
        L.append(f"- 原文作者：{content['original_author']}")
    if content.get("original_title"):
        L.append(f"- 原文：{content['original_title']}")
    L.append(f"- 中文解读 / 署名：{content.get('author', '')}（发布时可替换为你的公众号名称）")
    L.append(f"- 日期：{content.get('date', '')}")
    L.append(f"- 发布字段参考：{'；'.join(f'{k}：{v}' for k, v in content.get('meta', []))}\n")
    L.append("## 四、封面与配图\n")
    L.append("**公众号封面**\n")
    L.append("| 用途 | 文件 | 尺寸 |\n| --- | --- | --- |")
    if content.get("cover_wide"):
        L.append(f"| 公众号头图（2.35:1） | `{content['cover_wide']}` | {img_size(base_dir, content['cover_wide'])} |")
    if content.get("cover_square"):
        L.append(f"| 分享卡片 / 次图（1:1） | `{content['cover_square']}` | {img_size(base_dir, content['cover_square'])} |")
    L.append("")
    figs = figure_blocks(content)
    if figs:
        L.append(f"**正文配图顺序（共 {len(figs)} 张，按文中出现顺序）**\n")
        L.append("| # | 文件 | 风格 | 尺寸 | 图注 / 内容 |\n| --- | --- | --- | --- | --- |")
        for i, f in enumerate(figs, 1):
            cap = str(f.get("caption", "")).replace("|", "／").replace("\n", " ")
            L.append(f"| {i} | `{f['src']}` | {f.get('style', 'art')} | {img_size(base_dir, f['src'])} | {cap} |")
        L.append("")
    L.append("## 五、文件与发布方式\n")
    L.append("| 文件 | 说明 |\n| --- | --- |")
    L.append("| `公众号一键复制版.html` | **发公众号用这个。** 打开后点「复制正文（含N张图）」，到公众号编辑器正文区 Ctrl+V。正文纯内联样式、图片 base64 内嵌。 |")
    L.append("| `文章.html` | 阅读版网页，适合预览或原文落地页；依赖 `<style>` 与 class，**不要**直接全选复制到公众号。 |")
    L.append("| `文章.md` | 带 YAML frontmatter，适合归档或导入 MdNice / 135 编辑器。 |")
    L.append("| `_work/wechat-images/` | 压缩后的正文 JPG 副本，图片未自动转存时按顺序手动上传。 |\n")
    n = len(figs)
    L.append("**发布步骤（推荐用 `公众号一键复制版.html`）**\n")
    L.append("1. 用 Edge / Chrome 打开 `公众号一键复制版.html`；标题、摘要、封面缩略图在顶部「发布信息」区，不在复制范围内。")
    L.append("2. 公众号后台新建图文：用页面按钮复制并填写**标题**、**摘要**，上传封面（头图与 1:1 分享封面）。")
    L.append("3. 点橙色按钮「复制正文」。若被浏览器拦截，点「仅选中正文」后按 Ctrl+C（Mac 用 ⌘+C）。")
    L.append(f"4. 切到公众号编辑器**正文区**按 Ctrl+V（Mac 用 ⌘+V）。等 {n} 张图全部显示后再保存 / 预览。")
    L.append(f"5. 若图片未自动上传：删掉空白图位，用编辑器「图片」按钮按正文顺序上传 `_work/wechat-images/` 里的 {n} 张同名 JPG。\n")
    L.append("\n### 方式二：官方 API 直发草稿箱（无需复制粘贴）\n")
    L.append("```bash\npython <skill>/scripts/publish_draft.py --content content.json --dir .\n```\n（需环境变量 `WECHAT_APP_ID` / `WECHAT_APP_SECRET` 与公众号后台 IP 白名单）\n")
    L.append("**发布前检查清单**\n")
    L.append("- [ ] 标题、摘要字数符合微信限制（标题建议 ≤ 34 字，摘要 ≤ 120 字）")
    L.append("- [ ] 头图 2.35:1、分享封面 1:1 已上传，手机预览不变形")
    L.append("- [ ] 正文在公众号编辑器实机粘贴一次，图片全部转存、暗色引用卡 / 划重点 / 步骤卡显示正常")
    L.append("- [ ] 来源与版权说明、免责声明齐全")
    L.append("- [ ] 按需填写原文链接与合集标签")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def _copy_figures(content: dict, base_dir: Path, out: Path) -> None:
    """Keep reading HTML / Markdown images resolvable when --out differs from the content folder."""
    if base_dir.resolve() == out.resolve():
        return
    for b in figure_blocks(content):
        src = b["src"]
        if re.match(r"^[a-z]+://", src, re.I):
            continue
        target = out / src
        if not target.exists():
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(base_dir / src, target)


def build_all(content_path: Path, out_dir: Path | None = None, theme_override: str | None = None) -> dict:
    content_path = content_path.resolve()
    base_dir = content_path.parent
    content = json.loads(content_path.read_text(encoding="utf-8-sig"))
    theme, theme_reason = get_theme_for(content, theme_override)
    preprocess_content(content, theme)
    content["_resolved_theme"] = theme
    out = (out_dir or base_dir).resolve()
    out.mkdir(parents=True, exist_ok=True)

    page, stats = build_paste_page(content, base_dir, out)
    stats["theme_reason"] = theme_reason
    paste_path = out / "公众号一键复制版.html"
    paste_path.write_text(page, encoding="utf-8")
    stats["page_kb"] = round(paste_path.stat().st_size / 1024)

    # clean fragment for API publish / third-party editors (span leaf preserved)
    clean_frag = render_fragment(content, lambda src: build_embedded_images(content, base_dir, out / "_work" / "wechat-images")[0].get(src, src),
                                 measure_images(content, base_dir), theme)
    (out / "_work").mkdir(exist_ok=True)
    (out / "_work" / "wx-fragment.html").write_text(clean_frag, encoding="utf-8")
    (out / "公众号正文片段.html").write_text(clean_frag, encoding="utf-8")

    _copy_figures(content, base_dir, out)
    (out / "文章.md").write_text(build_md(content), encoding="utf-8")
    (out / "文章.html").write_text(build_reading_html(content), encoding="utf-8")
    (out / "发布信息.md").write_text(build_publish_md(content, base_dir), encoding="utf-8")
    stats["theme_reason"] = theme_reason
    (out / "_work" / "wechat-build.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"built {paste_path.name}: {stats['page_kb']} KB, {stats['images']} imgs embedded ({stats['raw_kb']} KB), theme={theme['name']}")
    print(f"validation: {stats['validation']}")
    print(f"built 公众号正文片段.html, 文章.html, 文章.md, 发布信息.md in {out}")
    return stats


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build WeChat copy-ready article from content JSON")
    ap.add_argument("--content", required=True, help="content.json path")
    ap.add_argument("--out", default=None, help="output folder (default: content.json folder)")
    ap.add_argument("--theme", default=None, help="主题：paper/tech/graphite/red/olive 或 auto")
    args = ap.parse_args(argv)
    build_all(Path(args.content), Path(args.out) if args.out else None, args.theme)


if __name__ == "__main__":
    main()
