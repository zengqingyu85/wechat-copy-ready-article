# wechat-copy-ready-article (v2.2)

> **公众号全链路写作与高级排版引擎**：三版式写作方法论（单点拆解 / 对比反差 / 个人亲历）+ 5 套独立骨架内联主题 + 智能排版预处理（全角标点 / 自动编号 / 关键词下划线 / 签名合并）+ 标题摘要打磨 + 4 模板封面与 6 类配图矢量生成 + 一键导出微信公众号编辑器 / 草稿箱 API。

一个给 **Claude Code、OpenAI Codex、WorkBuddy、OpenCode** 等 AI Agent 使用的公众号 Skill。把「选题写稿 → 标题摘要 → 主题排版 → 封面配图 → 粘贴/直发公众号」串成一条可复用、可测试、不丢样式的流水线。

## ✨ 核心亮点

- **内容与版式分离**：唯一数据源 `content.json`，一次构建产出 Markdown、阅读版网页、干净正文片段（`<span leaf>` 包裹）和一键复制工作台。
- **三版式写作内置**：融合科技热点爆文方法论（A 单点拆解型 / B 对比反差型 / C 个人亲历叙事型），可直接从新闻素材、链接或口述想法出稿，也可只给成稿纯排版（不改动原意）。
- **5 套独立骨架主题 + 23 种组件**：不是只换颜色，而是五套完全不同的版式骨架（杂志特稿 / 极客终端 / 瑞士直角 / 报刊红评 / 手账便签）；支持深/浅色等宽不折行代码块、GIF 动图角标、产品徽章卡。
- **标题与摘要工具链**：按 A/B/C 三版式专属公式生成与打分，自动卡 34 字标题截断线、120 字摘要上限，拦截诱导违规词。
- **智能排版与全角标点**：正文半角标点自动转全角（代码块、行内代码、URL、数字千分位原样保留）；章节自动编号且末章自动用 `∞`（tech 用 `///`）；每段主动标 1–3 个关键词下划线；自动提炼引言卡与目录、合并去重作者签名。
- **封面与配图零幻觉**：用 Pillow 2x 超采样矢量绘制（不让 AI 画数字，数字永不出错），一次输出 2.35:1 / 1:1 / 3:4 三种封面尺寸和 6 种数据图表。
- **双路径一键导出**：零配置「一键复制到公众号编辑器」，或配置 AppID/Secret 后「一键直发公众号草稿箱」（自动上传封面与正文图床转存，不自动群发）。
- **确定性质量门禁**：内置公众号禁用标签/样式校验 + 无头浏览器真实剪贴板 25 项端到端测试。

## 🎨 五种排版风格预览

五套主题不只是换颜色，而是 **五种完全不同的版式语言**。下面这张对比图直接截取同一篇文章在五种主题下的 **真实公众号正文片段**（`公众号正文片段.html`，即粘贴进公众号编辑器的那一份纯内联样式内容，非阅读版网页）：

![五种排版主题正文实拍对比](docs/assets/themes-gallery.jpg)

| theme ID | 版式语言 | 标志性骨架特征 | 适用场景 |
|---|---|---|---|
| `paper` | **杂志特稿风**（默认） | 居中 `— CHAPTER ∞ —` 数字 + 上下细双线衬线标题、居中深褐大引号引文卡、双线框划重点 | 深度观点、行业观察、方法论长文 |
| `tech` | **极客终端风** | `$ 01 ·` 黑底命令行标题（带 `[ EN ]` 标签）、Mac 红黄绿圆点代码窗、`$ cat digest.md` 深色导读、`/* QUOTE */` 引用块 | AI 实测、代码踩坑、工具教程、跑分复盘 |
| `graphite` | **瑞士极简直角风** | `5px` 粗黑顶横线 + `SEC.01` 编号、全直角 0 圆角卡片、`■` 子标题、`[ ]` 方框划重点、`ABSTRACT` 裸排版导读 | 设计审美、科技评论、高端品牌观点 |
| `red` | **报刊正红评论风** | 红底白字方块编号 + 双红线衬线标题、2px 红框引文卡、红底白字标签划重点、左侧粗红条导读 | 涨价/降价反转、行业格局、力量感观点 |
| `olive` | **手账便签风** | 异形圆角胶囊编号 + 橄榄绿虚线分隔、黄底便签划重点（`★` 顶条）、虚线便签导读、`☐` 勾选框清单 | 内刊复盘、踩坑手记、SOP 流程清单 |

顶层写 `"theme": "auto"` 时会按标题与正文题材关键词自动匹配主题。章节编号支持自动补齐（`01` 起），**末章自动切换为 `∞`（`tech` 主题为 `///`）**。

## 🖼️ 封面模板展示（4 套独立构图，分别展示）

四款封面模板各自拥有独立的版式骨架，均支持 `{关键词}` 做局部高亮变色（例如 `"headline": "瓶颈居然{不在显卡}"`），并在主标题里用 `\n` 控制手动换行。每套生成时一次性输出三种尺寸：**2.35:1 头图（2000×851）、1:1 分享方图（1080×1080）、3:4 竖版（1080×1440）**。

### 模板 1：`contrast` — 左标题大数字 + 右数据面板
适合实测复盘、跑分对比、效率提升类文章。左侧大字反差钩子，右侧深色数据面板自带指标条装饰。

![contrast 封面 2.35:1](docs/assets/cover-contrast.jpg)

<table>
  <tr>
    <td width="45%"><img src="docs/assets/cover-contrast-square.jpg" alt="contrast 1:1 方图"></td>
    <td width="55%" valign="top">
      <p><b>构图要点</b></p>
      <p>• 左 53% 宽度放 hero 大数字 + 主标题 + 副题；<br>• 右侧面板放 3 组核心数据（stats）；<br>• 方图自动改为上下堆叠，竖图同理自适应。</p>
    </td>
  </tr>
</table>

### 模板 2：`data` — 杂志 KPI 数据卡矩阵 + 独家拆解红章
适合行业观察、价格战拆解、商业分析。米白纸感底、顶部三格 KPI 卡片（末格黑底反白）、右上角红章点缀、衬线大标题。

![data 封面 2.35:1](docs/assets/cover-data.jpg)

<table>
  <tr>
    <td width="45%"><img src="docs/assets/cover-data-square.jpg" alt="data 1:1 方图"></td>
    <td width="55%" valign="top">
      <p><b>构图要点</b></p>
      <p>• 顶部三格 KPI 卡突出关键数字对比；<br>• 右上角可自定义 <code>stamp</code> 印章文字（默认「独家拆解」）；<br>• 衬线大标题支持 <code>{关键词}</code> 橙色点睛。</p>
    </td>
  </tr>
</table>

### 模板 3：`split` — 高饱和撞色分栏 + 斜切条纹
适合热点快评、观点冲突、反转结论。上半幅大面积高饱和色带（可用 `accent_band` 指定颜色）配高反差大字，下半幅深色底放副题与关键指标。

![split 封面 2.35:1](docs/assets/cover-split.jpg)

<table>
  <tr>
    <td width="45%"><img src="docs/assets/cover-split-square.jpg" alt="split 1:1 方图"></td>
    <td width="55%" valign="top">
      <p><b>构图要点</b></p>
      <p>• 上半幅撞色块 + 右侧斜切线条制造视觉张力；<br>• 主标题与 hero 数字在色带内自动分配高度、绝不重叠；<br>• 下方深色区放副标题与 3 组小数据。</p>
    </td>
  </tr>
</table>

### 模板 4：`minimal` — 瑞士极简留白 + 局部高亮
适合设计审美、方法论、品牌观点。细线内框、左上角期号编号、大字标题配单一橙色高亮、底部衬线英文/金句点缀，克制而高级。

![minimal 封面 2.35:1](docs/assets/cover-minimal.jpg)

<table>
  <tr>
    <td width="45%"><img src="docs/assets/cover-minimal-square.jpg" alt="minimal 1:1 方图"></td>
    <td width="55%" valign="top">
      <p><b>构图要点</b></p>
      <p>• 大面积留白 + 细线内框，阅读呼吸感最强；<br>• 用 <code>{关键词}</code> 只给核心词上色（如「克制」）；<br>• 底部 <code>hero</code> 字段可放英文短句或金句。</p>
    </td>
  </tr>
</table>

## 📊 正文数据配图展示（6 种类型）

正文配图支持 6 种类型，全部用 Pillow 2x 超采样矢量绘制（不用 AI 画数字，保证数据零幻觉），宽 1080px，支持 `tech` / `paper` / `red` / `graphite` / `olive` 五套配色：

![六种正文配图总览](docs/assets/figures-gallery.jpg)

- `bar` 横向对比条形图：跑分、耗时、价格横向 PK（支持 `highlight` 高亮首项与 `display` 自定义数值文案）。
- `breakdown` 分段拆解图：把总耗时或总成本拆成多段，自动计算占比百分比。
- `compare` 前后对比卡：左灰白原方案 vs 右深色优化后方案，中间夹 `delta` 徽章（如 `61×`）。
- `flow` 流程步骤图：SOP、排查步骤、方法论清单卡片化。
- `cards` 多宫格要点卡：多坑汇总、多要点总览，2 列网格排布。
- `poster` 竖版金句海报（1080×1440）：文末金句收口或单独发图。

## 🚀 安装

### 方式一：手动安装（推荐，完全可控）

克隆本仓库到对应 Agent 的全局 skills 目录（任选你要用的客户端）：

**Codex（全局）**
```bash
git clone https://github.com/zengqingyu85/wechat-copy-ready-article.git ~/.codex/skills/wechat-copy-ready-article
```

**Codex / 通用 Agent（`.agents` 目录）**
```bash
git clone https://github.com/zengqingyu85/wechat-copy-ready-article.git ~/.agents/skills/wechat-copy-ready-article
```

**Claude Code（全局）**
```bash
git clone https://github.com/zengqingyu85/wechat-copy-ready-article.git ~/.claude/skills/wechat-copy-ready-article
```

**OpenCode（全局）**
```bash
git clone https://github.com/zengqingyu85/wechat-copy-ready-article.git ~/.config/opencode/skills/wechat-copy-ready-article
```

### 方式二：npx skills 一键安装

如果你的环境已配置好 Node 与 `skills` CLI：
```bash
npx skills add zengqingyu85/wechat-copy-ready-article --agent codex --global -y
```

> Windows PowerShell 用户注意：不要在 `C:\Windows\System32` 目录下运行安装命令，先 `cd $env:USERPROFILE`。

## 📦 环境依赖

| 依赖 | 用途 | 是否必需 |
|---|---|---|
| Python 3.10+ | 构建、标题评分、配图/封面绘制、API 直发 | 必需 |
| `Pillow`、`numpy` | 封面与图表矢量绘制、图片压缩 | 必需（`pip install pillow numpy`） |
| 中文字体（Noto Sans SC / 微软雅黑 / 苹方等） | 封面与配图文字渲染 | 必需（Windows 一般自带；缺字体会报错提示设置 `WX_SANS_FONT`） |
| Node.js 22+ 与 Edge / Chrome | 运行真实剪贴板自动化测试 `test_clipboard.js` | 仅验收测试需要 |
| `WECHAT_APP_ID` / `WECHAT_APP_SECRET` | 调用微信官方接口直发草稿箱 | 仅 API 直发需要 |

## 💡 使用方法（对 Agent 说人话即可）

安装后重启 Agent（或新开会话），直接提需求：

- **写稿 + 排版全套**：
  > 用 wechat-copy-ready-article，根据这份 AI 芯片爆料素材写一篇公众号文章，按 C 版亲历叙事风格，用科技终端蓝主题，做好封面和配图，给我能直接复制到公众号的版本。
- **已有成稿纯排版**（不改写正文实质内容）：
  > 用 wechat-copy-ready-article 把 `文章.md` 排成公众号一键复制版，主题用橄榄手记风，顺手做一张 2.35:1 封面。
- **只想换主题**：
  > 同一篇 content.json 换成 `red` 正红评论风重新出一版。

触发关键词包括：`公众号文章`、`公众号排版`、`一键复制`、`复制到公众号不丢版式`、`公众号封面`、`标题摘要`、`写公众号文章`、`三版式写作` 等。

### 手动运行脚本（不用 Agent 也能用）

```bash
# 1. 生成标题候选与评分 / 检查标题摘要是否超长
python scripts/make_titles.py --topic "AI 视频渲染提速" --facts "55 分钟,54.6 秒" --version C
python scripts/make_titles.py --check-title "你的主标题" --check-summary "你的主摘要"

# 2. 把已有 Markdown 转成 content.json 初稿（也可直接手写 content.json）
python scripts/md_to_content.py --md 文章.md --out-dir . --theme tech --author "你的名字"

# 3. 生成封面三件套（2.35:1、1:1、3:4）+ 缩略图自检
python scripts/make_visuals.py covers --spec assets/covers_v2.template.json --out .

# 4. 生成一张正文配图（bar / breakdown / compare / flow / cards / poster）
python scripts/make_visuals.py figure --kind compare --spec my_fig.json --out images/fig1.png

# 5. 一键构建全部文章文件（自动内嵌图片 + 合规校验）
python scripts/wechat_builder.py --content content.json --out . --theme tech

# 6. 真实浏览器剪贴板测试（要求 25/25 PASS）
node scripts/test_clipboard.js --page "公众号一键复制版.html"
```

## 📤 导出到微信公众号（三种方式）

### 方式 A：一键复制工作台（默认，零配置）
1. 浏览器打开生成的 `公众号一键复制版.html`。
2. 顶部点「复制标题」「复制摘要」填入公众号后台，上传封面。
3. 点橙色主按钮「复制正文（含 N 张图）」→ 到公众号正文区 `Ctrl+V`。
4. 等所有 base64 图片被微信自动转存到素材库、显示完整后再保存/预览。
- 若个别图未自动转存：删掉空白图位，按顺序上传 `_work/wechat-images/` 里的同名 JPG 兜底。

### 方式 B：微信官方 API 直发草稿箱（最省事）
无需手动复制粘贴，标题、摘要、封面、正文图片（自动上传成 `mmbiz.qpic.cn` 永久图床链接）一次性写入草稿箱：

```bash
# macOS / Linux
export WECHAT_APP_ID="你的AppID"
export WECHAT_APP_SECRET="你的AppSecret"

# Windows PowerShell
$env:WECHAT_APP_ID="你的AppID"
$env:WECHAT_APP_SECRET="你的AppSecret"

python scripts/publish_draft.py --content content.json --dir .
```
**前置条件**：登录 [微信公众平台](https://mp.weixin.qq.com) → 设置与开发 → 基本配置，把你的公网 IP 加入 **IP 白名单**（接口报错 `40164` 就是白名单未加）。脚本**只创建草稿、绝不自动群发**，发之前请去后台预览确认。

### 方式 C：干净正文片段
`_work/wx-fragment.html`（或根目录 `公众号正文片段.html`）是纯 `<section>` 内联样式正文片段，可导入支持 HTML 片段的第三方编辑器。

## 🧠 智能排版与中文全角标点（v2.2 新增）

构建时会自动经过 `scripts/preprocess.py` 智能预处理管线（每项均可在 `content.json` 顶层设 `false` 关闭）：

1. **中文全角标点**（`fullwidth_punct`）：正文、标题、摘要里的 `, ; : ? ! ( )` 自动转中文全角，成对英文直引号转中文弯引号；**代码块内字符原样保留**，行内 `` `code` ``、URL、千分位数字（`1,000`）与时分（`12:30`）不会被误改。
2. **章节自动编号 + 末章 ∞ / ///**（`auto_number_h2` / `auto_final_marker`）：缺 `num` 自动补 `01` 起序号，末章自动改为 `∞`（`tech` 主题 `///`）。
3. **每段主动标 1–3 个关键词下划线**（`auto_underline`）：优先标加粗短语与数字单位，普通段落自动提取关键词兜底；手动写 `++下划线++` 时尊重手动标记。
4. **引言卡与目录提炼**（`smart_intro` / `auto_toc` / `show_digest`）：自动把首个实质段落提为导语、缺失摘要自动提炼、文首按主题渲染导读卡；≥3 个章节自动在导语后插入目录。
5. **作者签名去重合并**（`merge_signature`）：多个 `cta` 合并为一个卡片并合并 `bio`/`author`，清除文末重复的「文 / XXX」签名段落。

## 🧩 content.json 块类型速查（共 23 种，向后兼容 v1 全部块）

| 分类 | type | 关键字段 |
|---|---|---|
| 正文与标题 | `lead` / `p` / `h2` / `h3` / `toc` | `text`；`h2` 支持 `num`、`title`、`en` |
| 强调容器 | `quote` / `key` / `note` | `quote` 支持 `source`；`note` 支持 `tone`（`info`/`warn`/`cool`） |
| 实测踩坑与代码 | `pitfall` / `code` | `pitfall`: `num`/`title`/`body`/`fix`；`code`: `text` 或 `lines`/`label`/`theme`（`dark` 深色默认 / `light` 浅色，等宽 `white-space:pre` 不折行） |
| 数据对比 | `stats` / `compare` / `table` | `stats`: `items`；`compare`: `before`/`after`；`table`: `headers`/`rows` |
| 列表步骤 | `bullets` / `steps` | `items[]` |
| 图片与收尾 | `figure` / `cta` / `divider` / `end` | `figure`: `src`/`caption`/`style`（`art`/`shot`/`poster`；`.gif` 自动原图内嵌 + 「GIF 动图」角标）；`cta`: `author`/`bio`/`text` |
| 商业组件 | `product`（别名 `badge`） | 产品/工具徽章卡：`title`/`sub`/`price`/`tags[]`/`desc` |

行内标记：`**加粗**`、`==荧光高亮==`、`++下划线++`、`<u>下划线</u>`、`` `行内代码` ``。
完整字段示例见 [`references/themes-and-blocks.md`](references/themes-and-blocks.md)，模板见 [`assets/content.v2.template.json`](assets/content.v2.template.json) 和 [`assets/covers_v2.template.json`](assets/covers_v2.template.json)。

## 📁 项目结构

```
wechat-copy-ready-article/
├── SKILL.md                          # Agent 执行指令（触发、流程、验收标准）
├── README.md
├── assets/
│   ├── content.template.json         # v1 兼容模板
│   ├── content.v2.template.json      # v2 新组件模板
│   ├── covers.template.json          # 原版封面 spec
│   └── covers_v2.template.json       # v2 封面模板与配色模板
├── scripts/
│   ├── wechat_builder.py             # 主构建器（主题渲染、压缩内嵌、合规校验、导出）
│   ├── themes.py                     # 5 套独立骨架主题与 23 种块的微信内联样式渲染器
│   ├── make_titles.py                # 三版式标题公式生成、打分、字数红线校验
│   ├── preprocess.py                 # 智能排版管线：全角标点、自动编号、签名合并、导语目录提炼
│   ├── make_visuals.py               # 4 独立构图模板×3 尺寸封面（支持{关键词}高亮）+ 6 种图表生成
│   ├── md_to_content.py              # Markdown -> content.json 转换器
│   ├── publish_draft.py              # 微信官方草稿箱 API 一键发布
│   └── test_clipboard.js             # CDP 无头浏览器剪贴板 25 项验收测试
├── references/
│   ├── three-style-writing.md        # A/B/C 三版式完整写作方法论
│   ├── themes-and-blocks.md          # 主题与块类型字段手册
│   ├── compliance.md                 # 信源三分法、数字冲突、合规与免责
│   ├── editorial-playbook.md         # 改写与图表规范
│   └── wechat-paste-rules.md         # 微信粘贴规则与排错
└── tests/
    └── test_engine.py                # 单元测试（python tests/test_engine.py）
```

## ✅ 测试

```bash
python tests/test_engine.py
```

## ⚠️ 注意事项与边界

- **不要用 `文章.html` 去公众号复制**：阅读版依赖 `<style>` 与 class，粘贴后只剩白底纯文本。发布请只用 `公众号一键复制版.html`。
- **排版引擎遵守微信内联规范**：不使用 `position`、`transform`、CSS 变量、渐变背景、`display:flex/grid`（多列数据卡内部用 `<table>` 实现，防止微信粘贴塌版）。
- **事实与版权**：写作遵循信源三分法（爆料/测算/官方实测分开标注），绝不编造亲历与引语；涉及他人文章改写时注意版权与来源说明。
- **安全提醒**：`publish_draft.py` 不会打印或保存你的 `AppSecret`；仓库中也请勿提交含个人密钥的 `.env` 文件。

## 🙏 致谢与灵感来源

- 微信公众号内联样式粘贴约束与部分排版规范理念参考了开源项目 [isjiamu/gzh-design-skill](https://github.com/isjiamu/gzh-design-skill)（AGPL-3.0）的文档思路；本项目代码为独立编写实现，主题组件与配色为自定义实现。
- 三版式写作方法论来自原 `tech-hotspot-dual-writing` skill（C 版亲历体结构灵感源自微信公众号公开文章的结构拆解，不挪用原文章经历与数据）。

## 📄 License

MIT License（详见 `LICENSE`）。允许自由使用、修改与分发，请保留作者署名信息。
