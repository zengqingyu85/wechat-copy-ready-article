# -*- coding: utf-8 -*-
"""publish_draft.py — 一键推送到微信公众号草稿箱（官方 API，无需手动复制粘贴）.

原理:
  1. 获取 access_token（环境变量 WECHAT_APP_ID / WECHAT_APP_SECRET，或 --appid / --secret）
  2. 上传封面为永久素材 -> thumb_media_id
  3. 把正文里的 base64 图片（或本地图片）逐张上传到微信正文图床（uploadimg 接口返回 https://mmbiz.qpic.cn/... ），
     替换正文 <img src="...">，避免外链被屏蔽或粘贴不转存
  4. 调用 draft/add 接口创建草稿（标题、摘要、正文、封面一次提交）

前置条件（必须在微信公众号后台设置）:
  - 设置与开发 -> 基本配置 -> IP 白名单加入本机公网 IP（curl https://api.ipify.org 查询）
  - 已认证服务号/订阅号且有 draft/add 接口权限

用法:
  python publish_draft.py --content content.json --dir <项目目录> [--cover cover.jpg]
  python publish_draft.py --fragment <干净片段.html> --title "标题" --digest "摘要" --cover cover.jpg

安全:
  - 默认只创建【草稿】，绝不自动群发；需用户登录 mp.weixin.qq.com 后台预览确认后手动发布。
  - 不把 AppSecret 打印到日志或写入产物文件。
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import mimetypes
import os
import sys
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

API = "https://api.weixin.qq.com"


def http_post_json(url: str, payload: dict) -> dict:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json; charset=utf-8"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        obj = json.loads(resp.read().decode("utf-8"))
    if obj.get("errcode") not in (0, None):
        raise RuntimeError(f"微信接口报错: {obj}")
    return obj


def http_post_multipart(url: str, field: str, filename: str, data: bytes, ctype: str = "image/jpeg") -> dict:
    boundary = "----WxSkillBoundary7MA4YWxk"
    body = bytearray()
    body.extend(f"--{boundary}\r\n".encode())
    body.extend(f'Content-Disposition: form-data; name="{field}"; filename="{filename}"\r\n'.encode("utf-8"))
    body.extend(f"Content-Type: {ctype}\r\n\r\n".encode())
    body.extend(data)
    body.extend(f"\r\n--{boundary}--\r\n".encode())
    req = urllib.request.Request(url, data=bytes(body), headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        obj = json.loads(resp.read().decode("utf-8"))
    if obj.get("errcode") not in (0, None):
        raise RuntimeError(f"微信上传报错: {obj}")
    return obj


def get_token(appid: str, secret: str) -> str:
    qs = urllib.parse.urlencode({"grant_type": "client_credential", "appid": appid, "secret": secret})
    with urllib.request.urlopen(f"{API}/cgi-bin/token?{qs}", timeout=30) as resp:
        obj = json.loads(resp.read().decode("utf-8"))
    if "access_token" not in obj:
        raise RuntimeError(f"获取 access_token 失败（检查 AppID/Secret 与 IP 白名单）: {obj}")
    return obj["access_token"]


def to_jpeg_bytes(src: bytes | Path, max_w: int = 1080) -> bytes:
    im = Image.open(io.BytesIO(src) if isinstance(src, bytes) else src)
    if im.mode in ("RGBA", "LA", "P"):
        rgba = im.convert("RGBA")
        bg = Image.new("RGB", rgba.size, (255, 255, 255))
        bg.paste(rgba, mask=rgba.split()[-1])
        im = bg
    else:
        im = im.convert("RGB")
    if im.width > max_w:
        im = im.resize((max_w, round(im.height * max_w / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=88, optimize=True)
    return buf.getvalue()


def publish(appid: str, secret: str, title: str, digest: str, fragment_html: str,
            cover_path: Path, author: str = "", base_dir: Path | None = None, source_url: str = "") -> dict:
    import re
    token = get_token(appid, secret)
    print("[1/4] access_token 获取成功")

    cover_bytes = to_jpeg_bytes(cover_path)
    up = http_post_multipart(f"{API}/cgi-bin/material/add_material?access_token={token}&type=image",
                             "media", cover_path.name, cover_bytes)
    thumb_id = up["media_id"]
    print(f"[2/4] 封面上传成功 thumb_media_id={thumb_id[:12]}...")

    html = fragment_html
    # data URI images
    pattern_data = re.compile(r'src="data:image/[^;]+;base64,([^"]+)"')
    cache: dict[str, str] = {}

    def repl_data(m):
        b64 = m.group(1)
        if b64 in cache:
            return f'src="{cache[b64]}"'
        raw = base64.b64decode(b64)
        jpg = to_jpeg_bytes(raw)
        r = http_post_multipart(f"{API}/cgi-bin/media/uploadimg?access_token={token}", "media", "inline.jpg", jpg)
        cache[b64] = r["url"]
        print(f"      已上传正文图片 -> {r['url'][:50]}...")
        return f'src="{r["url"]}"'

    html = pattern_data.sub(repl_data, html)

    # relative local images if any
    pattern_local = re.compile(r'src="([^":]+\.(?:png|jpg|jpeg|webp|gif))"', re.I)
    if base_dir:
        def repl_local(m):
            p = (base_dir / m.group(1)).resolve()
            if not p.exists():
                return m.group(0)
            jpg = to_jpeg_bytes(p)
            r = http_post_multipart(f"{API}/cgi-bin/media/uploadimg?access_token={token}", "media", p.name, jpg)
            return f'src="{r["url"]}"'
        html = pattern_local.sub(repl_local, html)
    print("[3/4] 正文图片全部替换为微信图床 URL")

    article = {
        "title": title[:64],
        "author": author,
        "digest": digest[:120],
        "content": html,
        "content_source_url": source_url,
        "thumb_media_id": thumb_id,
        "need_open_comment": 1,
        "only_fans_can_comment": 0,
    }
    res = http_post_json(f"{API}/cgi-bin/draft/add?access_token={token}", {"articles": [article]})
    print(f"[4/4] 草稿已创建！media_id={res.get('media_id')}")
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--content", help="content.json 路径（优先用项目 _work/wx-fragment.html）")
    ap.add_argument("--dir", default=None)
    ap.add_argument("--fragment", help="直接指定干净正文片段 HTML 文件")
    ap.add_argument("--title", default=None)
    ap.add_argument("--digest", default=None)
    ap.add_argument("--author", default="")
    ap.add_argument("--cover", default=None)
    ap.add_argument("--appid", default=os.environ.get("WECHAT_APP_ID", ""))
    ap.add_argument("--secret", default=os.environ.get("WECHAT_APP_SECRET", ""))
    args = ap.parse_args()
    if not args.appid or not args.secret:
        raise SystemExit("请先设置环境变量 WECHAT_APP_ID 和 WECHAT_APP_SECRET（或用 --appid/--secret 传入）")

    base_dir = Path(args.dir).resolve() if args.dir else Path.cwd()
    author = args.author
    if args.content:
        cj = Path(args.content).resolve()
        base_dir = Path(args.dir).resolve() if args.dir else cj.parent
        content = json.loads(cj.read_text(encoding="utf-8-sig"))
        title = args.title or content["title"]
        digest = args.digest or content.get("summary", "")
        author = args.author or content.get("author", "")
        cover = Path(args.cover).resolve() if args.cover else base_dir / content.get("cover_wide", "封面-公众号-2.35x1.jpg")
        frag_p = base_dir / "_work" / "wx-fragment.html"
        html = frag_p.read_text(encoding="utf-8") if frag_p.exists() else ""
    else:
        html = Path(args.fragment).resolve().read_text(encoding="utf-8")
        title = args.title
        digest = args.digest or ""
        cover = Path(args.cover).resolve()
    if not html:
        raise SystemExit("找不到干净正文片段 HTML（请先运行 wechat_builder.py 构建）")
    publish(args.appid, args.secret, title, digest, html, cover, author, base_dir)


if __name__ == "__main__":
    main()
