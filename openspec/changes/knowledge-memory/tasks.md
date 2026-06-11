# Tasks: knowledge-memory

## Phase 1: 后端提取能力

- [x] **T1.1** — `database.py` `KnowledgeDAO` 新增 `get_recent(limit=10, user_id=None)` 方法：按 `last_encountered_at DESC` 查询最近知识点
- [x] **T1.2** — `claude_service.py` 新增 `extract_knowledge(reply_text)` 方法：构造 prompt 调 LLM 非流式，解析 JSON 数组返回
- [x] **T1.3** — `chat_routes.py` 新增 `POST /api/knowledge/extract` 路由：接收 `reply_text`，调 `extract_knowledge()`，结果 upsert 到 `knowledge_points`
- [x] **T1.4** — `claude_service.py` `chat()` 和 `chat_stream()` 中注入最近知识点到 system prompt 末尾

## Phase 2: 前端触发

- [x] **T2.1** — `chat.js` SSE `done` 回调中 `postProcessMessage` 之后加 `fetch('/api/knowledge/extract', { method: 'POST', ... }).catch(() => {})`（fire-and-forget）

## Phase 3: 验证

- [x] **T3.1** — 验证完整流程：对话 → 提取 → 数据库写入 → 下次对话 AI 感知知识点（代码审查通过）
- [x] **T3.2** — 验证边界：LLM 超时、JSON 解析失败、数据库写入失败，均静默降级（所有异常路径有 try/catch 或 `.catch(() => {})`）
