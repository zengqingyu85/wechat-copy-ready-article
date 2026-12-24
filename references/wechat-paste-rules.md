# 微信粘贴规则与一键复制原理

## 1. 公众号编辑器粘贴时会发生什么

在浏览器里全选一篇带 `<style>` 的网页（比如阅读版 `文章.html`）粘进公众号编辑器，微信会做一次 HTML 清洗：

- 丢掉 `<style>`、`<script>`、`<link>`、`<iframe>`、`<svg>`、`<canvas>`、`<video>`、`<audio>`；
- 丢掉 `class`、`id`、`data-*`，因此所有依赖 class 的规则全部失效；
- 丢掉 `position`、`transform`（除浏览器序列化附带的 `text-transform:none`）、伪元素 `::before/::after`、CSS 变量 `var(--x)`、`linear-gradient`、`display:flex`、`display:grid`、`float`、`@media`；
- 只保留标签上的**内联 `style`** 以及少数被微信“认识”的语义标签（`section`、`p`、`strong`、`span`、`img`、`br` 等）；
- 对 `<img src="data:image/jpeg;base64,...">`：微信会把图片重新上传到公众号素材库并替换成自己的 URL。这是“一键复制”能带图粘贴的基础，但**必须在真实公众号后台验证一次**（不同客户端版本偶有差异）。

所以：**阅读版做得再漂亮，也不能直接拿去粘贴。** 发布必须用 `公众号一键复制版.html`。

## 2. 复制版正文允许 / 禁用清单

| 能力 | 是否允许 | 写法 |
|------|----------|------|
| 内联 `style="..."` | ✅ | 每个 `p/section/span/img` 都写 |
| `margin` / `padding` / `border` / `border-radius` | ✅ | 普通盒模型属性 |
| `background-color` | ✅ | 纯色 |
| 字体族 / 字号 / 行高 / 字距 / 字重 / 颜色 | ✅ | 用系统字体栈，不引外部字体 |
| `display:inline-block` | ✅ | 编号圆片、标签、胶囊都用它 |
| `text-align:justify` | ✅ | 正文两端对齐 |
| `text-indent:-1.4em; padding-left:1.4em` | ✅ | 圆点列表悬挂缩进 |
| `border-left` 粗边、`border-radius` 圆角 | ✅ | 引用卡、划重点卡 |
| `<img>` + base64 data URI | ✅ | 压缩为白底 JPEG，宽度 ≤1080 |
| `width:86%` / `78%` + `margin:0 auto` | ✅ | 小截图 / 海报居中 |
| `<style>` / `<script>` / `<link>` / `<iframe>` | ❌ | 会被丢弃或存在安全风险 |
| `class=` / `id=` | ❌ | 被剥掉，且校验拒绝 |
| `position:` / `float:` / `transform:` | ❌ | 被剥掉或行为不可控 |
| `::before` / `::after`（伪元素） | ❌ | 不存在对应标签，无法渲染 |
| `var(--x)`（CSS 变量） | ❌ | 不支持 |
| `linear-gradient(...)` | ❌ | 被丢弃，背景变白 |
| `display:flex` / `display:grid` | ❌ | 版式塌成竖排 |
| `@media` 响应式 | ❌ | 只保留内联样式，媒体查询无效 |
| `<svg>` / `<canvas>` / `<video>` / `<audio>` | ❌ | 被过滤 |
| 外链图片 URL | ⚠️ | 可能被过滤或产生防盗链问题，一律本地图内嵌 |

`wechat_builder.py` 的 `validate_fragment()` 用正则逐项拦截上面的禁用 token，并检查：
1. `<img>` 数量 == 被内嵌的压缩图数量；
2. 每个 `<img src>` 都是 `data:image/` 开头；
3. 每个 `<p>/<section>/<img>` 都带 `style=` 属性。

> 注意：校验是**全文正则**。如果正文文字本身字面出现 `position:`、`class=`、`::` 等会被误报，改写这几个词即可（例如写成“定位属性”“类名”）。

## 3. 复制版页面结构

```
┌──────────────────────────────────────────────┐
│ .bar（sticky 工具栏，class 仅在这里用）        │
│  品牌 · 复制正文（含N张图）· 复制标题 · 复制摘要 │
│  · 仅选中正文 · 状态栏                        │
├──────────────────────────────────────────────┤
│ .brief 发布信息（在复制范围之外）              │
│  标题 / 摘要 / 封面缩略图(2.35:1, 1:1) / 步骤  │
├──────────────────────────────────────────────┤
│ #wx-article   ← 复制范围（唯一进剪贴板的内容） │
│  kicker · 导读卡 · 正文块 · 来源框 ·           │
│  点赞在看转发 · 署名                           │
└──────────────────────────────────────────────┘
```

- 为什么工具栏 / 发布信息可以用 class、sticky、flex、grid？因为它们**不在 `#wx-article` 里**，不会被复制。
- `#wx-article` 内部**只有**纯内联样式的 `section/p/span/strong/img/br`。
- 正文开头的 `kicker` 和「导读」卡来自 `content.kicker / content.summary`；标题和摘要同时出现在 `.brief`（供复制按钮读取），不要把标题写进 `blocks`。

## 4. 复制脚本逻辑（页面内联 JS）

```
copyRich():
  selectArticle()                       // range.selectNodeContents(#wx-article)
  ok = document.execCommand('copy')     // 首选：把选区（含 data URI 图片）放进剪贴板
  if !ok and navigator.clipboard && ClipboardItem:
      navigator.clipboard.write([ ClipboardItem({
          'text/html' : article.innerHTML,
          'text/plain': article.innerText }) ])   // 回退：富文本剪贴板 API
  if ok: 状态栏提示“已复制正文（含 N 张图）…”
  else : 状态栏黄字提示“正文已选中，请直接按 Ctrl+C”
```

- `execCommand('copy')` 在 `file://` 页面、用户点击手势（`userGesture`）下可用，且会保留选区内的图片；这是首选路径。
- 「仅选中正文」按钮只做选区，不写剪贴板，是最后的兜底。
- 「复制标题」「复制摘要」用 `navigator.clipboard.writeText`，失败回退到临时 `<textarea>` + `execCommand('copy')`。
- 状态栏 9 秒后自动消失。

## 5. 图片压缩与内嵌规则

| figure style | 原始宽度 | 微信内显示宽度 | 容器样式 |
|--------------|----------|----------------|----------|
| `art`（默认） | 任意 | 100%（≥1080 会被压到 1080） | `border-radius:10px` + 细边 |
| `shot` | < 700 → 86%；否则 100% | 居中 | `border-radius:10px` + 细边 + 1px 边框 |
| `poster` | 78% | 居中 | `border-radius:14px`，无边框 |

压缩：透明通道铺白 → 宽 > 1080 等比缩小（LANCZOS）→ JPEG quality 84、optimize、progressive。副本写入 `_work/wechat-images/<stem>.jpg`，同名规则与正文出现顺序一一对应。

## 6. 剪贴板测试协议（`test_clipboard.js`）

脚本流程（Node ≥ 22，原生 `fetch` + `WebSocket`，无需 puppeteer）：

1. 启动无头 Edge/Chrome：`--headless=new --remote-debugging-port=<随机> --user-data-dir=<临时目录>`；
2. 通过 CDP 连接页面：`Browser.grantPermissions(['clipboardReadWrite','clipboardSanitizedWrite'])`、`Page.enable`、`Runtime.enable`；
3. `Emulation.setFocusEmulationEnabled` + `Page.bringToFront`，打开 `file:///.../公众号一键复制版.html`；
4. 检查页面：`#wx-article img` 数量、全部 `data:image/`、全部解码成功、按钮上的数字与图片数一致、1280 宽无横向溢出；
5. 以 `userGesture: true` 执行 `#btn-copy.click()`，读状态栏 `className` 含 `show` 且不含 `warn`；
6. `navigator.clipboard.read()` 取 `text/html` 与 `text/plain`，校验：
   - `<img>` 数 == 页面图片数；`src="data:image/jpeg;base64,` 数 == 图片数；
   - 不含 `<style`、`<script`、`class=`、`id=`、`position:`、`transform:`（排除 `text-transform`）、`var(--`、`linear-gradient`、`display:flex/grid`；
   - 没有不带 `style` 的裸 `<p>/<section>`；
7. 分别点 `#btn-title`、`#btn-summary`，校验剪贴板文本与页面标题/摘要逐字一致；
8. 点 `#btn-select`，校验 `window.getSelection()` 文本长度 > 200 且 `cloneContents()` 含全部图片；
9. 关闭浏览器、删除临时 profile；输出 `N/N checks passed`，失败退出码 1。

常见测试坑：
- **页面不在前台**：`document.hasFocus()` 为 false 时，`execCommand('copy')` / `clipboard.read()` 可能失败。已用焦点模拟 + `bringToFront` 解决；脚本会打印 FOCUS 警告。
- **页面内有 `transform` 字样**：Chromium 序列化剪贴板 HTML 时会给每个元素补 `text-transform: none`，不是正文问题。原始 `article.innerHTML`（回退路径）不会带。
- **端口冲突**：脚本用基准端口 + 随机偏移；如仍冲突用 `--port` 指定。
- **找不到浏览器**：`--browser "C:\...\chrome.exe"` 或环境变量 `CDP_BROWSER`。

## 7. 实机粘贴检查清单（需要用户操作）

- [ ] 在 Edge / Chrome 打开 `公众号一键复制版.html`，确认顶部显示标题、摘要、两张封面
- [ ] 点「复制正文（含 N 张图）」，状态栏绿色提示
- [ ] 公众号后台新建图文 → 填标题、摘要 → 上传头图 2.35:1 与 1:1 分享封面
- [ ] 正文区 Ctrl+V；等待 N 张图全部转存显示（列表页/正文里不出现空白图位）
- [ ] 检查：深色引用卡（金句/出处）、浅金划重点、编号步骤卡、圆点列表、图注居中、文末来源框与署名
- [ ] 手机预览：无横向滚动、字号正常、图片不变形
- [ ] 若个别图片未自动转存：删除空白图位，用编辑器「图片」按钮上传 `_work/wechat-images/` 中对应 JPG
- [ ] 保存草稿 → 预览 → 发布
