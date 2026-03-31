/**
 * 全局概览页面 - Page interactions
 *
 * 此页面使用 PageAdapter + renderers.js 模式
 * 主渲染逻辑在 renderers.js 的 renderOverview() 中
 */

(function () {
  'use strict';

  const PAGE_KEY = 'overview';
  const root = document.getElementById(`${PAGE_KEY}-page-root`);

  if (!root) {
    console.error(`[${PAGE_KEY}] Page root not found`);
    return;
  }

  const state = {
    autoRefreshInterval: null,
    lastRefreshTime: null,
  };

  // ============================================================
  // 初始化
  // ============================================================

  function init() {
    bindEvents();
    startAutoRefresh();
  }

  function bindEvents() {
    // 平台卡片点击
    root.addEventListener('click', (event) => {
      const platformCard = event.target.closest('.overview-platform-card[href]');
      if (platformCard) {
        // 允许默认导航
        return;
      }

      // 刷新按钮
      const refreshBtn = event.target.closest('[data-action="refresh"], button:has(.btn-icon)');
      if (refreshBtn) {
        event.preventDefault();
        refreshOverview();
      }

      // 重试按钮
      const retryBtn = event.target.closest('#overview-error button, [data-retry-btn]');
      if (retryBtn) {
        event.preventDefault();
        refreshOverview();
      }
    });

    // 悬停效果增强
    root.addEventListener('mouseenter', (event) => {
      const card = event.target.closest('.overview-metric-card, .overview-platform-card');
      if (card) {
        card.classList.add('card-hover');
      }
    }, true);

    root.addEventListener('mouseleave', (event) => {
      const card = event.target.closest('.overview-metric-card, .overview-platform-card');
      if (card) {
        card.classList.remove('card-hover');
      }
    }, true);
  }

  // ============================================================
  // 数据刷新
  // ============================================================

  async function refreshOverview() {
    showRefreshing();

    try {
      if (window.PageAdapter) {
        await window.PageAdapter.refreshCurrentPage();
      }
      updateLastRefreshTime();
    } catch (error) {
      console.error(`[${PAGE_KEY}] Refresh failed:`, error);
      showRefreshError();
    }
  }

  function showRefreshing() {
    // 添加刷新指示器
    const header = root.querySelector('.overview-section');
    if (header && !header.querySelector('.refresh-indicator')) {
      const indicator = document.createElement('div');
      indicator.className = 'refresh-indicator fixed top-4 right-4 bg-accent-cyan/90 text-white px-4 py-2 rounded-lg shadow-lg text-sm flex items-center gap-2 z-50';
      indicator.innerHTML = `
        <div class="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
        正在刷新概览数据...
      `;
      document.body.appendChild(indicator);
      setTimeout(() => indicator.remove(), 2000);
    }
  }

  function showRefreshError() {
    const toast = document.createElement('div');
    toast.className = 'fixed top-4 right-4 bg-accent-red/90 text-white px-4 py-2 rounded-lg shadow-lg text-sm z-50';
    toast.textContent = '刷新失败，请稍后重试';
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 3000);
  }

  function updateLastRefreshTime() {
    state.lastRefreshTime = new Date();
  }

  // ============================================================
  // 自动刷新
  // ============================================================

  function startAutoRefresh() {
    // 每 60 秒自动刷新一次
    state.autoRefreshInterval = setInterval(() => {
      if (document.visibilityState === 'visible') {
        refreshOverview();
      }
    }, 60000);
  }

  function stopAutoRefresh() {
    if (state.autoRefreshInterval) {
      clearInterval(state.autoRefreshInterval);
      state.autoRefreshInterval = null;
    }
  }

  // ============================================================
  // 平台状态动画
  // ============================================================

  function animatePlatformStatus() {
    const statusDots = root.querySelectorAll('.overview-signal-badge');
    statusDots.forEach(dot => {
      if (dot.classList.contains('overview-signal-badge--success')) {
        dot.classList.add('animate-pulse');
      }
    });
  }

  // ============================================================
  // 活动动态时间格式化
  // ============================================================

  function formatRelativeTime(timestamp) {
    const now = new Date();
    const past = new Date(timestamp);
    const diff = now - past;

    const seconds = Math.floor(diff / 1000);
    const minutes = Math.floor(seconds / 60);
    const hours = Math.floor(minutes / 60);
    const days = Math.floor(hours / 24);

    if (seconds < 60) return '刚刚';
    if (minutes < 60) return `${minutes} 分钟前`;
    if (hours < 24) return `${hours} 小时前`;
    if (days < 7) return `${days} 天前`;
    return past.toLocaleDateString();
  }

  // ============================================================
  // 工具函数
  // ============================================================

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  // ============================================================
  // 页面可见性处理
  // ============================================================

  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'visible') {
      // 页面重新可见时，如果超过 2 分钟未刷新，则自动刷新
      if (state.lastRefreshTime) {
        const diff = new Date() - state.lastRefreshTime;
        if (diff > 120000) {
          refreshOverview();
        }
      }
    }
  });

  // ============================================================
  // 清理
  // ============================================================

  window.addEventListener('beforeunload', () => {
    stopAutoRefresh();
  });

  // ============================================================
  // 启动
  // ============================================================

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  console.log(`[${PAGE_KEY}] Page script loaded`);
})();
