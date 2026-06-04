# Design: chat-magazine-upgrade

## Approach

选择方案 B：杂志访谈升级。在 v2.2 杂志编辑风基础上，系统升级聊天空状态、历史对话、AI 回复渲染三个维度。纯前端改造，3 个文件。

## Architecture

```
chat.js (renderChatPage)
├── 封面模式 (coverMode = !convId && !isFirstMsgSent)
│   ├── .chat-cover ─── 日期线 + 标题 + 建议卡片 + 输入框
│   └── 首次发送 → coverMode = false → 过渡到对话模式
├── 对话模式
│   ├── sendMessage() ─── POST /conversations → SSE 流式
│   │   ├── AbortController 保存引用
│   │   └── done → 后处理管线: mermaid.run() + hljs.highlightAll()
│   └── loadConversation(id) ─── GET /conversations/:id/messages → 渲染
├── 侧栏
│   ├── .conv-list (可滚动, 侧栏 50% 高度)
│   │   ├── .conv-item ─── 对话项，点击切换
│   │   ├── .conv-item.active ─── 左边框 rust + 背景 rust-dim
│   │   ├── hover ⋯ 按钮 → showConfirm → DELETE → 回调
│   │   └── .conv-empty ─── "暂无对话" (0 条时)
│   ├── 分隔线
│   └── 原有控件 (文档选择 / 模型 / 新对话)
└── 错误处理
    ├── API 错误 → toast
    ├── Mermaid 失败 → 保留 <pre><code>
    └── CDN 失败 → 降级纯文本
```

## State Machine

```
         ┌──────────┐
         │  COVER   │  ← 首次进入 / 新对话 / 删除全部
         └────┬─────┘
              │ 发送首条消息
              ▼
         ┌──────────┐
    ┌───▶│  ACTIVE  │  ← 对话中 (convId 存在)
    │    └────┬─────┘
    │         │ 点击侧栏历史项
    │         ▼
    │    ┌──────────┐
    │    │  LOADING │  ← 加载历史对话
    │    └────┬─────┘
    │         │ 加载完成
    │         ▼
    │    ┌──────────┐
    └────│ DISPLAY  │  ← 显示历史消息
         └────┬─────┘
              │ 新对话按钮
              ▼
         ┌──────────┐
         │  COVER   │
         └──────────┘
```

## Data Flow

```
用户输入 → sendMessage(message)
  → 如果 !convId: POST /api/conversations {title: msg[:30]} → convId
  → POST /api/conversations/:id/messages {message, stream: true}
    → SSE chunk → renderMarkdown 增量更新
    → SSE done → mermaid.run() + hljs.highlightAll()
    → 更新侧栏列表 (re-fetch GET /api/conversations)

切换对话 → abortController.abort()
  → GET /api/conversations/:id/messages → 渲染历史
  → convId = id

删除对话 → DELETE /api/conversations/:id
  → 从列表移除 → 如果删除的是当前对话 → 回到 COVER
```

## Key Decisions

- **流式完成后渲染 Mermaid/highlight**：不在流式过程中渲染，避免解析未闭合的 `\`\`\`mermaid` 块导致错误
- **输入框共用**：封面和对话模式共用同一 `#chatInput` DOM，通过 CSS flex 布局自然过渡
- **切换时丢弃流式**：调用 `AbortController.abort()` 断开 SSE，不等完成
- **发到旧对话时追加**：`POST /api/conversations/:id/messages`，不创建新对话

## Dependencies

- mermaid.js v11 CDN
- highlight.js v11 CDN (github-dark 主题)
- 后端 API 不做任何改动 (已存在的 `/api/conversations` CRUD 和 SSE)
