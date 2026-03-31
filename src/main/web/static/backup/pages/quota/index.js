/**
 * 配额管理页面 - Page interactions
 *
 * 此页面使用 PageAdapter + renderers.js 模式
 * 主渲染逻辑在 renderers.js 的 renderQuota() 中
 */

(function () {
  'use strict';

  const PAGE_KEY = 'quota';
  const root = document.getElementById(`${PAGE_KEY}-page-root`);

  if (!root) {
    console.error(`[${PAGE_KEY}] Page root not found`);
    return;
  }

  const state = {
    filters: {
      search: '',
      type: 'all',
      status: 'all',
    },
    selectedGroups: new Set(),
  };

  // ============================================================
  // 初始化
  // ============================================================

  function init() {
    bindEvents();
    initSearch();
    initFilters();
  }

  function bindEvents() {
    // 搜索
    root.addEventListener('input', (event) => {
      if (event.target.matches('input[type="text"]')) {
        state.filters.search = event.target.value;
        filterGroups();
      }
    });

    // 筛选器
    root.addEventListener('change', (event) => {
      if (event.target.matches('select')) {
        const filterType = event.target.dataset.filter;
        if (filterType) {
          state.filters[filterType] = event.target.value;
          filterGroups();
        }
      }
    });

    // 分组操作
    root.addEventListener('click', (event) => {
      // 管理按钮
      const manageBtn = event.target.closest('[data-action="manage-group"]');
      if (manageBtn) {
        event.preventDefault();
        const groupId = manageBtn.dataset.groupId;
        openGroupManagement(groupId);
      }

      // 创建分组按钮
      const createBtn = event.target.closest('[data-action="create-group"], button:has(span:contains("创建"))');
      if (createBtn) {
        event.preventDefault();
        openCreateGroupModal();
      }

      // 刷新按钮
      const refreshBtn = event.target.closest('[data-action="refresh"], button:has(.refresh-icon)');
      if (refreshBtn) {
        event.preventDefault();
        refreshQuotas();
      }

      // 重试按钮
      const retryBtn = event.target.closest('#quota-error button, [data-retry-btn]');
      if (retryBtn) {
        event.preventDefault();
        refreshQuotas();
      }

      // 导出按钮
      const exportBtn = event.target.closest('[data-action="export"]');
      if (exportBtn) {
        event.preventDefault();
        exportQuotas();
      }
    });

    // 行选择
    root.addEventListener('change', (event) => {
      if (event.target.matches('input[type="checkbox"][data-group-id]')) {
        const groupId = event.target.dataset.groupId;
        if (event.target.checked) {
          state.selectedGroups.add(groupId);
        } else {
          state.selectedGroups.delete(groupId);
        }
        updateBatchActions();
      }
    });
  }

  // ============================================================
  // 搜索和筛选
  // ============================================================

  function initSearch() {
    const searchInput = root.querySelector('input[type="text"]');
    if (searchInput) {
      searchInput.addEventListener('keydown', (event) => {
        if (event.key === 'Enter') {
          event.preventDefault();
          filterGroups();
        }
      });
    }
  }

  function initFilters() {
    const typeSelect = root.querySelector('select[data-filter="type"]');
    const statusSelect = root.querySelector('select[data-filter="status"]');

    if (typeSelect) {
      typeSelect.value = state.filters.type;
    }
    if (statusSelect) {
      statusSelect.value = state.filters.status;
    }
  }

  function filterGroups() {
    const rows = root.querySelectorAll('[data-group-row]');
    rows.forEach(row => {
      const name = row.dataset.groupName?.toLowerCase() || '';
      const type = row.dataset.groupType || '';
      const status = row.dataset.groupStatus || '';

      const matchesSearch = name.includes(state.filters.search.toLowerCase());
      const matchesType = state.filters.type === 'all' || type === state.filters.type;
      const matchesStatus = state.filters.status === 'all' || status === state.filters.status;

      row.hidden = !(matchesSearch && matchesType && matchesStatus);
    });

    updateEmptyState();
  }

  function updateEmptyState() {
    const visibleRows = root.querySelectorAll('[data-group-row]:not([hidden])');
    const emptyState = root.querySelector('[data-empty-state]');
    const tableBody = root.querySelector('tbody');

    if (emptyState) {
      emptyState.hidden = visibleRows.length > 0;
    }

    if (tableBody && visibleRows.length === 0) {
      const existingEmpty = tableBody.querySelector('[data-empty-state]');
      if (!existingEmpty) {
        const emptyRow = document.createElement('tr');
        emptyRow.innerHTML = `
          <td colspan="6" class="px-6 py-10 text-center text-gray-500" data-empty-state>
            ${state.filters.search ? '未找到匹配的配额分组' : '暂无配额分组'}
          </td>
        `;
        tableBody.appendChild(emptyRow);
      }
    }
  }

  // ============================================================
  // 数据刷新
  // ============================================================

  async function refreshQuotas() {
    showRefreshing();

    try {
      if (window.PageAdapter) {
        await window.PageAdapter.refreshCurrentPage();
      }
      showToast('配额数据已刷新', 'success');
    } catch (error) {
      console.error(`[${PAGE_KEY}] Refresh failed:`, error);
      showToast('刷新失败，请稍后重试', 'error');
    }
  }

  function showRefreshing() {
    const toast = document.createElement('div');
    toast.className = 'fixed top-4 right-4 bg-accent-cyan/90 text-white px-4 py-2 rounded-lg shadow-lg text-sm z-50 flex items-center gap-2';
    toast.innerHTML = `
      <div class="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
      正在刷新配额数据...
    `;
    document.body.appendChild(toast);
    setTimeout(() => toast.remove(), 2000);
  }

  // ============================================================
  // 分组管理
  // ============================================================

  function openGroupManagement(groupId) {
    // 显示分组管理模态框
    showToast(`正在管理分组: ${groupId}`, 'info');
    // TODO: 实现分组管理模态框
  }

  function openCreateGroupModal() {
    // 显示创建分组模态框
    showToast('创建分组功能即将开放', 'info');
    // TODO: 实现创建分组模态框
  }

  // ============================================================
  // 批量操作
  // ============================================================

  function updateBatchActions() {
    const count = state.selectedGroups.size;
    const batchActions = root.querySelector('[data-batch-actions]');
    if (batchActions) {
      batchActions.hidden = count === 0;
      if (count > 0) {
        const label = batchActions.querySelector('[data-selected-count]');
        if (label) {
          label.textContent = `已选择 ${count} 个分组`;
        }
      }
    }
  }

  // ============================================================
  // 导出
  // ============================================================

  async function exportQuotas() {
    showToast('正在导出配额数据...', 'info');

    try {
      // 模拟导出
      await new Promise(resolve => setTimeout(resolve, 1000));
      showToast('配额数据已导出', 'success');
    } catch (error) {
      console.error(`[${PAGE_KEY}] Export failed:`, error);
      showToast('导出失败，请稍后重试', 'error');
    }
  }

  // ============================================================
  // 配额预警
  // ============================================================

  function checkQuotaWarnings() {
    const warningRows = root.querySelectorAll('[data-warning-level="yellow"], [data-warning-level="red"]');

    if (warningRows.length > 0) {
      const warningCard = document.createElement('div');
      warningCard.className = 'glass-panel rounded-xl p-4 border-l-4 border-accent-yellow mb-6 flex items-center justify-between';
      warningCard.innerHTML = `
        <div class="flex items-center gap-3">
          <div class="w-10 h-10 rounded-full bg-accent-yellow/20 flex items-center justify-center">
            <svg class="w-5 h-5 text-accent-yellow" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path>
            </svg>
          </div>
          <div>
            <div class="text-white font-medium">配额预警</div>
            <div class="text-sm text-gray-500">检测到 ${warningRows.length} 个分组的配额即将用完</div>
          </div>
        </div>
        <button class="text-sm text-accent-cyan hover:text-accent-cyan/80" onclick="window.location.reload()">立即查看</button>
      `;

      const content = root.querySelector('#quota-content');
      if (content) {
        content.insertBefore(warningCard, content.firstChild);
      }
    }
  }

  // ============================================================
  // 工具函数
  // ============================================================

  function showToast(message, type = 'success') {
    const bgClass = {
      success: 'bg-accent-green/90',
      error: 'bg-accent-red/90',
      info: 'bg-accent-cyan/90',
      warning: 'bg-accent-yellow/90',
    }[type] || 'bg-accent-green/90';

    const icon = {
      success: '✓',
      error: '✕',
      info: 'ℹ',
      warning: '⚠',
    }[type] || '✓';

    const toast = document.createElement('div');
    toast.className = `fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg transform transition-all duration-300 translate-x-full ${bgClass} text-white max-w-sm`;
    toast.innerHTML = `
      <div class="flex items-center gap-2">
        <span>${icon}</span>
        <span class="text-sm font-medium">${escapeHtml(message)}</span>
      </div>
    `;

    document.body.appendChild(toast);
    requestAnimationFrame(() => toast.classList.remove('translate-x-full'));

    setTimeout(() => {
      toast.classList.add('translate-x-full');
      setTimeout(() => toast.remove(), 300);
    }, 3000);
  }

  function escapeHtml(value) {
    return String(value ?? '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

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
