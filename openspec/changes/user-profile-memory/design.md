# Design: user-profile-memory

## Approach

LLM 自动提取用户画像。对话流式完成后，把用户消息+AI 回复发给同一条 LLM 管线，用 prompt 提取学习风格、困惑模式、近期观察，追加去重合并进新的 `user_profiles` 表，再用纯模板生成 `<500 字的 profile_text` 注入 system prompt。和 `knowledge-memory` 完全相同的架构模式，零新依赖。

## Architecture

```
用户发消息 → SSE 流式回复 → done 回调
  ├── postProcessMessage() (Mermaid / highlight / citations)
  ├── fetch POST /api/knowledge/extract (已有，异步)
  └── fetch POST /api/profile/update   (新增，异步)
         └── LLMService.extract_user_profile(user_message, reply_text)
               └── LLM prompt: "分析这段对话，提取学习风格、困惑模式、近期观察"
                     └── JSON parse → 追加去重合并 → UserProfileDAO.upsert()
                           └── _build_profile_text() → 模板拼接 → 500字截断

下次对话:
  _make_system_prompt()
    → 注入 KnowledgeDAO.get_recent(20) → "用户最近学过的概念：..."
    → 注入 UserProfileDAO.get() → "## 用户学习画像\n学习风格：...。常见困惑：..."
```

## Key Decisions

- **异步执行**：与 knowledge-extraction 相同的 fire-and-forget 模式，提取失败不影响对话
- **追加去重合并**：learning_style 和 confusion_patterns 追加（分号拼接+子串去重），recent_insights 覆盖
- **模板生成 profile_text**：不调用 LLM，纯 Python 字符串拼接 + 500 字硬截断，零额外成本
- **Round 2 预留字段**：knowledge_level 和 interaction_preferences 列已建但 Round 1 不填充，由后续交互自适应层使用
- **静默失败**：所有异常路径 silent catch，错误写入 Flask app.logger

## Merge Strategy

| 字段 | 策略 | 说明 |
|---|---|---|
| `learning_style` | 追加去重 | 分号拼接；子串匹配去重 |
| `confusion_patterns` | 追加去重 | 同上，避免语义重复 |
| `recent_insights` | 覆盖 | 始终写入最新观察 |
| `knowledge_level` | 暂不更新 | Round 2 填充 |
| `interaction_preferences` | 暂不更新 | Round 2 填充 |

## Dependencies

- 无新依赖。复用现有 `LLMService`、异步提取模式、`_make_system_prompt()` 注入点
- 依赖已完成的 `knowledge-memory` change（复用其异步调用链和 system prompt 注入模式）
