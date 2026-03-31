/**
 * 应用辅助模块
 *
 * 提供应用级别的辅助函数，供页面渲染器使用
 */

(function (global) {
  'use strict';

  // 页面动作按钮
  const pageActions = document.getElementById('page-actions');

  /**
   * 调用 API
   *
   * @param {string} url - 请求 URL
   * @param {RequestInit} options - 请求选项
   * @returns {Promise<Object>} 响应数据
   */
  async function api(url, options = {}) {
    const response = await fetch(url, {
      headers: { 'Content-Type': 'application/json', ...options.headers },
      ...options,
    });
    const payload = await response.json();
    if (!response.ok || payload.ok === false) {
      throw new Error(payload?.error?.message || `Request failed: ${response.status}`);
    }
    return payload.data;
  }

  /**
   * 设置页面动作按钮
   *
   * @param {Array<{label: string, variant?: string, onClick: Function}>} buttons
   */
  function setActions(buttons) {
    if (!pageActions) return;
    pageActions.innerHTML = '';
    for (const button of buttons) {
      const el = document.createElement('button');
      el.className = `btn ${button.variant || 'btn-secondary'}`;
      el.textContent = button.label;
      el.addEventListener('click', button.onClick);
      pageActions.appendChild(el);
    }
  }

  // 导出
  global.AppHelpers = {
    api,
    setActions,
  };

  console.log('[AppHelpers] 应用辅助模块已加载');
})(window);
