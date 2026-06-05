/* 智能对话页面 v2.4 — 杂志访谈升级 */

import { api } from '../api.js';
import { createEl, renderTopbar, showConfirm } from '../components.js';
import { renderMarkdown, escapeHtml, showToast } from '../utils.js';

export function renderChatPage() {
  renderTopbar('chat');

  // Init mermaid once
  if (typeof mermaid !== 'undefined') {
    mermaid.initialize({ theme: 'neutral', startOnLoad: false });
  }

  const content = document.getElementById('mainContent');
  content.innerHTML = `
    <div class="chat-page">
      <div class="page-header">
        <h2>智能对话</h2>
      </div>

      <!-- 左侧栏 -->
      <div class="chat-sidebar">
        <div class="sidebar-label">对话历史</div>
        <div class="conv-list" id="convList"></div>
        <div class="conv-list-divider"></div>
        <div class="sidebar-controls">
          <div>
            <div class="sidebar-label">关联文档</div>
            <select id="docSelect">
              <option value="">通用问答</option>
            </select>
          </div>
          <div>
            <div class="sidebar-label">模型</div>
            <div id="modelDisplay" class="sidebar-value">加载中...</div>
          </div>
          <button id="newChatBtn" class="btn btn-ghost">新对话</button>
        </div>
      </div>

      <!-- 主对话区 -->
      <div class="chat-main">
        <div id="chatHistory" class="chat-history"></div>
        <div class="chat-input-area" id="chatInputArea">
          <textarea id="chatInput" placeholder="输入问题，Enter 发送，Shift+Enter 换行" rows="1"></textarea>
          <button id="sendBtn" class="btn btn-primary">发送</button>
        </div>
      </div>
    </div>
  `;

  let convId = null;
  let abortController = null;
  const chatHistory = document.getElementById('chatHistory');
  const chatInput = document.getElementById('chatInput');
  const convList = document.getElementById('convList');

  loadDocOptions();
  loadModelDisplay();
  loadConversationList(true);
  renderCover();

  // ── Cover page ──
  function renderCover() {
    const now = new Date();
    const dateStr = `${now.getFullYear()} 年 ${now.getMonth() + 1} 月 ${now.getDate()} 日`;

    chatHistory.innerHTML = `
      <div class="chat-cover">
        <div class="cover-date">${dateStr}</div>
        <div class="cover-title">AI 学习助手</div>
        <div class="cover-subtitle">系统化掌握 AI 领域知识</div>
        <div class="cover-cards">
          <div class="cover-card" data-question="这个文档的核心论点是什么？">
            这个文档的核心论点是什么？
          </div>
          <div class="cover-card" data-question="帮我总结最近学过的关键概念">
            帮我总结最近学过的关键概念
          </div>
          <div class="cover-card" data-question="出一道题测试我的掌握程度">
            出一道题测试我的掌握程度
          </div>
        </div>
      </div>
    `;

    // Card click → send message
    chatHistory.querySelectorAll('.cover-card').forEach(card => {
      card.addEventListener('click', () => {
        const q = card.dataset.question;
        chatInput.value = q;
        sendMessage();
      });
    });
  }

  document.getElementById('newChatBtn').addEventListener('click', () => {
    if (abortController) { abortController.abort(); abortController = null; }
    convId = null;
    renderCover();
    loadConversationList();
  });

  // ── Conversation history list ──
  async function loadConversationList(showSpinner = false) {
    if (showSpinner) {
      convList.innerHTML = '<div style="text-align:center;padding:12px"><span class="spinner"></span></div>';
    }
    try {
      const data = await api.get('/conversations');
      if (data && data.conversations) {
        if (data.conversations.length === 0) {
          convList.innerHTML = '<div class="conv-empty">暂无对话</div>';
          return;
        }
        convList.innerHTML = '';
        data.conversations.forEach(c => {
          const item = createEl('div', { className: `conv-item${c.id === convId ? ' active' : ''}` });
          item.innerHTML = `
            <div class="conv-item-title">${escapeHtml(c.title)}</div>
            <div class="conv-item-meta">${c.message_count || 0} 条消息</div>
            <button class="conv-item-delete" title="删除">⋯</button>
          `;
          item.addEventListener('click', (e) => {
            if (e.target.classList.contains('conv-item-delete')) return;
            switchConversation(c.id);
          });
          item.querySelector('.conv-item-delete').addEventListener('click', (e) => {
            e.stopPropagation();
            deleteConversation(c.id, item);
          });
          convList.appendChild(item);
        });
      }
    } catch (e) {
      convList.innerHTML = '<div class="conv-empty">加载失败 <button class="btn btn-ghost btn-sm" id="retryConvList">重试</button></div>';
      document.getElementById('retryConvList')?.addEventListener('click', () => loadConversationList(true));
    }
  }

  async function switchConversation(id) {
    if (abortController) { abortController.abort(); abortController = null; }
    try {
      const data = await api.get(`/conversations/${id}`);
      convId = id;
      if (data && data.messages) {
        chatHistory.innerHTML = '';
        data.messages.forEach(m => {
          addMessage(m.role, m.content);
        });
      }
      loadConversationList();
    } catch (e) {
      if (e.message && e.message.includes('404')) {
        showToast('对话已不存在', 'error');
        convId = null;
        renderCover();
        loadConversationList();
      } else {
        showToast('加载对话失败', 'error');
      }
    }
  }

  async function deleteConversation(id, itemEl) {
    const confirmed = await showConfirm('确定要删除该对话吗？');
    if (!confirmed) return;
    try {
      await api.delete(`/conversations/${id}`);
      if (convId === id) {
        convId = null;
        renderCover();
      }
      loadConversationList();
    } catch (e) {
      showToast('删除失败，请重试', 'error');
    }
  }

  // ── Send message (SSE with AbortController) ──
  async function sendMessage() {
    const message = chatInput.value.trim();
    if (!message) return;

    const docSelect = document.getElementById('docSelect');
    const docId = docSelect.value || null;

    if (chatHistory.querySelector('.chat-cover')) {
      chatHistory.innerHTML = '';
    }

    addMessage('user', message);
    chatInput.value = '';
    chatInput.style.height = 'auto';

    if (!convId) {
      try {
        const r = await api.post('/conversations', { title: message.slice(0, 30), document_id: docId ? parseInt(docId) : null });
        if (r && r.id) convId = r.id;
      } catch (e) {
        showToast('发送失败，请重试', 'error');
        return;
      }
    }

    const aiMsg = addMessage('assistant', '', true);
    const textEl = aiMsg.querySelector('.msg-text');
    let rawText = '';

    abortController = api.stream(
      `/conversations/${convId}/messages`,
      { message, document_id: docId ? parseInt(docId) : null, stream: true },
      chunk => {
        rawText += chunk;
        textEl.innerHTML = renderMarkdown(rawText);
        chatHistory.scrollTop = chatHistory.scrollHeight;
      },
      data => {
        aiMsg.querySelector('.typing-dots')?.remove();
        abortController = null;
        // Post-processing pipeline
        postProcessMessage(aiMsg, data.sources);
        loadConversationList();
        // Async knowledge extraction (fire-and-forget)
        fetch('/api/knowledge/extract', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${localStorage.getItem('access_token')}` },
          body: JSON.stringify({ conversation_id: convId, reply_text: rawText })
        }).catch(() => {});
      },
      err => {
        aiMsg.querySelector('.typing-dots')?.remove();
        textEl.textContent += `\n[错误: ${err.message}]`;
        abortController = null;
      }
    );
  }

  // ── Post-processing: Mermaid + highlight + citations ──
  function postProcessMessage(msgEl, sources) {
    // 1. Mermaid rendering
    if (typeof mermaid !== 'undefined') {
      try {
        const mermaidEls = msgEl.querySelectorAll('pre code.language-mermaid');
        if (mermaidEls.length > 0) {
          mermaid.run({ nodes: Array.from(mermaidEls).map(el => el.parentElement) }).catch(() => {});
        }
      } catch (e) { /* silent fallback */ }
    }

    // 2. Code highlighting
    if (typeof hljs !== 'undefined') {
      try {
        msgEl.querySelectorAll('pre code').forEach(block => {
          if (!block.classList.contains('language-mermaid')) {
            hljs.highlightElement(block);
          }
        });
      } catch (e) { /* silent fallback */ }
    }

    // 3. Citation annotation
    if (sources && sources.length > 0) {
      const srcDiv = document.createElement('div');
      srcDiv.className = 'chat-sources';
      srcDiv.innerHTML = sources.map((s, i) => {
        const text = typeof s === 'string' ? s : (s.content || JSON.stringify(s));
        const truncated = text.length > 60 ? text.slice(0, 60) + '...' : text;
        return `<div>[${i + 1}] "${escapeHtml(truncated)}"</div>`;
      }).join('');
      msgEl.appendChild(srcDiv);
    }
  }

  // ── Event binding ──
  document.getElementById('sendBtn').addEventListener('click', sendMessage);
  chatInput.addEventListener('keydown', e => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage(); }
  });
  chatInput.addEventListener('input', () => {
    chatInput.style.height = 'auto';
    chatInput.style.height = Math.min(chatInput.scrollHeight, 120) + 'px';
  });
}

// ── Shared helpers ──

function addMessage(role, content, isStreaming = false) {
  const chatHistory = document.getElementById('chatHistory');
  const cls = role === 'user' ? 'chat-user' : 'chat-assistant';
  const div = createEl('div', { className: `chat-message ${cls}` });

  if (isStreaming) {
    div.innerHTML = '<span class="msg-text" style="white-space:pre-wrap"></span><div class="typing-dots"><span></span><span></span><span></span></div>';
  } else {
    const rendered = role === 'assistant' ? renderMarkdown(content) : escapeHtml(content);
    div.innerHTML = `<span class="msg-text" style="white-space:pre-wrap">${rendered}</span>`;
  }
  chatHistory.appendChild(div);
  chatHistory.scrollTop = chatHistory.scrollHeight;
  return div;
}

async function loadDocOptions() {
  try {
    const data = await api.get('/documents');
    if (data && data.documents) {
      const sel = document.getElementById('docSelect');
      data.documents.filter(d => d.status === 'parsed').forEach(d => {
        const opt = document.createElement('option');
        opt.value = d.id;
        opt.textContent = d.filename;
        sel.appendChild(opt);
      });
    }
  } catch (e) { /* ignore */ }
}

async function loadModelDisplay() {
  try {
    const data = await api.get('/models');
    const el = document.getElementById('modelDisplay');
    if (data && data.current && el) {
      el.textContent = data.current;
    }
  } catch (e) {
    const el = document.getElementById('modelDisplay');
    if (el) el.textContent = 'DeepSeek V4 Flash';
  }
}
