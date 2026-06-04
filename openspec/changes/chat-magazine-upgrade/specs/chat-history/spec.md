# chat-history Spec

## ADDED Requirements

### Requirement: Conversation list loads on page render

The sidebar SHALL display a scrollable list of past conversations fetched from the backend.

#### Scenario: User opens chat page with existing conversations

**Given** the backend has 5 conversations for this user
**When** `renderChatPage()` calls `GET /api/conversations`
**Then** the sidebar renders a `.conv-list` with 5 `.conv-item` elements
**And** each item shows title, message count, and update time

#### Scenario: User has zero conversations

**Given** the backend returns an empty conversations array
**When** `GET /api/conversations` returns `{ conversations: [] }`
**Then** the sidebar renders `.conv-empty` with text "暂无对话"
**And** no `.conv-item` elements are rendered

#### Scenario: Conversation list API fails

**Given** the backend returns HTTP 500 from `GET /api/conversations`
**When** the list fetch completes
**Then** the sidebar shows "加载失败" text with a [重试] button
**And** clicking [重试] re-fetches `GET /api/conversations`

### Requirement: Clicking a conversation switches to it

The user SHALL be able to switch between conversations by clicking list items.

#### Scenario: User clicks a different conversation

**Given** the user is in conversation A (convId=1) with active SSE streaming
**When** the user clicks conversation B (convId=2) in the sidebar list
**Then** the SSE connection for convId=1 is aborted via `abortController.abort()`
**And** `GET /api/conversations/2/messages` is called
**And** the chat history renders all messages from conversation B
**And** convId is set to 2
**And** conversation B's list item receives `.active` class (rust left border + rust-dim background)

#### Scenario: Active conversation has visual indication

**Given** the user is in conversation with id=3
**When** the sidebar list is rendered
**Then** the `.conv-item` for id=3 has `border-left: 3px solid var(--rust)` and `background: var(--rust-dim)`

### Requirement: Conversations can be deleted

The user SHALL be able to delete conversations from the sidebar.

#### Scenario: User hovers and deletes a non-active conversation

**Given** the user is in conversation A
**When** the user hovers over conversation B in the list
**Then** a `⋯` delete button appears on conversation B
**When** the user clicks `⋯` and confirms "删除对话？"
**Then** `DELETE /api/conversations/B_id` is called
**And** conversation B is removed from the list
**And** the user remains in conversation A unchanged

#### Scenario: User deletes the currently active conversation

**Given** the user is viewing conversation A
**When** the user hovers over conversation A and clicks `⋯` and confirms deletion
**Then** `DELETE /api/conversations/A_id` is called
**And** conversation A is removed from the list
**And** the chat area returns to the cover page
**And** convId is set to null

#### Scenario: Delete API fails

**Given** `DELETE /api/conversations/:id` returns HTTP 500
**When** the deletion completes
**Then** a toast shows "删除失败，请重试"
**And** the conversation remains in the list

### Requirement: Sidebar layout has two sections

The sidebar SHALL be split into a scrollable conversation list (top) and static controls (bottom).

#### Scenario: Sidebar renders with two-zone layout

**Given** the chat page is loaded
**When** the sidebar renders
**Then** the top zone (`.conv-list`) occupies flex: 1 with max-height 50%, overflow-y auto
**And** a divider line separates the zones
**And** the bottom zone contains the original controls (document select, model display, new chat button)

### Requirement: SSE connections are cleaned up on switch

Active SSE streams SHALL be aborted when switching conversations.

#### Scenario: Switching conversation aborts in-progress stream

**Given** an SSE stream is actively downloading chunks for convId=1
**When** the user clicks a different conversation in the sidebar
**Then** `abortController.abort()` is called before fetching the new conversation
**And** the in-progress SSE connection is closed

### Requirement: Messages can load into old conversations

Sending a message in an existing conversation SHALL append, not create a new conversation.

#### Scenario: User sends message in a loaded old conversation

**Given** the user has switched to conversation with convId=5
**When** the user types a new message and presses Enter
**Then** `POST /api/conversations/5/messages` is called (not `POST /api/conversations`)
**And** the message is appended to conversation 5

### Requirement: Invalid conversation ID is handled gracefully

Switching to a deleted or non-existent conversation SHALL show an error.

#### Scenario: Loaded conversation is not found on server

**Given** `GET /api/conversations/:id/messages` returns HTTP 404
**When** the response is received
**Then** a toast shows "对话已不存在"
**And** the chat area returns to the cover page
