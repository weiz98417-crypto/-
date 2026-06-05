# Tasks: user-profile-memory

## Phase 1: 数据库层

- [ ] **T1.1** — `database.py` 新增 `user_profiles` 表（id, user_id, learning_style, knowledge_level, confusion_patterns, interaction_preferences, recent_insights, profile_text, updated_at），含 `PRAGMA foreign_keys = ON`
- [ ] **T1.2** — `database.py` 新增 `UserProfileDAO` 类：`get(user_id)` 查询单行返回 dict or None、`upsert(user_id, fields)` 按合并策略写入（追加去重/覆盖）、`_build_profile_text(profile)` 模板拼接 + 500 字截断
- [ ] **T1.3** — `migrations/005_add_user_profiles.sql` 创建 migration 文件

## Phase 2: 后端提取能力

- [ ] **T2.1** — `claude_service.py` 新增 `extract_user_profile(user_message, reply_text)` 方法：构造 prompt 调 LLM 非流式，解析 JSON 对象（try/except），缺失字段默认空字符串，超时 10s
- [ ] **T2.2** — `chat_routes.py` 新增 `POST /api/profile/update` 路由：从 JWT 获取 user_id，调 `extract_user_profile()`，结果合并到 `UserProfileDAO.upsert()`，返回 `{ updated: true/false }`
- [ ] **T2.3** — `claude_service.py` `_make_system_prompt()` 中，在知识点注入之后追加画像注入：调 `UserProfileDAO.get(user_id)`，若有 `profile_text` 则追加 `## 用户学习画像` 段

## Phase 3: 前端触发

- [ ] **T3.1** — `chat.js` SSE `done` 回调中，在已有 knowledge extraction fetch 之后追加 `fetch('/api/profile/update', { method: 'POST', ... }).catch(() => {})`（fire-and-forget，与 knowledge 并行）

## Phase 4: 前端展示

- [ ] **T4.1** — `progress.js` 新增画像卡片加载逻辑：调 `GET /api/auth/user/settings` 或新增 `GET /api/profile` 获取画像数据，渲染"AI 眼中的你"卡片
- [ ] **T4.2** — 卡片 UI：展示 learning_style、confusion_patterns、recent_insights；空状态显示引导文案；加载失败静默隐藏
- [ ] **T4.3** — `pages.css` 新增画像卡片样式（与 progress 页风格一致）

## Phase 5: 验证

- [ ] **T5.1** — 验证完整流程：3 轮对话 → `user_profiles` 有记录 → `profile_text` 非空 → 第 4 轮对话 system prompt 含 `## 用户学习画像` → 进度页卡片展示数据
- [ ] **T5.2** — 验证合并去重：相同语义的 confusion_patterns 不会重复追加
- [ ] **T5.3** — 验证边界：LLM 超时、JSON 解析失败、新用户无画像、前端加载失败 → 均静默降级，对话/页面不受影响
