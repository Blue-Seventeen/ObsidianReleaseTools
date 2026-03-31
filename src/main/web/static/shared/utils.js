/**
 * 共享工具函数库
 *
 * 提供：
 * 1. HTML 转义与安全函数
 * 2. 格式化函数（数字、时间、百分比等）
 * 3. UI 组件渲染辅助函数
 * 4. DOM 操作辅助函数
 */

(function (global) {
  'use strict';

  // ============================================================
  // 1. 安全函数
  // ============================================================

  /**
   * HTML 转义
   *
   * @param {*} value - 需要转义的值
   * @returns {string} 转义后的字符串
   */
  function escapeHtml(value) {
    return String(value ?? '')
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;')
      .replaceAll("'", '&#039;');
  }

  /**
   * 属性转义
   *
   * @param {*} value - 需要转义的值
   * @returns {string} 转义后的字符串
   */
  function escapeAttr(value) {
    return escapeHtml(value).replaceAll('`', '&#96;');
  }

  /**
   * 安全的 JSON.stringify
   *
   * @param {*} value - 需要序列化的值
   * @returns {string} 格式化的 JSON 字符串
   */
  function pretty(value) {
    return escapeHtml(typeof value === 'string' ? value : JSON.stringify(value, null, 2));
  }

  // ============================================================
  // 2. 格式化函数
  // ============================================================

  /**
   * 格式化数字（添加千分位）
   *
   * @param {number} value - 数值
   * @returns {string} 格式化后的字符串
   */
  function formatNumber(value) {
    const numeric = Number(value);
    if (!Number.isFinite(numeric)) {
      return String(value ?? '--');
    }
    return numeric.toLocaleString('zh-CN');
  }

  /**
   * 格式化百分比
   *
   * @param {number} value - 数值（0-100）
   * @param {number} decimals - 小数位数
   * @returns {string} 格式化后的百分比
   */
  function formatPercent(value, decimals = 1) {
    const numeric = Number(value);
    if (!Number.isFinite(numeric)) {
      return '--';
    }
    const normalized = numeric % 1 === 0 ? numeric.toFixed(0) : numeric.toFixed(decimals);
    return `${normalized}%`;
  }

  /**
   * 格式化相对时间
   *
   * @param {string|Date} value - 时间值
   * @returns {string} 相对时间描述
   */
  function formatRelativeTime(value) {
    const timestamp = new Date(value || '');
    if (Number.isNaN(timestamp.getTime())) {
      return '刚刚';
    }

    const diff = Math.max(0, Date.now() - timestamp.getTime());
    const minute = 60 * 1000;
    const hour = 60 * minute;
    const day = 24 * hour;

    if (diff < minute) return '刚刚';
    if (diff < hour) return `${Math.floor(diff / minute)} 分钟前`;
    if (diff < day) return `${Math.floor(diff / hour)} 小时前`;
    if (diff < day * 7) return `${Math.floor(diff / day)} 天前`;
    return timestamp.toLocaleDateString('zh-CN', { month: 'numeric', day: 'numeric' });
  }

  /**
   * 格式化文件大小
   *
   * @param {number} bytes - 字节数
   * @returns {string} 格式化后的大小
   */
  function formatFileSize(bytes) {
    const units = ['B', 'KB', 'MB', 'GB'];
    let size = Number(bytes);
    let unitIndex = 0;

    while (size >= 1024 && unitIndex < units.length - 1) {
      size /= 1024;
      unitIndex++;
    }

    return `${size.toFixed(unitIndex === 0 ? 0 : 1)} ${units[unitIndex]}`;
  }

  // ============================================================
  // 3. UI 渲染辅助函数
  // ============================================================

  /**
   * 渲染状态标签
   *
   * @param {string} status - 状态值
   * @returns {string} HTML 字符串
   */
  function pill(status) {
    const normalized = String(status || 'unknown').toLowerCase();
    const color =
      normalized.includes('success') || normalized.includes('loaded') || normalized.includes('active')
        ? 'success'
        : normalized.includes('run') || normalized.includes('pending') || normalized.includes('challenge') || normalized.includes('default')
        ? 'running'
        : normalized.includes('warning')
        ? 'warning'
        : normalized.includes('fail') || normalized.includes('error') || normalized.includes('critical')
        ? 'failed'
        : normalized.includes('disable')
        ? 'disabled'
        : 'pending';
    return `<span class="pill ${color}">${escapeHtml(status)}</span>`;
  }

  /**
   * 渲染链接按钮
   *
   * @param {string} href - 链接地址
   * @param {string} label - 按钮文本
   * @param {string} variant - 样式变体
   * @returns {string} HTML 字符串
   */
  function linkButton(href, label, variant = 'btn-secondary') {
    return `<a class="btn ${variant}" href="${escapeHtml(href)}">${escapeHtml(label)}</a>`;
  }

  /**
   * 渲染表格
   *
   * @param {string[]} headers - 表头
   * @param {Array<{columns: string[], isSelected?: boolean, href?: string}>} rows - 行数据
   * @param {boolean} clickable - 是否可点击
   * @returns {string} HTML 字符串
   */
  function renderTable(headers, rows, clickable = false) {
    if (!rows.length) {
      return `<div class="empty-state">当前没有记录。</div>`;
    }
    return `
      <div class="scroll-area">
        <table>
          <thead><tr>${headers.map((header) => `<th>${escapeHtml(header)}</th>`).join('')}</tr></thead>
          <tbody>
            ${rows
              .map((row) => {
                const cells = row.columns.map((cell) => `<td>${cell}</td>`).join('');
                const rowClass = row.isSelected ? 'is-selected' : '';
                if (clickable && row.href) {
                  return `<tr class="${rowClass}" onclick="window.location.href='${row.href}'">${cells}</tr>`;
                }
                return `<tr class="${rowClass}">${cells}</tr>`;
              })
              .join('')}
          </tbody>
        </table>
      </div>
    `;
  }

  /**
   * 渲染摘要条
   *
   * @param {Array<{label: string, value: string|number, meta?: string, tone?: string, valueHtml?: string}>} items
   * @returns {string} HTML 字符串
   */
  function renderSummaryStrip(items) {
    const visibleItems = (items || []).filter(Boolean);
    if (!visibleItems.length) {
      return '';
    }

    return `
      <section class="summary-strip">
        ${visibleItems
          .map((item) => {
            const tone = item.tone ? `summary-card--${item.tone}` : '';
            const value = item.valueHtml || escapeHtml(item.value ?? 0);
            return `
              <article class="summary-card ${tone}">
                <div class="summary-label">${escapeHtml(item.label)}</div>
                <div class="summary-value">${value}</div>
                ${item.meta ? `<div class="summary-meta">${escapeHtml(item.meta)}</div>` : ''}
              </article>
            `;
          })
          .join('')}
      </section>
    `;
  }

  // ============================================================
  // 4. DOM 操作辅助函数
  // ============================================================

  /**
   * 安全解析 JSON
   *
   * @param {string} text - JSON 字符串
   * @returns {Object} 解析后的对象
   */
  function parseJsonSafe(text) {
    const normalized = String(text || '').trim();
    if (!normalized) return {};
    try {
      return JSON.parse(normalized);
    } catch {
      return {};
    }
  }

  /**
   * 深度克隆对象
   *
   * @param {*} value - 需要克隆的值
   * @returns {*} 克隆后的值
   */
  function cloneData(value) {
    if (typeof structuredClone === 'function') {
      return structuredClone(value);
    }
    return JSON.parse(JSON.stringify(value));
  }

  /**
   * 防抖函数
   *
   * @param {Function} func - 需要防抖的函数
   * @param {number} wait - 等待时间（毫秒）
   * @returns {Function} 防抖后的函数
   */
  function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
      const later = () => {
        clearTimeout(timeout);
        func(...args);
      };
      clearTimeout(timeout);
      timeout = setTimeout(later, wait);
    };
  }

  /**
   * 节流函数
   *
   * @param {Function} func - 需要节流的函数
   * @param {number} limit - 时间限制（毫秒）
   * @returns {Function} 节流后的函数
   */
  function throttle(func, limit) {
    let inThrottle;
    return function executedFunction(...args) {
      if (!inThrottle) {
        func(...args);
        inThrottle = true;
        setTimeout(() => (inThrottle = false), limit);
      }
    };
  }

  // ============================================================
  // 5. 导出公共接口
  // ============================================================

  global.SharedUtils = {
    // 安全函数
    escapeHtml,
    escapeAttr,
    pretty,

    // 格式化函数
    formatNumber,
    formatPercent,
    formatRelativeTime,
    formatFileSize,

    // UI 渲染
    pill,
    linkButton,
    renderTable,
    renderSummaryStrip,

    // DOM 操作
    parseJsonSafe,
    cloneData,
    debounce,
    throttle,
  };

  console.log('[SharedUtils] 共享工具库已加载');
})(window);
