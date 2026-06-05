# user-profile-extraction Spec

## ADDED Requirements

### Requirement: User profile extraction endpoint

The backend SHALL provide a POST endpoint for extracting user profile insights from a conversation turn.

#### Scenario: Valid extraction request

**Given** a conversation just completed with user message "RAG 的检索精度我一直搞不懂" and AI reply explaining RAG
**When** `POST /api/profile/update` is called with `{ conversation_id: 5, user_message: "...", reply_text: "..." }`
**Then** the LLM extracts `{ learning_style: "...", confusion_patterns: "...", recent_insights: "..." }`
**And** the result is merged into `user_profiles` via UserProfileDAO.upsert()
**And** profile_text is regenerated and stored
**And** the response returns `{ updated: true }`

#### Scenario: First profile creation for new user

**Given** the user has no existing row in `user_profiles`
**When** `POST /api/profile/update` is called
**Then** a new row is INSERTed with the extracted fields
**And** profile_text is generated from available fields
**And** Round 2 fields (knowledge_level, interaction_preferences) remain NULL

#### Scenario: LLM returns malformed JSON

**Given** the LLM extraction returns non-JSON text
**When** the JSON parse fails with json.JSONDecodeError
**Then** the error is silently caught and logged
**And** the response returns `{ updated: false }`
**And** the existing profile remains unchanged

#### Scenario: LLM call times out

**Given** the LLM extraction takes longer than 10 seconds
**When** the timeout fires
**Then** the extraction is silently aborted
**And** the response returns `{ updated: false }`

#### Scenario: Duplicate merge prevention

**Given** existing `confusion_patterns = "对 embeddings 概念感到困惑"`
**When** new extraction returns `confusion_patterns = "对 embedding 与向量检索的概念混淆不清"`
**And** the new text is a substring or near-match of the existing text
**Then** the new text is skipped (not appended)
**And** the stored value remains unchanged

### Requirement: LLM user profile extraction prompt

The LLMService SHALL have an extract_user_profile method using a structured prompt.

#### Scenario: Extract profile from conversation

**Given** user message "能再用商业案例解释一下 RAG 吗，上次那个代码例子我看不懂" and AI reply explaining with a business case
**When** `extract_user_profile(user_message, reply_text)` is called
**Then** a prompt is sent to the LLM asking to analyze: learning_style, confusion_patterns, recent_insights
**And** the LLM response is parsed as JSON object
**And** missing fields default to empty string ""
**And** the dict is returned

#### Scenario: No actionable signals in conversation

**Given** a very short conversation with no learning signals
**When** `extract_user_profile(user_message, reply_text)` is called
**Then** the LLM may return empty or terse fields
**And** empty fields are preserved as-is (not forced)

### Requirement: profile_text template generation

The UserProfileDAO SHALL generate profile_text locally via template, without LLM calls.

#### Scenario: Generate profile_text from filled fields

**Given** profile row has `learning_style = "喜欢用商业案例理解技术概念"` and `confusion_patterns = "常混淆 embedding 和向量检索"`
**When** `_build_profile_text(profile)` is called
**Then** the result is `"学习风格：喜欢用商业案例理解技术概念。常见困惑：常混淆 embedding 和向量检索"`
**And** no LLM API call is made

#### Scenario: profile_text truncation at 500 chars

**Given** the combined text from all fields exceeds 500 characters
**When** `_build_profile_text(profile)` is called
**Then** the result is truncated to exactly 500 characters

#### Scenario: All fields empty

**Given** all fields are NULL or empty
**When** `_build_profile_text(profile)` is called
**Then** the result is an empty string ""
**And** `_make_system_prompt()` skips the profile injection

### Requirement: System prompt injects user profile

When the user asks a question, the system prompt SHALL include the user's learning profile if available.

#### Scenario: User with profile asks a question

**Given** the user has a profile with `profile_text = "学习风格：...。常见困惑：..."`
**When** a chat request is processed
**Then** the system prompt includes a `## 用户学习画像` section
**And** the section appears after the `## 用户学习记忆` (knowledge points) section

#### Scenario: User with no profile asks a question

**Given** `UserProfileDAO.get(user_id)` returns None
**When** a chat request is processed
**Then** the system prompt does NOT include any `## 用户学习画像` section
**And** the knowledge points section (if present) is unaffected

### Requirement: Frontend triggers profile extraction asynchronously

The chat page SHALL trigger user profile extraction after each AI reply, alongside knowledge extraction.

#### Scenario: AI reply completes

**Given** the SSE stream fires `done: true`
**When** the post-processing pipeline finishes
**Then** `fetch('/api/profile/update', { method: 'POST', body: { conversation_id, user_message, reply_text } })` is called
**And** the fetch is NOT awaited (fire-and-forget)
**And** any fetch error is silently ignored with `.catch(() => {})`
**And** the existing knowledge extraction fetch is still called (both run in parallel)

#### Scenario: Profile extraction fetch fails

**Given** the profile extraction API returns 500
**When** the fetch resolves with error
**Then** no toast is shown
**And** the user's conversation flow is uninterrupted
**And** the knowledge extraction fetch is unaffected

### Requirement: Progress page profile card display

The progress page SHALL display a user profile card showing what the AI has learned about the user.

#### Scenario: User with profile visits progress page

**Given** the user has a profile with learning_style and confusion_patterns
**When** the progress page loads the profile data
**Then** a card titled "AI 眼中的你" is displayed
**And** the card shows learning style, knowledge level, and common confusion points
**And** the card includes the privacy note "这些信息仅用于优化你的学习体验，只有你能看到"

#### Scenario: New user with no profile visits progress page

**Given** the user has no profile data (API returns null or empty)
**When** the progress page loads
**Then** the card shows "多聊几次后，这里会出现你的学习画像"
**And** specific data fields are hidden

#### Scenario: Profile API call fails

**Given** the profile API returns 500
**When** the progress page loads
**Then** the card is silently hidden or shows a loading state
**And** no error toast is shown
