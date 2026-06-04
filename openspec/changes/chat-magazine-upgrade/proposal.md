## Why

聊天页面存在三个体验缺陷，直接影响使用感受：(1) 无对话时整个页面空白，只有一行灰字，设计感缺失；(2) 虽然后端已完整支持对话历史 CRUD（`/api/conversations`），前端从未调用，用户无法查看或切换到之前的对话；(3) AI 回复中的代码块、Mermaid 图表只能纯文本展示，引用来源仅显示一行"引用 N 个资料片段"，缺乏专业感。

三个问题都属于"后端已就绪，纯前端缺位"的类型，改动范围小、风险低、效果显著。

## What Changes

- 空状态从 `showEmpty()` 替换为杂志封面页：日期线 + 大字标题 + 3 张建议问题卡片 + 底部输入框
- 左侧栏上部新增可滚动的历史对话列表，支持点击切换和删除
- 消息流式完成后自动对 Mermaid 代码块渲染为 SVG，代码块执行语法高亮
- 引用来源从纯文本改为 `[1] "内容前 60 字..."` 编号列表
- 新增 SSE AbortController 管理，切换对话时干净断开连接

## Capabilities

### New Capabilities

- `chat-cover`: 聊天空状态封面页 -- 日期线、大字标题、建议问题卡片、共用输入框，入场动画
- `chat-history`: 历史对话列表 -- 侧栏内可滚动列表，点击加载/切换/删除对话，SSE 中断管理
- `chat-professional-rendering`: AI 回复增强渲染 -- Mermaid 流式后 SVG 渲染，highlight.js 代码高亮，引用编号标注

### Modified Capabilities

<!-- 无现有 spec，不涉及修改 -->

## Impact

- `frontend/index.html` -- 新增 mermaid.js + highlight.js CDN
- `frontend/js/pages/chat.js` -- 重写 renderChatPage：封面渲染、历史列表管理、AbortController、后处理管线
- `frontend/css/pages.css` -- 新增 ~120 行：`.chat-cover`、`.cover-card`、`.conv-list`、`.conv-item`、`.conv-empty`、`.chat-mermaid`、`.chat-code-block`、封面 staggered 动画
- 后端无改动
