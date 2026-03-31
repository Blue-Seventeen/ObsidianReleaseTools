/**
 * 页面适配器 - 统一页面数据加载与渲染接口
 *
 * 核心职责：
 * 1. 兼容两种后端返回形态：直接返回 pageData 与返回 { pageData }
 * 2. 统一页面生命周期：加载、渲染、错误处理、刷新
 * 3. 提供页面注册机制，各页面通过 registerPage 注册渲染逻辑
 */

(function (global) {
  'use strict';

  // ============================================================
  // 1. API 数据归一化器（兼容两种返回形态）
  // ============================================================

  /**
   * 归一化 API 响应数据
   *
   * 后端可能返回两种形态：
   * - 形态 A: 直接返回 pageData { page: {...}, metrics: [...] }
   * - 形态 B: 包装返回 { ok: true, data: { page: {...}, metrics: [...] } }
   *
   * @param {Response} response - Fetch API 响应对象
   * @returns {Promise<Object>} 归一化后的 pageData
   */
  async function normalizeApiResponse(response) {
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}: ${response.statusText}`);
    }

    const payload = await response.json();

    // 形态 A: 直接返回 pageData
    if (payload.page || Array.isArray(payload.metrics) || payload.stats) {
      return payload;
    }

    // 形态 B: { ok: true, data: pageData }
    if (payload.ok === true && payload.data) {
      return payload.data;
    }

    // 形态 C: { ok: false, error: {...} }
    if (payload.ok === false) {
      throw new Error(payload.error?.message || '请求失败');
    }

    // 兜底：尝试将整个 payload 作为 pageData
    return payload;
  }

  /**
   * 封装 fetch 请求，自动归一化响应
   *
   * @param {string} url - 请求 URL
   * @param {RequestInit} options - Fetch 选项
   * @returns {Promise<Object>} 归一化后的数据
   */
  async function fetchPageData(url, options = {}) {
    const response = await fetch(url, {
      headers: { 'Content-Type': 'application/json', ...options.headers },
      ...options,
    });
    return normalizeApiResponse(response);
  }

  // ============================================================
  // 2. 页面注册表
  // ============================================================

  /**
   * 页面注册表
   *
   * 结构：
   * {
   *   pageKey: {
   *     endpoint: string,        // API 端点（可选，默认 /api/{pageKey}）
   *     render: function,        // 渲染函数
   *     init: function,          // 初始化函数（可选）
   *     cleanup: function,       // 清理函数（可选）
   *     refresh: function,       // 刷新函数（可选）
   *   }
   * }
   */
  const pageRegistry = {};

  /**
   * 注册页面适配器
   *
   * @param {string} pageKey - 页面标识
   * @param {Object} adapter - 页面适配器配置
   */
  function registerPage(pageKey, adapter) {
    if (!pageKey || typeof adapter !== 'object') {
      throw new Error('registerPage: 参数无效');
    }

    if (typeof adapter.render !== 'function') {
      throw new Error(`registerPage: ${pageKey} 必须提供 render 函数`);
    }

    pageRegistry[pageKey] = {
      endpoint: adapter.endpoint || `/api/${pageKey}`,
      render: adapter.render,
      init: adapter.init || null,
      cleanup: adapter.cleanup || null,
      refresh: adapter.refresh || null,
      state: adapter.initialState || null,
    };
  }

  /**
   * 获取页面适配器
   *
   * @param {string} pageKey - 页面标识
   * @returns {Object|null} 页面适配器
   */
  function getPageAdapter(pageKey) {
    return pageRegistry[pageKey] || null;
  }

  /**
   * 获取所有已注册的页面
   *
   * @returns {string[]} 页面标识列表
   */
  function getRegisteredPages() {
    return Object.keys(pageRegistry);
  }

  // ============================================================
  // 3. 页面生命周期管理
  // ============================================================

  /**
   * 页面加载器状态
   */
  const loaderState = {
    currentPageKey: null,
    currentPageData: null,
    isFetching: false,
    fetchError: null,
  };

  /**
   * 获取当前页面状态
   *
   * @returns {Object} 当前页面状态
   */
  function getCurrentPageState() {
    return {
      pageKey: loaderState.currentPageKey,
      pageData: loaderState.currentPageData,
      isFetching: loaderState.isFetching,
      error: loaderState.fetchError,
    };
  }

  /**
   * 加载并渲染页面
   *
   * @param {string} pageKey - 页面标识
   * @param {Object} routeParams - 路由参数（从 page-state 获取）
   * @returns {Promise<void>}
   */
  async function loadPage(pageKey, routeParams = {}) {
    const adapter = getPageAdapter(pageKey);
    if (!adapter) {
      throw new Error(`未注册的页面: ${pageKey}`);
    }

    // 清理上一页
    if (loaderState.currentPageKey && loaderState.currentPageKey !== pageKey) {
      const prevAdapter = getPageAdapter(loaderState.currentPageKey);
      if (prevAdapter && prevAdapter.cleanup) {
        try {
          prevAdapter.cleanup();
        } catch (e) {
          console.warn('[PageAdapter] 清理上一页失败:', e);
        }
      }
    }

    loaderState.currentPageKey = pageKey;
    loaderState.isFetching = true;
    loaderState.fetchError = null;

    showLoadingState(pageKey);

    try {
      // 获取数据
      const endpoint = typeof adapter.endpoint === 'function'
        ? adapter.endpoint(routeParams)
        : adapter.endpoint;

      const pageData = await fetchPageData(endpoint);
      loaderState.currentPageData = pageData;

      // 调用初始化函数
      if (adapter.init) {
        await adapter.init(pageData, routeParams);
      }

      // 渲染页面
      hideLoadingState(pageKey);
      await adapter.render(pageData, routeParams);

    } catch (error) {
      loaderState.fetchError = error;
      showErrorState(pageKey, error);
      throw error;
    } finally {
      loaderState.isFetching = false;
    }
  }

  /**
   * 刷新当前页面
   *
   * @returns {Promise<void>}
   */
  async function refreshCurrentPage() {
    const { pageKey } = getCurrentPageState();
    if (!pageKey) {
      console.warn('[PageAdapter] 没有当前页面可刷新');
      return;
    }

    const adapter = getPageAdapter(pageKey);
    if (adapter && adapter.refresh) {
      // 使用自定义刷新逻辑
      await adapter.refresh();
    } else {
      // 默认刷新：重新加载
      const stateNode = document.getElementById('page-state');
      const routeParams = stateNode ? JSON.parse(stateNode.textContent || '{}') : {};
      await loadPage(pageKey, routeParams);
    }
  }

  // ============================================================
  // 4. DOM 操作辅助函数
  // ============================================================

  /**
   * 获取页面挂载点
   *
   * @param {string} pageKey - 页面标识
   * @returns {HTMLElement} 页面内容容器
   */
  function getPageMount(pageKey) {
    const container = document.querySelector(`[data-page-adapter="${pageKey}"]`);
    if (!container) {
      throw new Error(`未找到页面挂载点: ${pageKey}`);
    }
    return container;
  }

  /**
   * 获取页面内容区
   *
   * @param {string} pageKey - 页面标识
   * @returns {HTMLElement} 页面内容元素
   */
  function getPageContent(pageKey) {
    const mount = getPageMount(pageKey);
    const content = mount.querySelector('[data-page-content]');
    if (!content) {
      throw new Error(`未找到页面内容区: ${pageKey}`);
    }
    return content;
  }

  /**
   * 显示加载状态
   *
   * @param {string} pageKey - 页面标识
   */
  function showLoadingState(pageKey) {
    const mount = getPageMount(pageKey);
    const loading = mount.querySelector('[data-page-loading]');
    const error = mount.querySelector('[data-page-error]');
    const content = mount.querySelector('[data-page-content]');

    if (loading) loading.classList.remove('hidden');
    if (error) error.classList.add('hidden');
    if (content) content.classList.add('hidden');
  }

  /**
   * 隐藏加载状态
   *
   * @param {string} pageKey - 页面标识
   */
  function hideLoadingState(pageKey) {
    const mount = getPageMount(pageKey);
    const loading = mount.querySelector('[data-page-loading]');
    const content = mount.querySelector('[data-page-content]');

    if (loading) loading.classList.add('hidden');
    if (content) content.classList.remove('hidden');
  }

  /**
   * 显示错误状态
   *
   * @param {string} pageKey - 页面标识
   * @param {Error} error - 错误对象
   */
  function showErrorState(pageKey, error) {
    const mount = getPageMount(pageKey);
    const loading = mount.querySelector('[data-page-loading]');
    const errorEl = mount.querySelector('[data-page-error]');
    const errorMsg = mount.querySelector('[data-error-message]');
    const content = mount.querySelector('[data-page-content]');
    const retryBtn = mount.querySelector('[data-retry-btn]');

    if (loading) loading.classList.add('hidden');
    if (content) content.classList.add('hidden');
    if (errorEl) errorEl.classList.remove('hidden');
    if (errorMsg) errorMsg.textContent = error.message || '未知错误';

    if (retryBtn) {
      retryBtn.onclick = () => refreshCurrentPage();
    }
  }

  // ============================================================
  // 5. 导出公共接口
  // ============================================================

  global.PageAdapter = {
    // 页面注册
    registerPage,
    getPageAdapter,
    getRegisteredPages,

    // 页面生命周期
    loadPage,
    refreshCurrentPage,
    getCurrentPageState,

    // DOM 操作
    getPageMount,
    getPageContent,

    // 工具函数
    fetchPageData,
    normalizeApiResponse,
  };

  console.log('[PageAdapter] 页面适配器已加载');
})(window);
