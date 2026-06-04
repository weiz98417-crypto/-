# chat-professional-rendering Spec

## ADDED Requirements

### Requirement: Mermaid diagrams render after streaming completes

Mermaid code blocks SHALL be rendered as SVG diagrams after the SSE stream finishes, not during streaming.

#### Scenario: AI response contains a valid Mermaid block

**Given** an SSE stream completes with `done: true`
**And** the AI response contains a markdown fenced code block with language `mermaid`
**When** the post-processing pipeline runs
**Then** `mermaid.run()` converts the `<pre><code class="language-mermaid">` to an SVG diagram
**And** the SVG is displayed inside a `.chat-mermaid` wrapper

#### Scenario: AI response contains invalid Mermaid syntax

**Given** an SSE stream completes
**And** the AI response contains ````mermaid` with invalid syntax
**When** `mermaid.run()` throws an error
**Then** the error IS silently caught
**And** the original `<pre><code>` text block is preserved unchanged
**And** no error message is displayed to the user

#### Scenario: Mermaid is not rendered during streaming

**Given** an SSE stream is in progress
**And** chunk data contains partial ````mermaid` content
**When** `renderMarkdown()` updates the message DOM incrementally
**Then** the mermaid code block displays as plain text
**And** no SVG rendering is attempted until `done: true` fires

### Requirement: Code blocks get syntax highlighting after streaming

Code blocks SHALL receive syntax highlighting via highlight.js after the SSE stream finishes.

#### Scenario: AI response contains code blocks

**Given** an SSE stream completes with `done: true`
**And** the AI response contains a ````python` code block
**When** `hljs.highlightAll()` runs on the completed message element
**Then** the code block receives Python syntax highlighting (github-dark theme)

#### Scenario: highlight.js CDN fails to load

**Given** the highlight.js CDN script failed to load
**When** the post-processing pipeline reaches the highlight step
**Then** `typeof hljs` check returns `undefined`
**And** the code block is skipped and remains as plain `<pre><code>` text
**And** no error is thrown or displayed

### Requirement: Citation sources render as numbered list

The source chunks from RAG retrieval SHALL render as a numbered list instead of plain text.

#### Scenario: AI response has sources from document retrieval

**Given** the SSE `done` event payload contains `sources: ["chunk_text_content_1", "chunk_text_content_2"]`
**When** the post-processing pipeline runs
**Then** a `.chat-sources` block is appended to the message
**And** it renders:
```
[1] "chunk_text_content_1 truncated to first 60 chars if long..."
[2] "chunk_text_content_2 truncated to first 60 chars if long..."
```

#### Scenario: AI response has no sources

**Given** the SSE `done` event payload contains `sources: []`
**When** the post-processing pipeline runs
**Then** no `.chat-sources` block is rendered
**And** no "引用 N 个资料片段" text is displayed

### Requirement: Post-processing pipeline order is correct

The rendering operations SHALL execute in a specific order to avoid formatting conflicts.

#### Scenario: Full pipeline execution

**Given** an SSE stream completes
**When** the `done` callback executes
**Then** operations run in this order:
1. Remove typing-dots indicator
2. `mermaid.run()` — render mermaid SVGs first (before hljs touches the DOM)
3. `hljs.highlightAll()` — apply syntax highlighting to remaining code blocks
4. Render `sources` citation block

### Requirement: CDN dependencies are loaded

The page SHALL load mermaid.js and highlight.js from CDN.

#### Scenario: CDN scripts load successfully

**Given** the browser loads index.html
**When** the script tags for mermaid.js and highlight.js are processed
**Then** `window.mermaid` and `window.hljs` are available
**And** `mermaid.initialize({ theme: 'neutral', startOnLoad: false })` is called once during chat.js init
