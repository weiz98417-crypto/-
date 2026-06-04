# knowledge-extraction Spec

## ADDED Requirements

### Requirement: Knowledge extraction endpoint

The backend SHALL provide a POST endpoint for extracting knowledge points from AI reply text.

#### Scenario: Valid extraction request

**Given** a conversation just completed with AI reply text containing key concepts
**When** `POST /api/knowledge/extract` is called with `{ conversation_id: 5, reply_text: "RAG 是检索增强生成..." }`
**Then** the LLM extracts concepts like `["RAG", "检索增强生成"]`
**And** each concept is upserted into `knowledge_points` with `mastery_level = "learning"`
**And** the response returns `{ extracted: 2 }`

#### Scenario: LLM returns malformed JSON

**Given** the LLM extraction returns non-JSON text
**When** the JSON parse fails
**Then** the error is silently caught
**And** the response returns `{ extracted: 0 }`
**And** no exception propagates to the caller

#### Scenario: LLM call times out

**Given** the LLM extraction takes longer than 10 seconds
**When** the timeout fires
**Then** the extraction is silently aborted
**And** the response returns `{ extracted: 0 }`

#### Scenario: Database write fails

**Given** the LLM extraction succeeds but KnowledgeDAO.upsert throws
**When** the write fails
**Then** the error is silently caught
**And** no concepts are stored
**And** the response still returns 200

### Requirement: LLM knowledge extraction prompt

The LLMService SHALL have an extract_knowledge method using a structured prompt.

#### Scenario: Extract knowledge from AI reply

**Given** AI reply text "RAG（检索增强生成）通过外挂知识库提升回答准确性..."
**When** `extract_knowledge(text)` is called
**Then** a prompt is sent to the LLM: "从以下 AI 回答中提取 2-5 个关键知识点/概念。只返回 JSON 数组..."
**And** the LLM response is parsed as JSON array
**And** the array of concept strings is returned

### Requirement: KnowledgeDAO recent query

The KnowledgeDAO SHALL provide a method to query recently encountered knowledge points.

#### Scenario: Query recent knowledge points

**Given** the database has 15 knowledge points for user_id=3 across the past week
**When** `KnowledgeDAO.get_recent(limit=10, user_id=3)` is called
**Then** the 10 most recent knowledge points are returned
**And** each entry includes `topic`, `mastery_level`, `encounter_count`, `last_encountered_at`

### Requirement: System prompt injects knowledge context

When the user asks a question, the system prompt SHALL include recently learned concepts if available.

#### Scenario: User with learning history asks a question

**Given** the user has 5 recent knowledge points: ["RAG", "Fine-tuning", "Prompt Engineering", ...]
**When** a chat request is processed
**Then** the system prompt includes "用户最近学过的概念：RAG, Fine-tuning, Prompt Engineering"
**And** the AI can reference these concepts in its reply

#### Scenario: User with no learning history asks a question

**Given** KnowledgeDAO.get_recent returns an empty list
**When** a chat request is processed
**Then** the system prompt does NOT include any knowledge context line

### Requirement: Frontend triggers extraction asynchronously

The chat page SHALL trigger knowledge extraction after each AI reply completes, without blocking the UI.

#### Scenario: AI reply completes

**Given** the SSE stream fires `done: true`
**When** the post-processing pipeline finishes
**Then** `fetch('/api/knowledge/extract', { method: 'POST', body: { conversation_id, reply_text } })` is called
**And** the fetch is NOT awaited (fire-and-forget)
**And** any fetch error is silently ignored with `.catch(() => {})`

#### Scenario: Extraction fetch fails

**Given** the extraction API returns 500
**When** the fetch resolves with error
**Then** no toast is shown
**And** the user's conversation flow is uninterrupted
