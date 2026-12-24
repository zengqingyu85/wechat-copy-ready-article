# 主题与 21 种块类型字段手册（v2.0）

`content.json` 顶层通用字段：
- `title`（主标题）、`title_lines`（阅读版标题分行数组，可选）、`summary`（主摘要）
- `alt_titles`（备选标题数组）、`alt_summaries`（备选摘要数组）
- `theme`：`"paper" | "tech" | "graphite" | "red" | "olive" | "auto"`（`auto` 按正文关键词自动选）
- `auto_underline`：默认 `true`；不想自动加下划线设为 `false`
- `show_digest`：默认 `true`，在正文顶部显示导读卡（摘要内容）；不想在正文重复摘要可设 `false`
- `digest_label`：导读卡标签文字，默认 `"导读"`（如 `"核心速览"`）
- `kicker`：正文顶部栏目小标签（如 `"AI 工具实测复盘"`）
- `author`、`date`、`share_line`（默认 `"点赞 · 在看 · 转发"`）
- `cover_wide`、`cover_square`：封面路径（会在一键复制页顶部展示）
- `sources_title`、`sources[]`：参考资料与免责声明

行内标记：`**加粗**`、`==高亮==`、`++下划线++`、`<u>下划线</u>`、`` `行内代码` ``。标题和正文中的数字/型号用反引号或加粗均可。

## 块类型速查

### 1. 基础与标题
- `{"type":"lead","text":"开篇导语..."}`
- `{"type":"p","text":"正文段落，支持 **加粗** 与 ==高亮==。"}`
- `{"type":"h2","num":"01","title":"第一反应是错的","en":"WRONG ASSUMPTION"}`（`en` 英文小标签在 tech 等主题下显示）
- `{"type":"h3","text":"如果我在这一步就动手改代码"}`
- `{"type":"toc","label":"本文看点","items":["坑在哪：一行截图调用吃掉 99% 时间","怎么改：画布直读 + 自动回退","可复用：四步定位法"]}`（不写 `items` 时自动取前 3 个 `h2` 标题）

### 2. 强调、引用与旁注
- `{"type":"quote","text":"先干掉截图，\n**编码优化才有意义**。", "source":"实测复盘"}`
- `{"type":"key","label":"划重点","text":"**一句话结论。** 最想让人记住的判断。"}`
- `{"type":"note","tone":"warn","label":"注意","text":"警告或重要补充。"}`（`tone`：`info` 默认 / `warn` 橙黄警示 / `cool` 灰底冷处理）
- 泼冷水专用：`{"type":"note","tone":"cool","label":"泼冷水","text":"别把爆利好想成马上能买到的现货。"}`

### 3. 踩坑与代码（实测复盘刚需）
- `{"type":"pitfall","num":"1","title":"把默认值写死成 GPU 编码器","body":"在自家 AMD 机器上跑得好好的 h264_amf，换到 N 卡机器直接报错。FFmpeg 列出编码器，不代表驱动真能用。","fix":"默认值改成 auto，启动时真编 5 帧按 NVENC → AMF → QSV 顺序探测，都不行再回退 CPU。"}`
- `{"type":"code","label":"renderer.js","text":"window.__EXPLAINER_CAPTURE__ = (quality) => {\n  if (glCanvas || hasDom || !this.canvas) return null;\n  return this.canvas.toDataURL('image/jpeg', quality);\n};"}`（也可用 `"lines": ["line1","line2"]`）

### 4. 数据与对比
- `{"type":"stats","items":[{"value":"1.2%","label":"换 GPU 编码提升"},{"value":"1989 ms","label":"单帧截图耗时"},{"value":"54.6 s","label":"优化后整片耗时"}]}`（最后一格自动高亮为深色底）
- `{"type":"compare","before":{"title":"原流程","value":"55 min 24 s","text":"逐帧整页截图"},"after":{"title":"画布直读 + GPU","value":"54.6 s","text":"canvas.toDataURL"}}`
- `{"type":"table","headers":["方案","耗时","结论"],"rows":[["CPU 软编码","0.88 s","基线"],["GPU 硬编码","0.68 s","仅快 22%"]]}`
- `{"type":"bullets","items":["要点一：**关键词** + 解释","要点二"]}`
- `{"type":"steps","items":["**第一步**：分段计时，不要只测总耗时","**第二步**：找最大项"]}`

### 5. 图片、分隔与收尾
- `{"type":"figure","src":"images/fig1.png","style":"art","caption":"一句话图注（建议 ≤40 字）"}`（`style`：`art` 100% 宽图表 / `shot` 截图窄图 86% 居中 / `poster` 海报 78% 居中）
- `{"type":"divider"}`
- `{"type":"cta","author":"宇哥","bio":"专注 AI 工具实测与数码效率","text":"你也在用 AI 做视频吗？评论区聊聊你卡在哪一步——是配音对齐、字幕时间轴，还是莫名其妙的渲染等待。"}`
- `{"type":"end"}`
