## Why

当前的 `knowledge-memory` 系统只追踪"用户学过什么知识点"，没有追踪"用户是怎样学习的"。每次新对话，AI 都像个陌生人——不知道用户的偏好风格、不知道用户卡在哪些概念上、无法主动跟进之前的困惑。用户需要一套轻量的用户画像记忆系统，让 AI 在每次对话中越来越了解使用者。

## What Changes

- 新增 `user_profiles` 表（learning_style, confusion_patterns, recent_insights, profile_text 等结构化字段）
- 新增 `POST /api/profile/update` 接口，对话完成后异步提取用户画像
- `LLMService` 新增 `extract_user_profile()` 方法，用 prompt 从对话中提取学习风格、困惑模式、近期观察
- `UserProfileDAO` 支持 upsert（追加去重合并） + get + `_build_profile_text()` 模板生成
- `_make_system_prompt()` 注入画像文本（在知识点注入之后）
- 前端 chat.js SSE done 回调中追加 fire-and-forget 调用
- 前端 progress.js 新增"AI 眼中的你"画像展示卡片（含空状态处理）

## Capabilities

### New Capabilities

- `user-profile-extraction`: 对话用户画像自动提取——LLM 提取 + 追加去重合并 + 模板生成 profile_text + system prompt 注入 + 前端画像卡片展示，全程异步静默

## Impact

- `backend/models/database.py` — 新增 `user_profiles` 表 + `UserProfileDAO`（upsert, get, _build_profile_text）
- `backend/services/claude_service.py` — 新增 `extract_user_profile()` 方法；`_make_system_prompt()` 追加画像注入
- `backend/routes/chat_routes.py` — 新增 `POST /api/profile/update` 端点
- `backend/migrations/005_add_user_profiles.sql` — 新建 migration
- `frontend/js/pages/chat.js` — SSE done 回调追加 `/api/profile/update` fire-and-forget
- `frontend/js/pages/progress.js` — 新增"AI 眼中的你"画像卡片
- `frontend/css/pages.css` — 画像卡片样式
