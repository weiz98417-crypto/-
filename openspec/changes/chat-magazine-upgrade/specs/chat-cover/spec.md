# chat-cover Spec

## ADDED Requirements

### Requirement: Cover layout replaces empty state

The chat page SHALL render a magazine-style cover when no conversation is active, replacing the previous `showEmpty()` placeholder.

#### Scenario: First visit to chat page

**Given** a user navigates to the chat page for the first time
**When** `renderChatPage()` executes and no conversation ID exists
**Then** the chat history area renders a `.chat-cover` containing date line, title, subtitle, 3 suggestion cards, and input area
**And** all elements enter with staggered animation (date line first, then title, then cards with 0.15s/0.22s/0.29s delays)

#### Scenario: User initiates new chat via button

**Given** a user is in an active conversation
**When** the user clicks "新对话" button
**Then** conversation state resets (`convId = null`)
**And** the cover page displays again with the same layout and animations

### Requirement: Suggested question cards trigger conversation start

The suggestion cards SHALL allow the user to start a conversation with one click.

#### Scenario: User clicks a suggestion card

**Given** the cover page is displayed with 3 suggestion cards
**When** the user clicks card "这个文档的核心论点是什么？"
**Then** `sendMessage("这个文档的核心论点是什么？")` is called immediately
**And** the cover naturally transitions away as the first message sends

### Requirement: Shared input element between cover and chat mode

The cover page and chat mode SHALL use the same `#chatInput` DOM element to avoid input duplication.

#### Scenario: User types in cover input and sends

**Given** the cover page is displayed
**When** the user types "Hello" in the input and presses Enter
**Then** the message is sent via `sendMessage("Hello")`
**And** the cover disappears as the conversation begins

#### Scenario: User focuses input on cover

**Given** the cover page is displayed
**When** the user focuses the input field
**Then** the cover remains visible until a message is actually sent

### Requirement: Three hardcoded suggestion questions

The suggestion cards SHALL display 3 preset questions, hardcoded in chat.js.

#### Scenario: Cover renders with suggestion cards

**Given** the cover page is displayed
**When** the cards render
**Then** 3 cards are visible with the texts:
- "这个文档的核心论点是什么？"
- "帮我总结最近学过的关键概念"
- "出一道题测试我的掌握程度"
