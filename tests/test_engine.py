# -*- coding: utf-8 -*-
"""Standalone regression tests for wechat-copy-ready-article v2.0."""
import json
import subprocess
import sys
import tempfile
import shutil
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

from make_titles import score_title, score_summary, generate
from themes import THEMES, resolve_theme
from md_to_content import convert
from wechat_builder import build_all
from make_visuals import make_figure
from PIL import Image as PILImage


class TestSmartFeatures(unittest.TestCase):
    def test_v22_smart_punct_gif_code_product_signature(self):
        from preprocess import to_fullwidth_cjk, preprocess_content
        s = to_fullwidth_cjk('实测发现:速度提升了 2,000 倍(精度 99.5%)?看 `a, b: (1)` 和 https://example.com/a,b! "真的"?')
        self.assertIn("实测发现：速度提升了 2,000 倍（精度 99.5%）？", s)
        self.assertIn("`a, b: (1)`", s)
        self.assertIn("https://example.com/a,b", s)
        self.assertIn("“真的”？", s)

        tmp = Path(tempfile.mkdtemp(prefix="wx-smart-"))
        try:
            (tmp / "images").mkdir()
            # build a real multi-frame GIF
            f1 = PILImage.new("RGB", (320, 200), (220, 50, 50))
            f2 = PILImage.new("RGB", (320, 200), (40, 120, 220))
            gif_p = tmp / "images" / "anim.gif"
            f1.save(gif_p, save_all=True, append_images=[f2], duration=300, loop=0)
            make_figure("bar", {"title": "A", "items": [{"label": "A", "value": 1}]}, tmp / "images" / "a.png")

            raw = {
                "title": "智能排版验证", "summary": "", "theme": "tech", "author": "宇哥", "date": "2026-12",
                "blocks": [
                    {"type": "p", "text": "开篇第一个自然段:AI 工具提速 61 倍,改动不到 50 行,这结果实在有点出乎意料。"},
                    {"type": "p", "text": "第二段讲清楚核心数据:54.6 秒和 55 分钟的对比,还有 `code` 内联代码。"},
                    {"type": "h2", "title": "第一章节"},
                    {"type": "p", "text": "正文里保留半角逗号测试:"},
                    {"type": "code", "theme": "dark", "label": "dark.py", "text": "def hello(a, b):\n    url = 'https://x.com:8080/a,b'\n    print(a+b)  # 半角注释,不动!"},
                    {"type": "code", "theme": "light", "label": "light.js", "text": "const x = { a: 1, b: 2 }; // 浅色不折行测试 very long line 12345678901234567890"},
                    {"type": "h2", "title": "第二章节"},
                    {"type": "product", "sub": "本期装备", "title": "机械键盘 Pro", "price": "¥499", "tags": ["热插拔", "三模"], "desc": "手感稳定,码字不累。"},
                    {"type": "figure", "src": "images/anim.gif", "caption": "操作动图演示"},
                    {"type": "h2", "title": "第三章节"},
                    {"type": "p", "text": "结尾总结段。"},
                    {"type": "cta", "author": "宇哥", "text": "欢迎交流"},
                    {"type": "cta", "author": "宇哥", "bio": "专注 AI 效率", "text": "欢迎交流"},
                    {"type": "p", "text": "文 / 宇哥"},
                    {"type": "end"}, {"type": "end"},
                ],
            }
            cp = tmp / "c.json"
            cp.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            build_all(cp, tmp / "out_tech", "tech")
            frag = (tmp / "out_tech" / "公众号正文片段.html").read_text(encoding="utf-8")
            # GIF kept as GIF + badge
            self.assertIn("data:image/gif;base64,", frag)
            self.assertIn("GIF 动图", frag)
            # product badges
            self.assertIn("机械键盘 Pro", frag)
            self.assertIn("热插拔", frag)
            # dark + light code and nowrap
            self.assertIn("#F5F6F8", frag)
            self.assertIn("white-space:pre", frag)
            self.assertIn("url&nbsp;=&nbsp;'https://x.com:8080/a,b'", frag)
            self.assertIn("半角注释,不动!", frag)
            # body punctuation full-width, code untouched
            self.assertIn("手感稳定，码字不累。", frag)
            self.assertNotIn("手感稳定,码字不累", frag)
            # last h2 num is ///
            h2_blocks = [b for b in json.loads(cp.read_text(encoding="utf-8"))["blocks"] if b.get("type") == "h2"]
            from preprocess import smart_layout
            smart_layout(raw, THEMES["tech"])
            h2_after = [b for b in raw["blocks"] if b.get("type") == "h2"]
            self.assertEqual(h2_after[-1]["num"], "///")
            self.assertEqual(h2_after[0]["num"], "01")
            # summary auto extracted & TOC auto inserted
            self.assertTrue(raw["summary"])
            self.assertTrue(any(b.get("type") == "toc" for b in raw["blocks"]))
            # signature dedup: only one CTA, no trailing duplicate signature p, only one end
            self.assertEqual(sum(1 for b in raw["blocks"] if b.get("type") == "cta"), 1)
            self.assertFalse(any(b.get("type") == "p" and "文" in b.get("text", "") and "宇哥" in b.get("text", "") for b in raw["blocks"]))
            self.assertEqual(sum(1 for b in raw["blocks"] if b.get("type") == "end"), 1)
            # per paragraph underline 1-3 keywords: verify underline style appears in p text
            self.assertIn("border-bottom:2px solid", frag)

            # paper theme last chapter -> ∞
            raw2 = {"title": "T", "summary": "S", "blocks": [{"type": "h2", "title": "A"}, {"type": "h2", "title": "B"}]}
            smart_layout(raw2, THEMES["paper"])
            self.assertEqual([b["num"] for b in raw2["blocks"]], ["01", "∞"])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestV2Engine(unittest.TestCase):
    def test_titles_and_summary_limits(self):
        self.assertTrue(score_title("55 分钟渲一条 76 秒视频，瓶颈居然不在显卡")["over_limit"] is False)
        self.assertTrue(score_title("这是一个非常非常非常非常非常非常非常非常非常非常非常非常非常非常长的标题")["over_limit"])
        self.assertTrue(score_title("速看！惊呆了！马上删")["score"] < 60)
        self.assertFalse(score_summary("短" * 130)["over_limit"] is False)
        for ver in ("A", "B", "C"):
            cands = generate("显卡降价反转", "1652 元,10 倍", ver)
            self.assertGreaterEqual(len(cands), 4)

    def test_five_themes_and_all_blocks(self):
        import tempfile, shutil
        tmp = Path(tempfile.mkdtemp(prefix="wx-test-"))
        try:
            (tmp / "images").mkdir()
            make_figure("bar", {"title": "测试对比", "items": [{"label": "A", "value": 10}, {"label": "B", "value": 20, "highlight": True}]}, tmp / "images/fig.png")
            content = {
                "title": "测试标题 123", "summary": "测试摘要 456", "theme": "auto",
                "blocks": [
                    {"type": "lead", "text": "导语 **加粗** `code`"},
                    {"type": "p", "text": "正文 54.6 秒与 **关键结论**，==高亮==，++下划线++。"},
                    {"type": "h2", "num": "01", "title": "第一节"},
                    {"type": "h3", "text": "子标题"},
                    {"type": "toc", "items": ["看点一", "看点二"]},
                    {"type": "quote", "text": "金句 **重点**", "source": "出处"},
                    {"type": "key", "text": "重点内容"},
                    {"type": "note", "tone": "warn", "text": "注意提醒"},
                    {"type": "pitfall", "title": "坑", "body": "原因", "fix": "办法"},
                    {"type": "code", "text": "const a = 1;\n  return a;"},
                    {"type": "stats", "items": [["10%", "占比"], ["20 倍", "倍数"], ["3 秒", "耗时"]]},
                    {"type": "compare", "before": {"title": "前", "value": "55 分钟"}, "after": {"title": "后", "value": "54 秒"}},
                    {"type": "table", "headers": ["A", "B"], "rows": [["1", "2"]]},
                    {"type": "bullets", "items": ["甲", "乙"]},
                    {"type": "steps", "items": ["一", "二"]},
                    {"type": "figure", "src": "images/fig.png", "caption": "图注"},
                    {"type": "cta", "author": "宇哥", "text": "欢迎留言"},
                    {"type": "divider"},
                    {"type": "end"},
                ],
            }
            cp = tmp / "content.json"
            cp.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
            for tid in THEMES:
                out = tmp / tid
                st = build_all(cp, out, tid)
                self.assertEqual(st["theme"], tid)
                self.assertEqual(st["validation"]["warnings"], [])
                self.assertTrue((out / "公众号正文片段.html").exists())
                self.assertTrue((out / "_work" / "wx-fragment.html").exists())

            # md conversion
            md = "# 测试文章\n\n> 摘要：这是一段测试摘要。\n\n开头段。\n\n## 第一章\n\n内容。\n\n```\ncode line\n```\n"
            conv = convert(md, "tech")
            self.assertEqual(conv["title"], "测试文章")
            self.assertTrue(any(b["type"] == "code" for b in conv["blocks"]))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
