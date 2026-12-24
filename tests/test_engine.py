# -*- coding: utf-8 -*-
"""Standalone regression tests for wechat-copy-ready-article v2.0."""
import json
import subprocess
import sys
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
