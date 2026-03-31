/**
 * Obsidian Release Tools - 主应用入口
 *
 * 使用共享脚本和页面适配器模式：
 * 1. shared/utils.js - 工具函数
 * 2. shared/page-adapter.js - 页面适配器
 * 3. shared/shell-ui.js - Shell UI 交互
 * 4. shared/app-helpers.js - 应用辅助函数
 * 5. pages/renderers.js - 页面渲染器
 */

(function () {
  'use strict';

  // ============================================================
  // 0. 等待共享脚本加载完成
  // ============================================================

  function waitForShared() {
    return new Promise((resolve) => {
      const check = () => {
        if (
          window.SharedUtils &&
          window.PageAdapter &&
          window.ShellUI &&
          window.AppHelpers &&
          window.PageRenderers
        ) {
          resolve();
        } else {
          setTimeout(check, 10);
        }
      };
      check();
    });
  }

  // ============================================================
  // 1. 应用状态
  // ============================================================

  const state = {
    pageKey: document.body.dataset.page || 'overview',
    routeParams: (function () {
      const stateNode = document.getElementById('page-state');
      return stateNode ? JSON.parse(stateNode.textContent || '{}') : {};
    })(),
    pollingTimer: null,
  };

  const quickPollBtn = document.getElementById('quick-poll-btn');

  // ============================================================
  // 2. 注册页面适配器
  // ============================================================

  function registerPages() {
    const { renderOverview, renderPlugins, renderAccounts, renderArticles, renderPublish, renderMessages, renderAnalytics, renderQuota, renderSettings } = window.PageRenderers;
    const { api, setActions } = window.AppHelpers;

    // 注册概览页
    window.PageAdapter.registerPage('overview', {
      endpoint: '/api/overview',
      async render(pageData, routeParams) {
        await renderOverview(pageData, routeParams);
      },
    });

    // 注册插件页
    window.PageAdapter.registerPage('plugins', {
      endpoint: '/api/plugins',
      async render(pageData, routeParams) {
        await renderPlugins(pageData, routeParams);
      },
    });

    // 注册账号页
    window.PageAdapter.registerPage('accounts', {
      endpoint: '/api/accounts',
      async render(pageData, routeParams) {
        await renderAccounts(pageData, routeParams);
      },
    });

    // 注册文章页
    window.PageAdapter.registerPage('articles', {
      endpoint: '/api/articles',
      async render(pageData, routeParams) {
        await renderArticles(pageData, routeParams);
      },
    });

    // 注册发布页
    window.PageAdapter.registerPage('publish', {
      endpoint: '/api/publish',
      async render(pageData, routeParams) {
        await renderPublish(pageData, routeParams);
      },
    });

    // 注册消息页
    window.PageAdapter.registerPage('messages', {
      endpoint: '/api/messages',
      async render(pageData, routeParams) {
        await renderMessages(pageData, routeParams);
      },
    });

    // 注册分析页
    window.PageAdapter.registerPage('analytics', {
      endpoint: '/api/analytics/dashboard',
      async render(pageData, routeParams) {
        await renderAnalytics(pageData, routeParams);
      },
    });

    // 注册配额页
    window.PageAdapter.registerPage('quota', {
      endpoint: '/api/quotas/page-data',
      async render(pageData, routeParams) {
        await renderQuota(pageData, routeParams);
      },
    });

    // 注册设置页
    window.PageAdapter.registerPage('settings', {
      endpoint: '/api/settings/global',
      async render(pageData, routeParams) {
        await renderSettings(pageData, routeParams);
      },
    });
  }

  // ============================================================
  // 3. Shell 状态刷新
  // ============================================================

  async function refreshShellStatus() {
    try {
      const { api } = window.AppHelpers;
      const status = await api('/api/shell/status');
      window.ShellUI.updateShellStatus({
        runningCount: status.running_count || 0,
        messageCount: status.message_count || 0,
      });
    } catch (error) {
      console.warn('[App] 刷新 Shell 状态失败:', error);
    }
  }

  // ============================================================
  // 4. 消息轮询
  // ============================================================

  async function pollMessagesInBackground(showToast = false) {
    try {
      const { api } = window.AppHelpers;
      const result = await api('/api/messages/poll');
      if (showToast && result.messages?.length > 0) {
        window.ShellUI.showToast('新消息', `收到 ${result.messages.length} 条新消息`);
      }
      await refreshShellStatus();
    } catch (error) {
      console.warn('[App] 消息轮询失败:', error);
    }
  }

  // ============================================================
  // 5. 命令注册
  // ============================================================

  function buildCommands() {
    const { api } = window.AppHelpers;

    const commands = [
      {
        name: '刷新插件',
        meta: '调用 /api/plugins/refresh',
        run: async () => {
          await api('/api/plugins/refresh', { method: 'POST' });
          window.ShellUI.showToast('插件已刷新', '插件注册表已更新。');
          await window.PageAdapter.refreshCurrentPage();
        },
      },
      {
        name: '扫描仓库',
        meta: '调用 /api/articles/scan',
        run: async () => {
          const settings = await api('/api/settings/global');
          if (!settings.vault_path) {
            throw new Error('当前未配置 vault_path，请先进入设置页配置仓库路径。');
          }
          await api('/api/articles/scan', {
            method: 'POST',
            body: JSON.stringify({ vault_path: settings.vault_path }),
          });
          window.ShellUI.showToast('仓库扫描完成', '文章索引已更新。');
          await window.PageAdapter.refreshCurrentPage();
        },
      },
      {
        name: '轮询活跃插件消息',
        meta: '调用 /api/messages/poll',
        run: async () => {
          await pollMessagesInBackground(true);
        },
      },
    ];
    window.ShellUI.registerCommands(commands);
  }

  // ============================================================
  // 6. 初始化应用
  // ============================================================

  async function initApp() {
    // 等待共享脚本加载
    await waitForShared();

    // 注册页面适配器
    registerPages();

    // 构建命令列表
    buildCommands();

    // 绑定快捷轮询按钮
    if (quickPollBtn) {
      quickPollBtn.addEventListener('click', async () => {
        await pollMessagesInBackground(true);
      });
    }

    // 刷新 Shell 状态
    await refreshShellStatus();

    // 启动轮询
    state.pollingTimer = setInterval(() => {
      refreshShellStatus();
      pollMessagesInBackground(false);
    }, 30000);

    // 加载当前页面
    try {
      await window.PageAdapter.loadPage(state.pageKey, state.routeParams);
    } catch (error) {
      console.error('[App] 页面加载失败:', error);
    }
  }

  // 启动应用
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initApp);
  } else {
    initApp();
  }

  console.log('[App] 应用已初始化');
})();
