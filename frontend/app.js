/**
 * CryptoAdvisor AI — Frontend Application Logic
 * 
 * Features:
 * - Server-Sent Events (SSE) streaming consumer using ReadableStream
 * - Multi-Agent State Tracking (Price Agent, Research Agent, Reporter Agent)
 * - Real-time Markdown rendering via Marked.js & DOMPurify
 * - Session Management and Persistence via localStorage
 * - Backend Health Monitoring & Status Pill
 * - Interactive UI Actions (Copy Report, Download .md, Quick Prompts)
 */

(function () {
  'use strict';

  // ── Configuration & State ──────────────────────────────────────────────────
  const STORAGE_KEY_SESSION = 'crypto_advisor_session_id';
  const STORAGE_KEY_MODE = 'crypto_advisor_env_mode';
  const config = window.CRYPTO_ADVISOR_CONFIG || {};

  let cloudUrl = config.cloudApiUrl || '';
  let currentMode = localStorage.getItem(STORAGE_KEY_MODE) || (cloudUrl ? 'cloud' : 'local');

  function getActiveApiUrl() {
    if (currentMode === 'cloud' && cloudUrl) {
      return cloudUrl.replace(/\/$/, '');
    }
    if (window.location.origin.includes(':8000') || window.location.origin.startsWith('http://localhost') || window.location.origin.startsWith('http://127.0.0.1')) {
      return window.location.origin;
    }
    return 'http://localhost:8000';
  }

  let sessionId = localStorage.getItem(STORAGE_KEY_SESSION);
  if (!sessionId) {
    sessionId = 'session_' + Math.random().toString(36).substring(2, 11);
    localStorage.setItem(STORAGE_KEY_SESSION, sessionId);
  }

  let isGenerating = false;
  let abortController = null;
  let chatHistory = [];

  // Configure marked options
  if (window.marked) {
    marked.setOptions({
      gfm: true,
      breaks: true,
    });
  }

  // ── DOM Element References ─────────────────────────────────────────────────
  const chatScrollContainer = document.getElementById('chat-scroll-container');
  const welcomeView = document.getElementById('welcome-view');
  const messagesList = document.getElementById('messages-list');
  const chatForm = document.getElementById('chat-form');
  const promptInput = document.getElementById('prompt-input');
  const btnSend = document.getElementById('btn-send');
  const sendIcon = document.getElementById('send-icon');
  const loadingSpinner = document.getElementById('loading-spinner');
  const btnNewChat = document.getElementById('btn-new-chat');
  const backendStatusBadge = document.getElementById('backend-status-badge');
  const backendStatusDot = document.getElementById('backend-status-dot');
  const backendStatusText = document.getElementById('backend-status-text');
  const btnEnvLocal = document.getElementById('btn-env-local');
  const btnEnvCloud = document.getElementById('btn-env-cloud');

  // Architecture Modal
  const archModal = document.getElementById('arch-modal');
  const btnOpenArch = document.getElementById('btn-open-arch');
  const btnCloseArch = document.getElementById('btn-close-arch');
  const btnCloseArchAction = document.getElementById('btn-close-arch-action');

  // ── Mode Switcher UI ───────────────────────────────────────────────────────
  function updateModeButtons() {
    if (btnEnvLocal && btnEnvCloud) {
      if (currentMode === 'cloud') {
        btnEnvCloud.className = 'px-2.5 py-1 rounded-md bg-accent-600 text-white font-semibold shadow-sm transition';
        btnEnvLocal.className = 'px-2.5 py-1 rounded-md text-slate-400 hover:text-white font-medium transition';
      } else {
        btnEnvLocal.className = 'px-2.5 py-1 rounded-md bg-dark-800 text-brand-400 font-semibold shadow-sm transition';
        btnEnvCloud.className = 'px-2.5 py-1 rounded-md text-slate-400 hover:text-white font-medium transition';
      }
    }
  }

  if (btnEnvLocal) {
    btnEnvLocal.addEventListener('click', () => {
      currentMode = 'local';
      localStorage.setItem(STORAGE_KEY_MODE, 'local');
      updateModeButtons();
      checkBackendHealth();
    });
  }

  if (btnEnvCloud) {
    btnEnvCloud.addEventListener('click', () => {
      if (!cloudUrl && !config.cloudApiUrl) {
        const inputUrl = prompt('Enter Crypto Advisor Cloud Run service URL:', 'https://crypto-advisor-');
        if (inputUrl && inputUrl.trim()) {
          cloudUrl = inputUrl.trim();
        } else {
          return;
        }
      }
      currentMode = 'cloud';
      localStorage.setItem(STORAGE_KEY_MODE, 'cloud');
      updateModeButtons();
      checkBackendHealth();
    });
  }

  updateModeButtons();

  // ── Health Check ───────────────────────────────────────────────────────────
  async function checkBackendHealth() {
    const targetUrl = getActiveApiUrl();
    const modeLabel = currentMode === 'cloud' ? 'Cloud Run' : 'Local';
    try {
      const res = await fetch(`${targetUrl}/health`, { method: 'GET' });
      if (res.ok) {
        backendStatusDot.className = 'w-2 h-2 rounded-full bg-brand-400';
        backendStatusText.textContent = `${modeLabel} Online`;
        backendStatusBadge.className = 'flex items-center gap-2 px-3 py-1.5 rounded-full bg-brand-950/40 border border-brand-500/30 text-xs text-brand-300';
      } else {
        throw new Error('Health check failed');
      }
    } catch {
      backendStatusDot.className = 'w-2 h-2 rounded-full bg-red-400';
      backendStatusText.textContent = `${modeLabel} Offline`;
      backendStatusBadge.className = 'flex items-center gap-2 px-3 py-1.5 rounded-full bg-red-950/40 border border-red-500/30 text-xs text-red-300';
    }
  }

  // Poll health every 15 seconds
  checkBackendHealth();
  setInterval(checkBackendHealth, 15000);

  // ── Auto-scroll Helper ─────────────────────────────────────────────────────
  function scrollToBottom() {
    if (chatScrollContainer) {
      chatScrollContainer.scrollTop = chatScrollContainer.scrollHeight;
    }
  }

  // ── UI Rendering Helpers ───────────────────────────────────────────────────
  function hideWelcomeView() {
    if (welcomeView) {
      welcomeView.classList.add('hidden');
    }
  }

  function showWelcomeView() {
    if (welcomeView) {
      welcomeView.classList.remove('hidden');
    }
  }

  function appendUserMessage(text) {
    hideWelcomeView();

    const msgWrapper = document.createElement('div');
    msgWrapper.className = 'flex justify-end w-full animate-fade-in';

    msgWrapper.innerHTML = `
      <div class="flex items-start gap-3 max-w-2xl">
        <div class="p-3.5 sm:p-4 rounded-2xl rounded-tr-sm bg-brand-600/90 text-white text-sm shadow-md leading-relaxed">
          <p class="whitespace-pre-wrap">${escapeHtml(text)}</p>
        </div>
        <div class="w-8 h-8 rounded-full bg-slate-700 border border-slate-600 flex items-center justify-center text-xs font-bold text-slate-200 shrink-0">
          U
        </div>
      </div>
    `;

    messagesList.appendChild(msgWrapper);
    scrollToBottom();
  }

  function createAgentMessageContainer() {
    hideWelcomeView();

    const msgWrapper = document.createElement('div');
    msgWrapper.className = 'flex justify-start w-full animate-fade-in';

    const msgId = 'agent-msg-' + Date.now();

    msgWrapper.innerHTML = `
      <div class="flex items-start gap-3.5 max-w-3xl w-full">
        <!-- Agent Avatar -->
        <div class="w-8 h-8 rounded-xl bg-gradient-to-tr from-brand-500 to-accent-500 p-0.5 shadow-md shrink-0">
          <div class="w-full h-full bg-dark-950 rounded-[9px] flex items-center justify-center">
            <svg class="w-4 h-4 text-brand-400" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>
            </svg>
          </div>
        </div>

        <!-- Message Body Card -->
        <div class="flex-1 bg-dark-900 border border-slate-800 rounded-2xl rounded-tl-sm p-4 sm:p-5 shadow-lg flex flex-col gap-3">
          
          <!-- Header with Agent Stepper Badges -->
          <div class="flex flex-wrap items-center gap-2 pb-2.5 border-b border-slate-800/80">
            <span class="text-xs font-bold text-slate-200">CryptoAdvisor System</span>
            <div id="${msgId}-stepper" class="flex flex-wrap items-center gap-1.5 ml-auto">
              <span id="${msgId}-step-gather" class="agent-step-badge active">
                <span class="w-1.5 h-1.5 rounded-full bg-brand-400 animate-ping"></span>
                <span>Parallel Gathering</span>
              </span>
              <span id="${msgId}-step-price" class="agent-step-badge">
                <span>price_agent (MCP)</span>
              </span>
              <span id="${msgId}-step-search" class="agent-step-badge">
                <span>research_agent (Web)</span>
              </span>
              <span id="${msgId}-step-report" class="agent-step-badge">
                <span>reporter_agent</span>
              </span>
            </div>
          </div>

          <!-- Markdown Content Body -->
          <div id="${msgId}-content" class="markdown-body min-h-[40px]">
            <div class="flex items-center gap-2 text-xs text-slate-400 py-2">
              <svg class="w-4 h-4 animate-spin text-brand-400" viewBox="0 0 24 24" fill="none">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
              </svg>
              <span>Fetching live price data and researching market catalysts...</span>
            </div>
          </div>

          <!-- Footer Actions Bar -->
          <div id="${msgId}-actions" class="hidden pt-2.5 border-t border-slate-800/60 flex items-center justify-between text-xs text-slate-400">
            <span class="text-[11px] text-slate-500">Google ADK 2.x • Grounded</span>
            <div class="flex items-center gap-2">
              <button class="btn-copy-report p-1.5 hover:text-white rounded-lg hover:bg-dark-800 transition flex items-center gap-1 text-[11px]" title="Copy report">
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/>
                </svg>
                <span>Copy</span>
              </button>

              <button class="btn-download-report p-1.5 hover:text-white rounded-lg hover:bg-dark-800 transition flex items-center gap-1 text-[11px]" title="Download as Markdown">
                <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/>
                </svg>
                <span>Download</span>
              </button>
            </div>
          </div>

        </div>
      </div>
    `;

    messagesList.appendChild(msgWrapper);
    scrollToBottom();

    return {
      id: msgId,
      contentEl: document.getElementById(`${msgId}-content`),
      actionsEl: document.getElementById(`${msgId}-actions`),
      stepGatherEl: document.getElementById(`${msgId}-step-gather`),
      stepPriceEl: document.getElementById(`${msgId}-step-price`),
      stepSearchEl: document.getElementById(`${msgId}-step-search`),
      stepReportEl: document.getElementById(`${msgId}-step-report`),
    };
  }

  // ── Streaming Chat Engine ──────────────────────────────────────────────────
  async function sendChatMessage(userText) {
    if (!userText || isGenerating) return;

    isGenerating = true;
    setButtonLoadingState(true);
    appendUserMessage(userText);

    const agentBox = createAgentMessageContainer();
    let accumulatedMarkdown = '';

    abortController = new AbortController();

    try {
      const activeUrl = getActiveApiUrl();
      console.info(`[CryptoAdvisor AI] 🚀 Sending request (${currentMode.toUpperCase()} mode): ${activeUrl}/api/chat/stream`);
      const response = await fetch(`${activeUrl}/api/chat/stream`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: userText,
          user_id: 'web-user',
          session_id: sessionId,
          app_name: 'crypto_advisor',
        }),
        signal: abortController.signal,
      });

      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder('utf-8');
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          const trimmed = line.trim();
          if (!trimmed.startsWith('data:')) continue;

          const dataStr = trimmed.replace(/^data:\s*/, '');
          if (dataStr === '[DONE]') {
            // Completed
            if (agentBox.stepReportEl) {
              agentBox.stepReportEl.className = 'agent-step-badge done';
            }
            continue;
          }

          try {
            const eventObj = JSON.parse(dataStr);
            processAgentEvent(eventObj, agentBox, (newText) => {
              accumulatedMarkdown = newText;
              renderMarkdown(agentBox.contentEl, accumulatedMarkdown);
              scrollToBottom();
            });
          } catch {
            // In case of raw text chunk
            accumulatedMarkdown += dataStr + ' ';
            renderMarkdown(agentBox.contentEl, accumulatedMarkdown);
            scrollToBottom();
          }
        }
      }

      // Finalize Markdown Rendering
      if (accumulatedMarkdown.trim()) {
        renderMarkdown(agentBox.contentEl, accumulatedMarkdown);
      }
      
      // Update Stepper to Done
      if (agentBox.stepGatherEl) agentBox.stepGatherEl.className = 'agent-step-badge done';
      if (agentBox.stepPriceEl) agentBox.stepPriceEl.className = 'agent-step-badge done';
      if (agentBox.stepSearchEl) agentBox.stepSearchEl.className = 'agent-step-badge done';
      if (agentBox.stepReportEl) agentBox.stepReportEl.className = 'agent-step-badge done';

      // Show action buttons
      if (agentBox.actionsEl) {
        agentBox.actionsEl.classList.remove('hidden');
        setupMessageActionButtons(agentBox, accumulatedMarkdown);
      }

    } catch (err) {
      if (err.name !== 'AbortError') {
        agentBox.contentEl.innerHTML = `
          <div class="p-3 rounded-xl bg-red-950/50 border border-red-500/40 text-red-200 text-xs">
            <strong>Connection Error:</strong> ${escapeHtml(err.message)}
            <p class="mt-1 text-slate-400">Please verify that the backend server (<code class="text-red-300">${activeUrl}</code>) and FastMCP server are running and reachable.</p>
          </div>
        `;
      }
    } finally {
      isGenerating = false;
      setButtonLoadingState(false);
      abortController = null;
    }
  }

  // ── Event Processing ───────────────────────────────────────────────────────
  function processAgentEvent(event, agentBox, onTextUpdate) {
    const author = event.author || '';

    // Update stepper badges dynamically
    if (author === 'price_agent') {
      if (agentBox.stepPriceEl) agentBox.stepPriceEl.className = 'agent-step-badge active';
    } else if (author === 'research_agent') {
      if (agentBox.stepSearchEl) agentBox.stepSearchEl.className = 'agent-step-badge active';
    } else if (author === 'reporter_agent' || author === 'crypto_advisor') {
      if (agentBox.stepPriceEl) agentBox.stepPriceEl.className = 'agent-step-badge done';
      if (agentBox.stepSearchEl) agentBox.stepSearchEl.className = 'agent-step-badge done';
      if (agentBox.stepReportEl) agentBox.stepReportEl.className = 'agent-step-badge active';
    }

    // Extract text content
    const content = event.content;
    if (content && content.parts) {
      for (const part of content.parts) {
        if (part.text) {
          onTextUpdate(part.text);
        }
      }
    }
  }

  function renderMarkdown(element, markdownText) {
    if (!element) return;
    if (window.marked && window.DOMPurify) {
      const rawHtml = marked.parse(markdownText);
      element.innerHTML = DOMPurify.sanitize(rawHtml);
    } else {
      element.textContent = markdownText;
    }
  }

  function setupMessageActionButtons(agentBox, markdownText) {
    const copyBtn = agentBox.actionsEl.querySelector('.btn-copy-report');
    const downloadBtn = agentBox.actionsEl.querySelector('.btn-download-report');

    if (copyBtn) {
      copyBtn.addEventListener('click', async () => {
        try {
          await navigator.clipboard.writeText(markdownText);
          const original = copyBtn.innerHTML;
          copyBtn.innerHTML = `<span>✓ Copied</span>`;
          setTimeout(() => { copyBtn.innerHTML = original; }, 2000);
        } catch {
          alert('Unable to copy to clipboard');
        }
      });
    }

    if (downloadBtn) {
      downloadBtn.addEventListener('click', () => {
        const blob = new Blob([markdownText], { type: 'text/markdown;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `crypto_report_${new Date().toISOString().slice(0, 10)}.md`;
        a.click();
        URL.revokeObjectURL(url);
      });
    }
  }

  // ── Form & Input Helpers ───────────────────────────────────────────────────
  function setButtonLoadingState(loading) {
    if (loading) {
      sendIcon.classList.add('hidden');
      loadingSpinner.classList.remove('hidden');
      btnSend.disabled = true;
    } else {
      sendIcon.classList.remove('hidden');
      loadingSpinner.classList.add('hidden');
      btnSend.disabled = false;
    }
  }

  function escapeHtml(str) {
    return str
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#039;');
  }

  // Auto-resize Textarea
  if (promptInput) {
    promptInput.addEventListener('input', () => {
      promptInput.style.height = 'auto';
      promptInput.style.height = Math.min(promptInput.scrollHeight, 160) + 'px';
    });

    promptInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        chatForm.dispatchEvent(new Event('submit'));
      }
    });
  }

  // Form Submit
  if (chatForm) {
    chatForm.addEventListener('submit', (e) => {
      e.preventDefault();
      const text = promptInput.value.trim();
      if (!text || isGenerating) return;

      promptInput.value = '';
      promptInput.style.height = 'auto';
      sendChatMessage(text);
    });
  }

  // Quick Prompt Cards
  document.querySelectorAll('.quick-prompt-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const heading = btn.querySelector('span')?.textContent || '';
      const desc = btn.querySelector('p')?.textContent || '';
      const prompt = `${heading}: ${desc}`;
      sendChatMessage(prompt);
    });
  });

  // Coin Ticker Chips
  document.querySelectorAll('.chip-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const insertText = btn.getAttribute('data-insert') || btn.textContent;
      if (promptInput) {
        promptInput.value += (promptInput.value ? ' ' : '') + insertText;
        promptInput.focus();
      }
    });
  });

  // New Chat Button
  if (btnNewChat) {
    btnNewChat.addEventListener('click', () => {
      if (confirm('Start a new session and clear conversation history?')) {
        sessionId = 'session_' + Math.random().toString(36).substring(2, 11);
        localStorage.setItem(STORAGE_KEY_SESSION, sessionId);
        messagesList.innerHTML = '';
        showWelcomeView();
        promptInput.focus();
      }
    });
  }

  // Architecture Modal Handlers
  if (btnOpenArch && archModal) {
    btnOpenArch.addEventListener('click', () => {
      archModal.classList.remove('hidden');
      archModal.classList.add('flex');
    });
  }

  function closeArchModal() {
    if (archModal) {
      archModal.classList.add('hidden');
      archModal.classList.remove('flex');
    }
  }

  if (btnCloseArch) btnCloseArch.addEventListener('click', closeArchModal);
  if (btnCloseArchAction) btnCloseArchAction.addEventListener('click', closeArchModal);
  if (archModal) {
    archModal.addEventListener('click', (e) => {
      if (e.target === archModal) closeArchModal();
    });
  }

})();
