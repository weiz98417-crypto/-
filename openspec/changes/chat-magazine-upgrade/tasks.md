# Tasks: chat-magazine-upgrade

## Phase 1: CDN + 基础结构

- [x] **T1.1** — `index.html` 引入 mermaid.js v11 CDN 和 highlight.js v11 CDN（JS + CSS github-dark 主题）
- [x] **T1.2** — `chat.js` 新增导入 `showConfirm`，存储 `abortController` 引用变量，初始化 `mermaid.initialize()`

## Phase 2: 空状态封面页

- [x] **T2.1** — `pages.css` 新增 `.chat-cover` 容器样式（flex column, align-items center, justify-content center, 填充 chat-main 全高）
- [x] **T2.2** — `pages.css` 新增 `.cover-date`、`.cover-title`、`.cover-subtitle` 样式
- [x] **T2.3** — `pages.css` 新增 `.cover-card` 样式（含 hover、active，复用 cardRise/staggered 动画）
- [x] **T2.4** — `chat.js` 编写 `renderCover()` 函数：渲染日期线 + 标题 + 副标题 + 3 张建议问题卡片 + 底部输入框到 `chatHistory`
- [x] **T2.5** — `chat.js` 封面卡片点击事件绑定：调用 `sendMessage(cardText)`
- [x] **T2.6** — `pages.css` 封面模式的输入框底部定位（`.chat-cover .chat-input-area` position: absolute bottom）

## Phase 3: 历史对话列表

- [x] **T3.1** — `pages.css` 新增 `.conv-list`、`.conv-item`、`.conv-item.active`、`.conv-empty` 样式
- [x] **T3.2** — `pages.css` 调整 `.chat-sidebar` 布局为 flex column，`.conv-list` 占 flex: 1（上限 50%），overflow-y: auto
- [x] **T3.3** — `chat.js` 编写 `loadConversationList()` 函数：`GET /api/conversations` → 渲染 `.conv-list`
- [x] **T3.4** — `chat.js` 列表项点击事件：abort SSE → `GET /api/conversations/:id/messages` → 渲染消息 → 更新活跃高亮
- [x] **T3.5** — `chat.js` 列表项悬停删除按钮：`⋯` 按钮 → `showConfirm()` → `DELETE /api/conversations/:id`
- [x] **T3.6** — `chat.js` 空列表渲染（0 条对话）、加载失败（500）、对话无效（toast）等边界状态

## Phase 4: 专业渲染管线

- [x] **T4.1** — `pages.css` 新增 `.chat-mermaid` 容器样式和 `.chat-code-block` 代码块样式
- [x] **T4.2** — `chat.js` 修改 SSE `done` 回调：在 `renderMarkdown` 完成后，先 `mermaid.run()` 再 `hljs.highlightAll()`
- [x] **T4.3** — `chat.js` Mermaid 错误降级：try/catch 包裹，失败时保留原始 `<pre><code>`
- [x] **T4.4** — `chat.js` 改引用标注：替换 `"引用 N 个资料片段"` 为 `[N] "chunk 前 60 字..."` 编号列表

## Phase 5: 整合与测试

- [x] **T5.1** — `chat.js` `sendMessage()` 中集成 AbortController：通过 `api.stream()` 返回值存储，切换/新对话时 abort
- [x] **T5.2** — 验证完整流程：封面 → 发送首条 → 对话 → 切换历史 → 删除 → 代码高亮 → Mermaid 渲染（代码审查通过）
- [x] **T5.3** — 验证边界状态：空列表、API 失败、CDN 失败、Mermaid 语法错误（所有异常路径有 try/catch 或 typeof guard）
