/**
 * 共享 Shell 交互逻辑
 *
 * 提供：
 * 1. Toast 通知
 * 2. Modal 弹层管理
 * 3. Drawer 侧边栏管理
 * 4. Command Palette 命令面板
 * 5. Context Panel 侧边洞察
 * 6. Shell 状态更新
 */

(function (global) {
  'use strict';

  // ============================================================
  // 1. Toast 通知
  // ============================================================

  const toastLayer = document.getElementById('toast-layer');

  /**
   * 显示 Toast 通知
   *
   * @param {string} title - 标题
   * @param {string} body - 内容
   * @param {string} level - 级别（info/error）
   */
  function showToast(title, body, level = 'info') {
    if (!toastLayer) return;

    const toast = document.createElement('div');
    toast.className = 'toast';
    toast.style.borderColor =
      level === 'error'
        ? 'rgba(255, 123, 123, 0.24)'
        : 'rgba(255, 255, 255, 0.16)';
    toast.innerHTML = `
      <div class="toast-title">${global.SharedUtils?.escapeHtml(title) || title}</div>
      <div class="toast-body">${global.SharedUtils?.escapeHtml(body) || body}</div>
    `;
    toastLayer.appendChild(toast);
    setTimeout(() => toast.remove(), 3200);
  }

  // ============================================================
  // 2. Modal 弹层管理
  // ============================================================

  const modalRoot = document.getElementById('modal-root');
  const modalTitle = document.getElementById('modal-title');
  const modalBody = document.getElementById('modal-body');
  const modalCloseBtn = document.getElementById('modal-close-btn');

  /**
   * 打开 Modal
   *
   * @param {string} title - 标题
   * @param {string} html - 内容 HTML
   */
  function openModal(title, html) {
    if (!modalRoot || !modalTitle || !modalBody) return;

    modalTitle.textContent = title;
    modalBody.innerHTML = html;
    modalRoot.classList.remove('is-hidden');
    modalRoot.setAttribute('aria-hidden', 'false');
  }

  /**
   * 关闭 Modal
   */
  function closeModal() {
    if (!modalRoot) return;

    modalRoot.classList.add('is-hidden');
    modalRoot.setAttribute('aria-hidden', 'true');
  }

  // ============================================================
  // 3. Drawer 侧边栏管理
  // ============================================================

  const drawerRoot = document.getElementById('drawer-root');
  const drawerTitle = document.getElementById('drawer-title');
  const drawerBody = document.getElementById('drawer-body');
  const drawerCloseBtn = document.getElementById('drawer-close-btn');

  /**
   * 打开 Drawer
   *
   * @param {string} title - 标题
   * @param {string} html - 内容 HTML
   */
  function openDrawer(title, html) {
    if (!drawerRoot || !drawerTitle || !drawerBody) return;

    drawerTitle.textContent = title;
    drawerBody.innerHTML = html;
    drawerRoot.classList.remove('is-hidden');
    drawerRoot.setAttribute('aria-hidden', 'false');
  }

  /**
   * 关闭 Drawer
   */
  function closeDrawer() {
    if (!drawerRoot) return;

    drawerRoot.classList.add('is-hidden');
    drawerRoot.setAttribute('aria-hidden', 'true');
  }

  // ============================================================
  // 4. Command Palette 命令面板
  // ============================================================

  const commandRoot = document.getElementById('command-root');
  const commandTitle = document.getElementById('command-title');
  const commandSearch = document.getElementById('command-search');
  const commandList = document.getElementById('command-list');
  const commandCloseBtn = document.getElementById('command-close-btn');
  const commandPaletteBtn = document.getElementById('command-palette-btn');

  let commandCommands = [];

  /**
   * 注册命令
   *
   * @param {Array<{name: string, meta: string, run: Function}>} commands
   */
  function registerCommands(commands) {
    commandCommands = commands || [];
  }

  /**
   * 打开命令面板
   */
  function openCommandPalette() {
    if (!commandRoot || !commandSearch) return;

    commandRoot.classList.remove('is-hidden');
    commandRoot.setAttribute('aria-hidden', 'false');
    renderCommandList(commandSearch.value || '');
    setTimeout(() => commandSearch.focus(), 10);
  }

  /**
   * 关闭命令面板
   */
  function closeCommandPalette() {
    if (!commandRoot) return;

    commandRoot.classList.add('is-hidden');
    commandRoot.setAttribute('aria-hidden', 'true');
  }

  /**
   * 渲染命令列表
   *
   * @param {string} keyword - 搜索关键字
   */
  function renderCommandList(keyword = '') {
    if (!commandList) return;

    const normalizedKeyword = String(keyword || '').trim().toLowerCase();
    const visibleCommands = commandCommands.filter((command) => {
      if (!normalizedKeyword) return true;
      return (
        command.name.toLowerCase().includes(normalizedKeyword) ||
        String(command.meta || '').toLowerCase().includes(normalizedKeyword)
      );
    });

    if (!visibleCommands.length) {
      commandList.innerHTML = `<div class="empty-state">没有匹配的命令。</div>`;
      return;
    }

    const escape = global.SharedUtils?.escapeHtml || ((v) => v);

    commandList.innerHTML = visibleCommands
      .map(
        (command, index) => `
          <button class="command-item" type="button" data-command-index="${commandCommands.indexOf(command)}">
            <div>
              <div class="command-name">${escape(command.name)}</div>
              <div class="command-meta">${escape(command.meta || '')}</div>
            </div>
            <span class="pill pending">执行</span>
          </button>
        `
      )
      .join('');

    commandList.querySelectorAll('[data-command-index]').forEach((node) => {
      node.addEventListener('click', async () => {
        const command = commandCommands[Number(node.dataset.commandIndex)];
        if (!command) return;
        closeCommandPalette();
        try {
          await command.run();
        } catch (error) {
          showToast('命令执行失败', error.message, 'error');
        }
      });
    });
  }

  // ============================================================
  // 5. Context Panel 侧边洞察
  // ============================================================

  const contextTitle = document.getElementById('context-title');
  const contextContent = document.getElementById('context-content');

  /**
   * 设置 Context 内容
   *
   * @param {string} title - 标题
   * @param {string} html - 内容 HTML
   */
  function setContext(title, html) {
    if (contextTitle) contextTitle.textContent = title;
    if (contextContent) contextContent.innerHTML = html;
  }

  /**
   * 清空 Context
   */
  function clearContext() {
    setContext('详情与操作', '<p class="empty-text">选择对象后，这里会显示详情、快捷操作与回调入口。</p>');
  }

  // ============================================================
  // 6. Shell 状态更新
  // ============================================================

  const shellRunningCount = document.getElementById('shell-running-count');
  const shellMessageCount = document.getElementById('shell-message-count');
  const navMessagePing = document.getElementById('nav-message-ping');

  /**
   * 更新 Shell 状态
   *
   * @param {Object} status - 状态对象
   */
  function updateShellStatus(status = {}) {
    if (shellRunningCount) {
      shellRunningCount.textContent = String(status.runningCount ?? 0);
    }
    if (shellMessageCount) {
      shellMessageCount.textContent = String(status.messageCount ?? 0);
    }
    if (navMessagePing) {
      const hasUnread = (status.messageCount ?? 0) > 0;
      navMessagePing.classList.toggle('is-visible', hasUnread);
    }
  }

  // ============================================================
  // 7. 事件绑定
  // ============================================================

  function bindEvents() {
    // Modal 关闭
    if (modalCloseBtn) {
      modalCloseBtn.addEventListener('click', closeModal);
    }
    if (modalRoot) {
      modalRoot.addEventListener('click', (event) => {
        if (event.target?.dataset?.modalClose === 'true') {
          closeModal();
        }
      });
    }

    // Drawer 关闭
    if (drawerCloseBtn) {
      drawerCloseBtn.addEventListener('click', closeDrawer);
    }
    if (drawerRoot) {
      drawerRoot.addEventListener('click', (event) => {
        if (event.target?.dataset?.drawerClose === 'true') {
          closeDrawer();
        }
      });
    }

    // Command Palette
    if (commandPaletteBtn) {
      commandPaletteBtn.addEventListener('click', openCommandPalette);
    }
    if (commandCloseBtn) {
      commandCloseBtn.addEventListener('click', closeCommandPalette);
    }
    if (commandRoot) {
      commandRoot.addEventListener('click', (event) => {
        if (event.target?.dataset?.commandClose === 'true') {
          closeCommandPalette();
        }
      });
    }
    if (commandSearch) {
      commandSearch.addEventListener('input', () => {
        renderCommandList(commandSearch.value);
      });
    }

    // 键盘快捷键
    document.addEventListener('keydown', (event) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault();
        openCommandPalette();
        return;
      }
      if (event.key === 'Escape') {
        closeModal();
        closeDrawer();
        closeCommandPalette();
      }
    });
  }

  // ============================================================
  // 8. 导出公共接口
  // ============================================================

  global.ShellUI = {
    // Toast
    showToast,

    // Modal
    openModal,
    closeModal,

    // Drawer
    openDrawer,
    closeDrawer,

    // Command Palette
    registerCommands,
    openCommandPalette,
    closeCommandPalette,
    renderCommandList,

    // Context
    setContext,
    clearContext,

    // Shell Status
    updateShellStatus,

    // 初始化
    bindEvents,
  };

  // 自动绑定事件
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', bindEvents);
  } else {
    bindEvents();
  }

  console.log('[ShellUI] Shell 交互逻辑已加载');
})(window);
