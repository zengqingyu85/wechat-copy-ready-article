# -*- coding: utf-8 -*-
"""make_titles.py — 标题生成/打分与摘要校验（融合三版式方法论 + 最近成稿风格）.

用法:
  python make_titles.py --topic "AI Agent 视频渲染提速" --facts "55 分钟,54.6 秒,61 倍,1.2%" --version C
  python make_titles.py --check-title "标题" --check-summary "摘要"
"""
from __future__ import annotations

import argparse
import json
import re

BANNED = ["速看", "马上删", "惊呆了", "不转不是", "紧急通知", "震惊!", "看完删", "重磅突发", "刚刚确认"]
LIMIT_TITLE = 34          # 微信列表页约 34 字截断（公众号后台硬上限 64 字符）
LIMIT_SUMMARY = 120       # 公众号摘要硬上限 120 字

# A 版·单点拆解 / B 版·对比反差 / C 版·个人亲历叙事 专属公式
FORMULAS = {
    "A": [
        ("数字+反常识", "{fact}？先别激动，这个数字可能和你想的不一样"),
        ("时间锚+反差", "{subj}的变化来了：表面是利好，账要重新算"),
        ("悬念溯源", "{subj}刷屏了，但最关键的那个数字从哪来？"),
        ("利益+避坑", "准备下手{subj}的先等等：看懂这三点再决定"),
    ],
    "B": [
        ("并列+收束", "{subj}三条路线，打法不同，指向同一个结局"),
        ("冲突反转", "{fact}？不是全面变局，撕裂才刚开始"),
        ("提问选择", "{subj}怎么选：别盯着参数，先看清这条分界线"),
        ("趋势判断", "{subj}走到岔路口：接下来真正拉开差距的是这件事"),
    ],
    "C": [
        ("数字+亲历反差", "{fact}，瓶颈居然不在你以为的地方"),
        ("动作反常识", "我亲手把{subj}重做了一遍，结果反直觉"),
        ("认知翻转", "以前我以为{subj}靠堆配置，实测只快了 1.2%"),
        ("踩坑清单", "折腾{subj}踩的坑，第一个我就没想到"),
    ],
}

FORMULA_NAMES = {
    "数字+反常识": "具体数字制造冲击 + 反转悬念，点击率稳",
    "时间锚+反差": "时间锚定预期 + 反差，适合时效热点",
    "悬念溯源": "追问信息来源，契合读者求真心理",
    "利益+避坑": "直接给出读者利益与避坑动作，转发收藏率高",
    "并列+收束": "多主体并列形成节奏，适合行业格局稿",
    "冲突反转": "表面信号 vs 深层反转，适合价格/行情撕裂稿",
    "提问选择": "替读者问出选择题，代入感强",
    "趋势判断": "给出判断立场，吸引观点认同型读者",
    "数字+亲历反差": "真实耗时/结果反差（你《55 分钟》爆款句式），实测复盘首选",
    "动作反常识": "第一人称反常动作，C 版亲历体专属钩子",
    "认知翻转": "推翻常识预期，强化个人体验可信度",
    "踩坑清单": "踩坑合集承诺，搜索与收藏长尾好",
}


def weight_len(s: str) -> int:
    """微信标题按字符计算，中文 2 字符/字，英文数字 1 字符的折算参考。"""
    return sum(2 if ord(c) > 127 else 1 for c in s)


def score_title(title: str) -> dict:
    n = len(title)
    w = weight_len(title)
    score = 80
    reasons = []
    if n > LIMIT_TITLE:
        score -= 25
        reasons.append(f"超 {LIMIT_TITLE} 字截断线（{n} 字）")
    elif 16 <= n <= 28:
        score += 6
        reasons.append("长度适中（列表页不折行过多）")
    elif n < 10:
        score -= 10
        reasons.append("偏短，信息量不足")
    if re.search(r"\d", title):
        score += 6
        reasons.append("含具体数字锚点")
    for kw in ("居然", "居然不在", "反转", "别急", "先别", "反常识", "坑", "真相", "没想到", "？") :
        if kw in title:
            score += 3
    for b in BANNED:
        if b in title:
            score -= 40
            reasons.append(f"含禁用诱导词「{b}」")
    if "！" in title and title.count("！") >= 2:
        score -= 8
        reasons.append("感叹号过多显廉价")
    score = max(0, min(100, score))
    return {"title": title, "chars": n, "wechat_units": w, "over_limit": n > LIMIT_TITLE,
            "score": score, "note": "；".join(reasons) or "信息点明确，符合公众号调性"}


def score_summary(summary: str) -> dict:
    n = len(summary)
    ok = n <= LIMIT_SUMMARY
    reasons = []
    if not ok:
        reasons.append(f"超出 120 字上限（{n} 字）")
    elif 65 <= n <= 98:
        reasons.append("长度理想（70–98 字，分享卡片展示完整）")
    elif n < 30:
        reasons.append("偏短，建议补充利益点或核心冲突")
    else:
        reasons.append(f"{n} 字，可用但偏长/偏短")
    if re.search(r"\d", summary):
        reasons.append("含具体数据")
    return {"text": summary, "chars": n, "over_limit": not ok, "note": "；".join(reasons)}


def generate(topic: str, facts: str = "", version: str = "A", subject: str = "") -> list[dict]:
    ver = (version or "A").upper()
    if ver not in ("A", "B", "C"):
        ver = "A"
    f_list = [x.strip() for x in re.split(r"[,，、;；]", facts) if x.strip()]
    fact = f_list[0] if f_list else topic
    subj = subject or topic
    res = []
    for fname, tpl in FORMULAS[ver]:
        t = tpl.format(fact=fact, subj=subj)
        sc = score_title(t)
        sc["formula"] = fname
        sc["note"] = (FORMULA_NAMES.get(fname, "") + ("；" + sc["note"] if sc["note"] else "")).strip("；")
        res.append(sc)
    res.sort(key=lambda x: (-x["over_limit"], -x["score"]))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic", default="")
    ap.add_argument("--facts", default="")
    ap.add_argument("--subject", default="")
    ap.add_argument("--version", default="A")
    ap.add_argument("--check-title", default=None)
    ap.add_argument("--check-summary", default=None)
    args = ap.parse_args()
    if args.check_title is not None or args.check_summary is not None:
        out = {}
        if args.check_title is not None:
            out["title"] = score_title(args.check_title)
        if args.check_summary is not None:
            out["summary"] = score_summary(args.check_summary)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return
    cands = generate(args.topic, args.facts, args.version, args.subject)
    print(json.dumps(cands, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
