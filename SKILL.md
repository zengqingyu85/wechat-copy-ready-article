---
name: wechat-copy-ready-article
description: 把素材、观点、文章草稿或科技热点做成可直接发微信公众号的成品（v2.2 全链路：三版式写作方法论 + 高级排版主题引擎 + 标题生成与摘要拟写 + 封面与数据配图生成 + 一键导出公众号编辑器/草稿箱）。只要用户提到“公众号文章 / 公众号排版 / 一键复制 / 复制到公众号不丢版式 / 公众号封面 / 标题摘要 / 写公众号文章 / 科技热点写公众号 / 三版式写作 / 改写发公众号 / 公众号草稿箱”，即使没点名工具，也使用本 skill。支持 A 单点拆解 / B 对比反差 / C 个人亲历三种写作版式，5 套高级内联样式主题，23 种排版组件（含深浅代码块、GIF 动图角标、产品徽章、踩坑卡、数据对比条、前后对比卡、表格、旁注、导读、CTA），纯正片矢量封面与图表生成，公众号草稿箱 API 直发。
license: 保留作者署名即可自由复用与修改
compatibility: Python 3.10+（Pillow、numpy），Node.js 22+（仅剪贴板实测需要），Microsoft Edge 或 Google Chrome，中文字体（Noto Sans SC / Noto Serif SC / 微软雅黑）
metadata:
  display_name: 公众号全链路写作与排版引擎 v2.2（智能排版 + 高级主题 + 一键导出）
  version: 2.2.0
  upgraded_from: wechat-copy-ready-article 1.0.0 + tech-hotspot-dual-writing + gzh-design-skill
  agent_created: true
---

# 公众号全链路写作与排版引擎 v2.2

本 skill 把三件事合成一条流水线：**写出好稿（三版式写作 + 标题摘要）→ 做出高级版式与配图（5 套独立骨架主题 + 23 种组件 + 封面/图表生成）→ 一键导出到微信公众号（一键复制工作台 / 干净正文片段 / 官方 API 直发草稿箱）**。

核心思路：**内容与版式分离**。正文唯一来源是一份 `content.json`；脚本把它渲染成多种交付物：

| 产物 | 用途 | 能否直接进公众号 |
|------|------|------------------|
| `公众号一键复制版.html` | **首选·手动发布**。顶部可一键复制标题/摘要，正文纯内联样式 + `span leaf` + base64 内嵌图 | ✅ 点「复制正文」→ 公众号正文区 Ctrl+V |
| `公众号正文片段.html` / `_work/wx-fragment.html` | 干净 `<section>` 正文片段（供第三方编辑器或 API 使用） | ✅ 仅正文片段 |
| API 直发草稿箱（`publish_draft.py`） | **真·一键导出**：标题、摘要、封面、正文图片（微信图床 URL）一次进草稿箱 | ✅ 调微信官方 `draft/add` 接口 |
| `文章.html` | 阅读版网页 / 预览 | ❌ 依赖 `<style>` 与 class，勿直接复制 |
| `文章.md` | Markdown 归档（含 YAML frontmatter，兼容 wenyan） | 供归档 |
| `发布信息.md` | 标题字数、摘要字数、备选标题、封面与配图清单、发布步骤与自检 | — |

## 全链路工作流

### 第 1 步：明确任务模式
- **纯排版模式**：用户给了已成形的文章（.md / .docx / .txt / 粘贴文本），只要求排版、做封面配图、导出发公众号。不要改写其实质内容；直接转 `blocks` 进第 4 步。
- **改写 / 写稿模式**：用户给素材（新闻链接、报告、口述想法），要求写公众号文章。默认走 **A/B/C 三版式**（见第 2 步），用户说「全自动 / 直接出稿 / 不用问」时自动选题并自选最合适的一版直接出完整成品。

### 第 2 步：写作方法论（三版式写作，来自 `tech-hotspot-dual-writing` 整合升级）
详细结构与语言规则见 **`references/three-style-writing.md`**（必读），合规自查见 **`references/compliance.md`**。

- **A 版 · 单点拆解型**（追热点、爆料解读）：反常识钩子（3 行内）→ 数字溯源（算出来的 vs 跑出来的）→ 现状基线 → 靠什么实现（2–4 招）→ 泼冷水（3 条质疑）→ 拔高本质 → 结论 + 互动。
- **B 版 · 对比反差型**（行业格局、多品牌路线）：N 方并列排比开场 → 逐个均衡展开（路线一句话 + 2–3 个数据 + 一句话总结）→ 反差收束到共同动作 → 趋势推演 + 平衡表达 → 回扣 + 时间锚 + 选择题互动。
- **C 版 · 个人亲历叙事型**（工具实测、AI Agent 工作流、踩坑复盘；**必须真用过，没用过坚决不选**）：反常识结果钩子（「55 分钟渲一条 76 秒视频，瓶颈居然不在显卡」）→ 旧习惯与预期对照 → 具体困境与真实数字 → 过程展示（原始指令/代码照贴，不润色成书面语）→ 认知升级金句 → 泼冷水与边界 → 可执行排查步骤 + 互动。

通用写作纪律：
- 事实三分法：**官方实测 / 爆料传闻 / 推算测算**必须分清并注明来源；不编造数字、引语、亲历细节。
- 手机阅读优先：每段 2–4 行（C 版 1–2 句成段），每 2–3 段安排一个「呼吸件」（`h2` / `quote` / `key` / `stats` / `pitfall` / `figure` / `note`）。
- 中文全角标点（代码块、URL、英文标识符内部除外）；生成 HTML 时直接用弯引号。

### 第 3 步：标题生成与摘要拟写（升级）
先用 `scripts/make_titles.py` 辅助生成与评分，再由你结合全文语感精修后写入 `content.json`：
```bash
python <SKILL>/scripts/make_titles.py --topic "选题关键词" --facts "核心数字1,核心数字2" --version C
python <SKILL>/scripts/make_titles.py --check-title "候选主标题" --check-summary "候选摘要"
```
规则：
- **标题**：提供 **1 个主标题 + 3–5 个备选标题**（放 `alt_titles`）。列表页截断线建议 **≤34 字**（硬上限 64 字符），封面大字与正文数字必须一致。
  - 必含具体信息点；优先「数字+反常识」「数字+亲历反差」「冲突反转」公式（用户历史爆款句式：`55 分钟渲一条 76 秒视频，瓶颈居然不在显卡`）。
  - 禁用诱导词：速看、马上删、惊呆了、不转不是 XX、震惊等。
- **摘要**：建议 **70–98 字**（硬上限 120 字），`主摘要 + 2 条备选摘要（alt_summaries）`。公式：`核心冲突/数字 + 反转或悬念 + 读完能得到什么`；不要照抄正文首句，不剧透所有答案。

### 第 4 步：选排版主题与组件（v2.0 核心）
读 **`references/themes-and-blocks.md`** 获取全部主题的色值、适用场景和 23 种块类型的完整 JSON 字段。

5 套内置主题（`content.json` 顶层写 `"theme": "tech"` 等，或 `"auto"` 自动按题材匹配）：

| theme ID | 中文名 | 版式语言（骨架级差异） | 最适合题材 |
|---|---|---|---|
| `paper` | 编辑部米色（杂志特稿风） | 居中 `— CHAPTER 01 —` + 上下细双线衬线标题、居中深褐大引号引文卡、双线框划重点 | 深度观点、行业观察、方法论长文（默认） |
| `tech` | 科技终端蓝（极客终端风） | `$ 01 ·` 命令行黑底标题（带 `[ EN ]`）、Mac 红黄绿圆点代码窗、`$ cat digest.md` 深色导读、`/* QUOTE */` | AI 实测、代码踩坑、工具教程、跑分数据 |
| `graphite` | 石墨极简风（瑞士直角风） | `5px` 粗黑顶横线 + `SEC.01 / EN`、全直角无圆角卡片、`■` 子标题、`[ ]` 方框划重点、`ABSTRACT` 裸排版导读 | 设计审美、科技评论、高端品牌观点 |
| `red` | 正红评论风（报刊红评风） | 红底白字方块编号 + 双红线衬线标题、2px 红框引文卡、红底白字标签划重点、粗红竖条导读 | 涨价/降价反转、行业博弈、力量感观点 |
| `olive` | 橄榄手记风（手账便签风） | 异形圆角胶囊编号 + 橄榄绿虚线分隔、黄底便签划重点（★ 顶条）、虚线便签导读、`☐` 勾选步骤清单 | 内刊复盘、踩坑手记、SOP 清单 |

块类型共 **23 种**（原有 9 种完全向后兼容）：
`lead` 导语、`p` 正文、`h2` 小节标题（自动配 `num`/`en`）、`quote` 深色引用卡、`key` 划重点卡、`bullets` 圆点列表、`steps` 编号步骤卡、`figure` 图片+图注（`style`: `art`/`shot`/`poster`；`.gif` 自动原图内嵌保动并带「GIF 动图」角标）、`end` 全文完，
**以及进阶扩展 14 种**：`h3` 药丸子标题、`toc` 精选导读、`code` 深/浅色代码块（`theme: dark/light`，等宽 `white-space:pre` 不折行、保留缩进且不受全角标点转换影响）、`note` 旁注/泼冷水框（`tone`: `info`/`warn`/`cool`）、`pitfall` 踩坑卡（`title`/`body`/`fix`）、`stats` 核心数据横排条（2–4 格）、`compare` 优化前后对比卡（`before`/`after`）、`table` 数据表格（`headers`/`rows`）、`cta` 文末互动签名卡、`divider` 分隔点，另有 `product`（产品/工具徽章卡：名称、价格、标签 chips、简介）。

行内标记（正文/阅读版/复制版三端通用）：
- `**加粗**`（主色加粗）、`==高亮==`（主题荧光底）、`++下划线++` 或 `<u>下划线</u>`、`` `行内代码` ``（等宽胶囊底色）。
- `auto_underline` 默认开启：每段主动挑选 1–3 个关键词/核心数字加主题色下划线（优先加粗短语与数字单位，普通段落也有兜底关键词提取），设 `"auto_underline": false` 可关闭。

### 第 5 步：封面图与正文配图制作（纯矢量，数字零幻觉）
**为什么不用 AI 生图做数据图/封面数字？** AI 生图里的中文和数字极易出错（`156%` 画成 `158%`），而你的文章靠真实数字取胜。本 skill 用 Pillow 2x 超采样矢量绘制，文字永远锐利、数字永远准确；需要真实场景/人物背景图时，可在封面 `spec` 里用背景素材（或用外部生图工具只出无字背景，再用脚本叠字）。

封面生成（一次出 2.35:1 `2000×851`、1:1 `1080×1080`、3:4 `1080×1440` 三尺寸独立构图 + 200px 缩略可读性检查图）：
```bash
python <SKILL>/scripts/make_visuals.py covers --spec covers_v2.json --out .
```
4 种封面模板（`template`），构图骨架各不相同：
- `contrast`：左大数字标题（`hero` + `headline`）+ 右侧数据面板（`stats` 带进度条装饰），最百搭；
- `data`：米白杂志底 + 顶部三格 KPI 卡矩阵（末格黑底反白）+ 右上角 `stamp` 红章 + 衬线大标题；
- `split`：上方高饱和撞色横带（`accent_band` 可指定颜色，带斜切条纹装饰）大标题 + 下方深色副题区；
- `minimal`：瑞士留白报纸风——细线内框、`01 / 栏目` 编号、大字标题 + 橙色局部高亮 + 底部英文/金句点缀。
配色 `palette`: `tech` / `paper` / `red` / `graphite` / `olive`。所有封面标题支持用 `{关键词}` 做局部高亮变色（例如 `"headline": "好的排版是{克制}出来的"`），主标题里用 `\n` 手动换行效果更好。

正文配图 6 种图表（宽 1080px）：
```bash
python <SKILL>/scripts/make_visuals.py figure --kind bar --spec fig.json --out images/fig1.png
```
- `bar` 横向对比条形图（耗时/价格/跑分对比，`items` 里指定 `highlight` 与 `display` 文本）
- `breakdown` 分段构成拆解图（把总时间/成本拆段并显示占比）
- `compare` 前后对比卡（`before`/`after` + 中间 `delta` 徽章，如 `61×`）
- `flow` 纵向流程步骤图（`steps` 数组，`title` + `text`）
- `cards` 多宫格要点卡（`items` 数组，适合「四招 / 六坑总览」）
- `poster` 竖版金句海报（结尾金句收口，1080×1440）

正文内配图频率：约每 600–900 字一张图，全文 3–8 张原创图表最佳；真实截图/新闻原图用 `figure` + `style: "shot"` 并写明出处。

### 第 5.5 步：智能排版与中文标点自动化（`scripts/preprocess.py`，构建时自动执行）
构建器在渲染前自动运行以下智能排版管线（均可用 `content.json` 顶层开关关闭）：
- **智能导语与摘要兜底**（`smart_intro` 默认开）：前几个块里没有 `lead` 时自动把首个实质段落提升为导语样式；未写 `summary` 时自动从首段提炼 ≤108 字摘要；`show_digest` 默认在文首渲染主题化导读卡（`digest_label` 改标签名）。
- **自动目录**（`auto_toc` 默认开）：全文 ≥3 个 `h2` 且没有 `toc` 块时，自动在导语后插入目录卡。
- **章节自动编号与末章符号**（`auto_number_h2` 默认开）：缺 `num` 自动补 `01 / 02...`，最后一章默认改成 `∞`（`tech` 主题为 `///`）；不想要末章替换设 `"auto_final_marker": false`。
- **每段 1–3 个关键词下划线**（`auto_underline` 默认开）。
- **中文全角标点**（`fullwidth_punct` 默认开）：正文/标题/摘要里的半角 `, ; : ? ! ( )` 自动转全角，成对英文双引号转弯引号；**代码块内文本、`code` 内的行内代码、URL、小数/千分位（`1,000` / `12:30`）原样保留**。
- **作者签名去重合并**（`merge_signature` 默认开）：多个 `cta` 自动合并成一个卡片（合并 `author`/`bio`），删除重复的「文 / XXX」签名段落，避免文末署名重复出现。

### 第 6 步：构建与合规校验
```bash
python <SKILL>/scripts/wechat_builder.py --content content.json --out . [--theme tech]
```
自动执行确定性校验 `validate_fragment`（不通过直接报错退出）：
- 禁用：`<style>`、`<script>`、`<div>`、`class`/`id`、`position`、`transform`、`var(--`、`linear-gradient`（含 radial）、`display:flex/grid`、`float`、`@media`、`@keyframes`、事件属性等；
- 所有 `<p>`/`<section>`/`<table>` 等标签必须带内联 `style`；
- 所有本地图片必须 `src="data:image/..."` 内嵌（GIF 原图 `data:image/gif` 保留动帧，普通图 JPEG），远程图床 `https://` 保留原链接；
- 中文文本必须用 `<span leaf="">` 包裹（防粘贴后样式丢失）；
- 普通内嵌图片统一压到宽 ≤1080 的 progressive JPEG（质量 84），GIF 保留原图字节不转 JPEG（微信粘贴 GIF 建议预览确认动效，若被微信转静态可在后台手动重传 `_work/wechat-images/` 里的 `.gif`）。

### 第 7 步：验收（交付前必做）
1. **剪贴板实测**（Node ≥ 22 + Edge/Chrome，必须全过）：
   ```bash
   node <SKILL>/scripts/test_clipboard.js --page "公众号一键复制版.html"
   ```
   25 项检查：剪贴板 `text/html` 图片齐全、无任何禁用样式、标题/摘要按钮复制内容逐字一致等。
2. **目视验收**：浏览器打开 `公众号一键复制版.html`（或截图 1280px 桌面与 390px 手机宽度）检查换行、卡片间距、代码块不换行溢出、封面缩略图主标题可读性。
3. **事实核对**：标题、摘要、封面、正文里的数字/人名/引语一致；来源与免责声明齐全。

### 第 8 步：一键导出到微信公众号（三条路径给用户选）

**路径 A（默认推荐，零配置）**：
打开 `公众号一键复制版.html` → 点「复制标题」「复制摘要」填入后台 → 点「复制正文（含 N 张图）」→ 到公众号正文区 Ctrl+V → 等图片自动转存完再保存预览。

**路径 B（官方 API 直发草稿箱，最省事）**：
```bash
# 前置：环境变量配置 WECHAT_APP_ID、WECHAT_APP_SECRET；公众号后台 IP 白名单加入当前公网 IP
python <SKILL>/scripts/publish_draft.py --content content.json --dir .
```
脚本自动上传永久封面拿 `thumb_media_id`、把正文 base64 图片逐张上传到微信官方图床（`mmbiz.qpic.cn`，永久有效不裂图）、调 `draft/add` 创建草稿。**只创建草稿、绝不自动群发**，提醒用户去 `mp.weixin.qq.com` 预览确认后手动发布。

**路径 C（第三方工具/编辑器）**：使用 `_work/wx-fragment.html` 干净正文片段。

## 常见坑（Gotchas）
- **不要用 `文章.html` 去复制到公众号**：它依赖 `<style>` 和 class，粘进去只剩纯文本；发布只用 `公众号一键复制版.html`。
- **正文文字里别字面写 `position:`、`class=`**：会触发防误用校验；代码演示一律用 `code` 块或改成中文描述。
- **多列组件用 `<table>` 不用 flex**：微信粘贴对 flex/grid 支持不稳定，本引擎的 `stats`、`compare` 内部已用 `<table>` 排版，稳妥不塌。
- **代码块用 `code` 块而非 `p`**：保留缩进与等宽字体，且不会被 `span leaf` 破坏；正文半角标点不会污染代码块。
- **C 版亲历体不能编经历**：没有真实使用过程就不要硬写「我」，改用 A 版单点拆解。
- **API 直发报 40164 错误**：本机公网 IP 不在公众号后台白名单，去后台「设置与开发 → 安全中心/基本配置 → IP 白名单」添加后重试。

## 文件说明
- `scripts/wechat_builder.py`：主构建器（主题渲染、块组件、图片压缩内嵌、Markdown/阅读版/一键复制版生成、合规校验）。
- `scripts/themes.py`：5 套主题色板与 23 种块的微信内联样式渲染器（`<span leaf>` 包裹、自动下划线）。
- `scripts/make_titles.py`：三版式标题公式生成、打分与字数红线校验、摘要评分。
- `scripts/make_visuals.py`：4 模板×3 尺寸封面生成 + 6 种正文数据图表生成（Pillow 2x 超采样）。
- `scripts/publish_draft.py`：微信官方草稿箱 API 一键发布（封面上传、正文图床转存、draft/add）。
- `scripts/test_clipboard.js`：CDP 无头浏览器真实剪贴板验收测试。
- `references/three-style-writing.md`：A/B/C 三版式完整写作结构、语言规则与自检清单。
- `references/themes-and-blocks.md`：5 套主题与 23 种块类型的字段手册和 JSON 示例。
- `references/compliance.md`：科技爆文信源三分法、数字冲突、平衡表达与免责声明模板。
- `references/editorial-playbook.md` / `wechat-paste-rules.md`：原深度改写手册与微信粘贴规则详解（保留）。
