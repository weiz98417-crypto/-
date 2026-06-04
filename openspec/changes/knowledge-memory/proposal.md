## Why

封面页建议卡片"帮我总结最近学过的关键概念"依赖一个不存在的记忆系统。当前对话之间互相孤立，用户学过的知识点没有累积记录。需要一套轻量、自动的知识提取+查询机制来支撑这个功能。

## What Changes

- 新增 `POST /api/knowledge/extract` 接口，对话完成后异步提取知识点
- `LLMService` 新增 `extract_knowledge()` 方法，用 prompt 从 AI 回复中提取 2-5 个关键概念
- `KnowledgeDAO` 新增 `get_recent()` 方法，按时间倒序查询最近知识点
- System prompt 注入最近知识点上下文，让 AI 能感知用户的学习历程
- 前端 SSE done 回调中异步调用提取接口，静默执行

## Capabilities

### New Capabilities

- `knowledge-extraction`: 对话知识点自动提取——LLM 提取+数据库写入+上下文注入，全程异步静默

### Modified Capabilities

<!-- 无现有 spec -->

## Impact

- `backend/services/claude_service.py` — 新增 `extract_knowledge()` + system prompt 注入
- `backend/routes/chat_routes.py` — 新增 `POST /api/knowledge/extract`
- `backend/models/database.py` — `KnowledgeDAO.get_recent()` 新方法
- `frontend/js/pages/chat.js` — SSE done 后 fetch 提取接口
