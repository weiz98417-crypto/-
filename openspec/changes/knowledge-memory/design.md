# Design: knowledge-memory

## Approach

LLM 自动提取。对话流式完成后，把 AI 回复发给同一条 LLM 管线，用 prompt 提取知识点存入现有 `knowledge_points` 表。零新依赖、极简改动。

## Architecture

```
用户发消息 → SSE 流式回复 → done 回调
  ├── postProcessMessage()  (Mermaid / highlight / citations)
  └── fetch POST /api/knowledge/extract  (异步，不等待)
         └── ClaudeService.extract_knowledge(reply_text)
               └── LLM prompt: "提取 2-5 个知识点，返回 JSON 数组"
                     └── KnowledgeDAO.upsert(topic, mastery="learning")

下次对话:
  chat() → system prompt 注入 KnowledgeDAO.get_recent(20)
    → "用户最近学过的概念：RAG, 向量检索, Prompt Engineering"
```

## Key Decisions

- **异步执行**：前端 fetch 触发后端提取，不使用 await，提取失败不影响对话
- **复用 LLM**：同一个 LLMService 实例，非流式调用
- **静默失败**：所有异常路径 silent catch，不 toast
- **Prompt 注入**：在 system prompt 末尾追加知识点上下文，不侵占原有逻辑

## Dependencies

- 无新依赖。复用现有 `LLMService`、`KnowledgeDAO`、`knowledge_points` 表
