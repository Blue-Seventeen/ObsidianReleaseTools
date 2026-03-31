/**
 * 页面渲染器 - 包含各页面的渲染逻辑
 *
 * 这个文件包含了从原始 app.js 迁移过来的页面渲染函数，
 * 适配到新的 PageAdapter 模式。
 */

(function (global) {
  'use strict';

  const { escapeHtml, formatNumber, formatRelativeTime, pill, renderTable, formatPercent } = global.SharedUtils || {};
  const { api, setActions } = global.AppHelpers || {};

  // ============================================================
  // 工具函数
  // ============================================================

  function platformLabel(platform = '') {
    const normalized = String(platform || '').trim().toLowerCase();
    const labels = {
      'mp.weixin.qq.com': '微信公众号',
      weixin: '微信公众号',
      weixinmp: '微信公众号',
      'zhihu.com': '知乎',
      'zhuanlan.zhihu.com': '知乎',
      'csdn.net': 'CSDN',
      'juejin.cn': '稀土掘金',
      juejin: '稀土掘金',
      'xiaohongshu.com': '小红书',
      xhs: '小红书',
      'bilibili.com': '哔哩哔哩',
      bilibili: '哔哩哔哩',
    };
    return labels[normalized] || normalized || '未命名平台';
  }

  function platformTone(platform = '') {
    const label = platformLabel(platform);
    const tones = {
      '微信公众号': 'green',
      '知乎': 'blue',
      'CSDN': 'orange',
      '稀土掘金': 'cyan',
      '小红书': 'pink',
      '哔哩哔哩': 'violet',
    };
    return tones[label] || 'violet';
  }

  function platformMonogram(label = '') {
    const normalized = String(label || '').trim().replace(/\s+/g, '');
    if (!normalized) return 'PL';
    return normalized.length <= 2 ? normalized : normalized.slice(0, 2);
  }

  function renderOverviewMetricCard(metric = {}) {
    const tone = metric.tone || 'violet';
    const value = metric.valueText || (typeof metric.value === 'number' ? formatNumber(metric.value) : String(metric.value ?? '--'));

    return `
      <article class="overview-metric-card overview-metric-card--${escapeHtml(tone)}">
        <div class="overview-metric-head">
          <div class="overview-metric-icon">${escapeHtml(metric.glyph || '•')}</div>
          ${metric.badge ? `<span class="overview-metric-badge">${escapeHtml(metric.badge)}</span>` : ''}
        </div>
        <div class="overview-metric-value">${escapeHtml(value)}</div>
        <div class="overview-metric-label">${escapeHtml(metric.label || '')}</div>
        ${metric.meta ? `<div class="overview-metric-meta">${escapeHtml(metric.meta)}</div>` : ''}
        ${metric.trend ? `<div class="overview-metric-trend overview-metric-trend--${escapeHtml(metric.trendTone || 'neutral')}">${escapeHtml(metric.trend)}</div>` : ''}
      </article>
    `;
  }

  function renderOverviewPlatformCard(platform = {}) {
    const tone = platform.accent || 'violet';
    const status = platform.status || 'idle';
    const percent = Math.max(0, Math.min(100, Number(platform.progress_percent) || 0));
    const tagName = platform.route ? 'a' : 'article';
    const href = platform.route ? ` href="${escapeHtml(platform.route)}"` : '';

    return `
      <${tagName} class="overview-platform-card overview-platform-card--${escapeHtml(tone)}"${href}>
        <div class="overview-platform-head">
          <div class="overview-platform-mark">${escapeHtml(platformMonogram(platform.platform_label))}</div>
          <div class="overview-platform-copy">
            <div class="overview-platform-name">${escapeHtml(platform.platform_label || '未命名平台')}</div>
            <div class="overview-platform-meta">${escapeHtml(`${platform.account_count ?? 0} 个账号 / ${platform.plugin_count ?? 0} 个插件`)}</div>
          </div>
          <span class="overview-platform-state overview-platform-state--${escapeHtml(status)}">${escapeHtml(platform.status_label || '')}</span>
        </div>
        <div class="overview-platform-stat-value">${escapeHtml(platform.stat_value || '--')}</div>
        <div class="overview-platform-stat-label">${escapeHtml(platform.stat_label || '')}</div>
        <div class="overview-progress">
          <div class="overview-progress-bar"><span style="width:${percent}%"></span></div>
          <div class="overview-progress-meta">${escapeHtml(platform.progress_label || '')}</div>
        </div>
        <div class="overview-platform-foot">${escapeHtml(platform.stat_meta || '')}</div>
      </${tagName}>
    `;
  }

  // ============================================================
  // 页面渲染函数
  // ============================================================

  /**
   * 渲染概览页
   */
  async function renderOverview(pageData, routeParams) {
    const content = global.PageAdapter.getPageContent('overview');
    const stats = pageData.stats || {};
    const health = pageData.health || {};
    const platformSummary = pageData.platform_summary || [];
    const activityFeed = pageData.activity_feed || [];

    const metricsHtml = (stats.metrics || []).map(renderOverviewMetricCard).join('');
    const platformsHtml = platformSummary.map(renderOverviewPlatformCard).join('');
    const activityHtml = activityFeed.map(item => `
      <div class="overview-activity-item">
        <span class="overview-activity-dot overview-activity-dot--${item.kind || 'info'}"></span>
        <div class="overview-activity-copy">
          <div class="overview-activity-title">${escapeHtml(item.title || '系统动态')}</div>
          <div class="overview-activity-meta">${escapeHtml(item.detail || '')}</div>
        </div>
        <div class="overview-activity-time">${escapeHtml(formatRelativeTime(item.timestamp))}</div>
      </div>
    `).join('');

    content.innerHTML = `
      <section class="overview-section">
        <div class="overview-metrics-grid">${metricsHtml}</div>
        <div class="overview-platforms-grid">${platformsHtml}</div>
        <div class="overview-activity-list">${activityHtml}</div>
      </section>
    `;

    // 设置动作按钮
    setActions([
      { label: '刷新概览', variant: 'btn-primary', onClick: () => global.PageAdapter.refreshCurrentPage() },
      { label: '查看详情', variant: 'btn-secondary', onClick: () => {} },
    ]);
  }

  /**
   * 渲染插件页
   */
  async function renderPlugins(pageData, routeParams) {
    const content = global.PageAdapter.getPageContent('plugins');
    const plugins = pageData.plugins || [];

    const pluginsHtml = plugins.map(plugin => {
      const capabilities = Object.keys(plugin.capabilities || {});
      return `
        <article class="plugin-hub-card plugin-hub-card--${escapeHtml(platformTone(plugin.platform))}">
          <div class="plugin-hub-card-head">
            <div class="plugin-hub-icon">${escapeHtml(platformMonogram(platformLabel(plugin.platform)))}</div>
            <span class="overview-signal-badge overview-signal-badge--${plugin.status === 'loaded' ? 'success' : plugin.status === 'disabled' ? 'neutral' : 'warning'}">${escapeHtml(plugin.status === 'loaded' ? '运行中' : plugin.status)}</span>
          </div>
          <div class="plugin-hub-title">${escapeHtml(plugin.name || plugin.plugin_id)}</div>
          <div class="plugin-hub-copy">${escapeHtml(platformLabel(plugin.platform))} · ${escapeHtml(plugin.version || 'v1.0.0')}</div>
          <div class="plugin-hub-tags">
            ${capabilities.slice(0, 3).map(name => `<span class="tag-chip tag-chip--${escapeHtml(platformTone(plugin.platform))}">${escapeHtml(name)}</span>`).join('')}
          </div>
          <div class="plugin-hub-foot">
            <span>${escapeHtml(plugin.source_type || 'directory')}</span>
            <a href="/plugins/${escapeHtml(plugin.plugin_id)}">查看配置</a>
          </div>
        </article>
      `;
    }).join('');

    content.innerHTML = `<section class="plugin-hub-grid">${pluginsHtml}</section>`;

    setActions([
      { label: '刷新插件', variant: 'btn-primary', onClick: () => global.PageAdapter.refreshCurrentPage() },
    ]);
  }

  /**
   * 渲染账号页
   */
  async function renderAccounts(pageData, routeParams) {
    const content = global.PageAdapter.getPageContent('accounts');
    content.innerHTML = '<p>账号管理页面（待实现）</p>';
  }

  /**
   * 渲染文章页（资源仓库）
   */
  async function renderArticles(pageData, routeParams) {
    const content = global.PageAdapter.getPageContent('articles');

    // 使用 mock API 端点获取数据
    const data = global.PageAdapter.currentData || pageData;

    const page = data.page || {};
    const directoryBrowser = data.directoryBrowser || {};
    const filesPanel = data.filesPanel || {};
    const files = data.files || [];
    const tagsPanel = data.tagsPanel || {};
    const pinnedFolders = data.pinnedFolders || { items: [] };

    // 渲染页面头部
    const headerHtml = `
      <div class="resource-repo-header">
        <div class="resource-repo-title">
          <h1 class="text-2xl font-bold text-white">${escapeHtml(page.title || '资源仓库')}</h1>
          <p class="text-gray-500 text-sm">${escapeHtml(page.description || '')}</p>
        </div>
        <div class="resource-repo-actions">
          <button onclick="window.PageAdapter.refreshCurrentPage()" class="btn btn-secondary">
            <span class="btn-icon">⟳</span> 刷新仓库
          </button>
          <button onclick="batchPublish()" class="btn btn-primary">
            <span class="btn-icon">↑</span> 批量发布
          </button>
        </div>
      </div>
    `;

    // 渲染统计卡片
    const repoCardsHtml = (page.repositoryCards || []).map(card => `
      <div class="resource-card">
        <div class="resource-card-icon">${card.type === 'published' ? '✓' : '📁'}</div>
        <div class="resource-card-label">${escapeHtml(card.name)}</div>
        <div class="resource-card-path">${escapeHtml(card.path)}</div>
      </div>
    `).join('');

    // 渲染文件列表
    const filesHtml = files.length > 0 ? files.map(file => `
      <div class="file-row ${file.status === 'published' ? 'file-row--published' : ''}" data-file-id="${escapeHtml(file.id)}">
        <input type="checkbox" class="file-checkbox" data-file-id="${escapeHtml(file.id)}">
        <div class="file-icon">📄</div>
        <div class="file-info">
          <div class="file-name">${escapeHtml(file.name.replace(/\\.md$/i, ''))}</div>
          <div class="file-meta">
            <span class="file-size">${escapeHtml(file.size || '0 KB')}</span>
            <span class="file-words">${(file.wordCount || 0).toLocaleString()} 字</span>
            <span class="file-updated">${escapeHtml((file.updatedAt || '').split(' ')[0])}</span>
          </div>
          <div class="file-tags">
            ${(file.tags || []).slice(0, 3).map(tag => `<span class="tag-chip">${escapeHtml(tag)}</span>`).join('')}
          </div>
        </div>
        <div class="file-status">
          <span class="status-badge status-badge--${file.statusTone || 'gray'}">${escapeHtml(file.statusLabel || file.status)}</span>
        </div>
        <div class="file-actions">
          <button class="btn-icon" onclick="openFileDetail('${escapeHtml(file.id)}')" title="查看详情">👁</button>
          <button class="btn-icon" onclick="editFile('${escapeHtml(file.id)}')" title="编辑">✏</button>
          <button class="btn-icon" onclick="publishFile('${escapeHtml(file.id)}')" title="发布">↑</button>
        </div>
      </div>
    `).join('') : '<div class="empty-state">当前目录下没有文件</div>';

    // 渲染标签面板
    const tagsHtml = (tagsPanel.tags || []).map(tag => `
      <span class="tag-pill tag-pill--${tag.tone || 'default'}">${escapeHtml(tag.name)}</span>
    `).join('');

    // 渲染固定文件夹
    const pinnedHtml = (pinnedFolders.items || []).map(folder => `
      <div class="folder-card folder-card--${folder.tone || 'default'}">
        <div class="folder-icon">${folder.icon === 'published' ? '✓' : '📁'}</div>
        <div class="folder-info">
          <div class="folder-name">${escapeHtml(folder.name)}</div>
          <div class="folder-count">${folder.count || 0} 文件</div>
        </div>
        ${folder.badge ? `<span class="folder-badge">${escapeHtml(folder.badge)}</span>` : ''}
      </div>
    `).join('');

    content.innerHTML = `
      ${headerHtml}
      <section class="resource-repo-cards">${repoCardsHtml}</section>
      <section class="resource-repo-main">
        <aside class="resource-sidebar">
          <div class="sidebar-section">
            <h3 class="sidebar-title">固定文件夹</h3>
            <div class="folder-list">${pinnedHtml}</div>
          </div>
          <div class="sidebar-section">
            <h3 class="sidebar-title">标签筛选</h3>
            <div class="tag-list">${tagsHtml}</div>
          </div>
        </aside>
        <main class="resource-content">
          <div class="resource-header">
            <h2 class="resource-heading">文件列表</h2>
            <div class="resource-filters">
              <select class="filter-select" id="categoryFilter">
                ${(filesPanel.filters?.categories || []).map(f => `<option value="${escapeHtml(f.id)}">${escapeHtml(f.label)}</option>`).join('')}
              </select>
              <select class="filter-select" id="statusFilter">
                ${(filesPanel.filters?.statuses || []).map(f => `<option value="${escapeHtml(f.id)}">${escapeHtml(f.label)}</option>`).join('')}
              </select>
            </div>
          </div>
          <div class="file-list">${filesHtml}</div>
        </main>
      </section>
      <div id="fileDetailPanel" class="detail-panel hidden"></div>
    `;

    // 设置动作按钮
    setActions([
      { label: '刷新仓库', variant: 'btn-primary', onClick: () => global.PageAdapter.refreshCurrentPage() },
      { label: '批量发布', variant: 'btn-secondary', onClick: () => batchPublish() },
    ]);
  }

  /**
   * 渲染发布页（任务队列）
   */
  async function renderPublish(pageData, routeParams) {
    const content = global.PageAdapter.getPageContent('publish');

    // 使用 mock API 端点获取数据
    const data = global.PageAdapter.currentData || pageData;

    const page = data.page || {};
    const queueOverview = data.queueOverview || {};
    const tasks = data.tasks || {};
    const platformLoads = data.platformLoads || [];
    const recentCompleted = data.recentCompleted || [];
    const filters = data.filters || {};

    const status = queueOverview.status || {};
    const summaryCards = queueOverview.summaryCards || [];
    const runningTasks = tasks.running || [];
    const pendingTasks = tasks.pending || [];

    // 渲染页面头部
    const headerHtml = `
      <div class="task-queue-header">
        <div class="task-queue-title">
          <h1 class="text-2xl font-bold text-white">${escapeHtml(page.title || '任务队列')}</h1>
          <p class="text-gray-500 text-sm">${escapeHtml(page.subtitle || '')}</p>
        </div>
        <div class="task-queue-status">
          <div class="status-indicator status-indicator--${status.isPaused ? 'paused' : 'running'}">
            <span class="status-dot"></span>
            <span class="status-text">${escapeHtml(status.text || (status.isPaused ? '已暂停' : '运行中'))}</span>
          </div>
          <div class="status-meta">
            <span>并发: ${escapeHtml(String(status.activeWorkers || '--'))}/${escapeHtml(String(status.maxWorkers || '--'))}</span>
          </div>
        </div>
        <div class="task-queue-actions">
          <button id="pauseQueueBtn" onclick="toggleQueuePause()" class="btn btn-secondary">
            ${status.isPaused ? '▶ 恢复队列' : '⏸ 暂停队列'}
          </button>
          <button onclick="clearCompleted()" class="btn btn-secondary">
            🗑 清理已完成
          </button>
        </div>
      </div>
    `;

    // 渲染统计卡片
    const cardsHtml = summaryCards.map(card => `
      <div class="task-card task-card--${card.accent || 'gray'}">
        <div class="task-card-icon">${card.icon === 'clock' ? '⏱' : card.icon === 'queue' ? '📋' : '📊'}</div>
        <div class="task-card-value">${escapeHtml(card.value)}</div>
        <div class="task-card-label">${escapeHtml(card.label)}</div>
        ${card.badge ? `<span class="task-card-badge">${escapeHtml(card.badge)}</span>` : ''}
      </div>
    `).join('');

    // 渲染运行中的任务
    const runningHtml = runningTasks.length > 0 ? runningTasks.map(task => `
      <div class="task-row task-row--running" data-task-id="${escapeHtml(task.id)}">
        <div class="task-row-header">
          <div class="task-spinner"></div>
          <div class="task-title">${escapeHtml(task.title)}</div>
          <div class="task-priority task-priority--${task.priority || 'normal'}">${escapeHtml(task.priorityLabel || '普通')}</div>
        </div>
        <div class="task-row-meta">
          <span class="task-platform" style="--platform-accent: ${task.platform?.accent || 'gray'}">
            ${escapeHtml(task.platform?.name || '')}
          </span>
          <span>•</span>
          <span>${escapeHtml(task.taskType?.label || '发布任务')}</span>
          <span>•</span>
          <span class="task-elapsed">${escapeHtml(task.elapsed || '--:--:--')}</span>
        </div>
        <div class="task-progress">
          <div class="progress-bar">
            <div class="progress-fill" style="width: ${task.progress || 0}%"></div>
          </div>
          <span class="progress-text">${escapeHtml(String(task.progress || 0))}%</span>
        </div>
        <div class="task-step">${escapeHtml(task.currentStep || '')}</div>
        <div class="task-row-actions">
          <button onclick="viewTaskDetail('${escapeHtml(task.id)}')" class="btn-icon" title="查看详情">👁</button>
          <button onclick="cancelTask('${escapeHtml(task.id)}')" class="btn-icon" title="取消">✕</button>
        </div>
      </div>
    `).join('') : '';

    // 渲染等待中的任务
    const pendingHtml = pendingTasks.length > 0 ? `
      <div class="task-section">
        <div class="task-section-title">等待中</div>
        ${pendingTasks.map(task => `
          <div class="task-row task-row--pending" data-task-id="${escapeHtml(task.id)}">
            <div class="task-row-header">
              <div class="task-placeholder"></div>
              <div class="task-title">${escapeHtml(task.title)}</div>
              <div class="task-position">#${escapeHtml(String(task.queuePosition || 1))}</div>
            </div>
            <div class="task-row-meta">
              <span class="task-platform" style="--platform-accent: ${task.platform?.accent || 'gray'}">
                ${escapeHtml(task.platform?.name || '')}
              </span>
              <span>•</span>
              <span>${escapeHtml(task.estimatedTime || '等待中')}</span>
            </div>
          </div>
        `).join('')}
      </div>
    ` : '';

    // 渲染平台负载
    const loadsHtml = platformLoads.length > 0 ? `
      <div class="platform-loads">
        <h4 class="sidebar-title">平台负载</h4>
        ${platformLoads.map(load => `
          <div class="load-item">
            <div class="load-info">
              <span class="load-name">${escapeHtml(load.name)}</span>
              <span class="load-percent">${escapeHtml(load.statusText || load.usagePercent + '%')}</span>
            </div>
            <div class="progress-bar">
              <div class="progress-fill progress-fill--${load.accent || 'gray'}" style="width: ${load.usagePercent}%"></div>
            </div>
          </div>
        `).join('')}
      </div>
    ` : '';

    // 渲染最近完成
    const recentHtml = recentCompleted.length > 0 ? `
      <div class="recent-completed">
        <h4 class="sidebar-title">最近完成</h4>
        ${recentCompleted.map(item => `
          <div class="recent-item" onclick="viewTaskDetail('${escapeHtml(item.id)}')">
            <div class="recent-icon recent-icon--${item.result || 'success'}">
              ${item.result === 'failed' ? '✕' : '✓'}
            </div>
            <div class="recent-info">
              <div class="recent-title">${escapeHtml(item.title)}</div>
              <div class="recent-meta">
                <span>${escapeHtml(item.platform?.name || '')}</span>
                <span>•</span>
                <span>${escapeHtml(item.timeText || '')}</span>
              </div>
            </div>
            <div class="recent-result">${escapeHtml(item.resultText || item.result)}</div>
          </div>
        `).join('')}
      </div>
    ` : '';

    content.innerHTML = `
      ${headerHtml}
      <section class="task-cards">${cardsHtml}</section>
      <section class="task-queue-main">
        <main class="task-list-section">
          <div class="task-list-header">
            <h2 class="task-list-title">实时队列</h2>
            <select class="filter-select" id="taskFilterSelect">
              ${(filters.items || []).map(f => `<option value="${escapeHtml(f.value)}">${escapeHtml(f.label)}</option>`).join('')}
            </select>
          </div>
          <div class="task-list">
            ${runningHtml || '<div class="empty-state">当前没有运行中的任务</div>'}
            ${pendingHtml}
          </div>
        </main>
        <aside class="task-sidebar">
          ${loadsHtml}
          ${recentHtml}
        </aside>
      </section>
      <div id="taskDetailPanel" class="detail-panel hidden"></div>
    `;

    // 设置动作按钮
    setActions([
      { label: '刷新队列', variant: 'btn-primary', onClick: () => global.PageAdapter.refreshCurrentPage() },
      { label: status.isPaused ? '恢复队列' : '暂停队列', variant: 'btn-secondary', onClick: () => toggleQueuePause() },
    ]);
  }

  /**
   * 渲染消息页（消息中心）
   */
  async function renderMessages(pageData, routeParams) {
    const content = global.PageAdapter.getPageContent('messages');

    // 使用 mock API 端点获取数据
    const data = global.PageAdapter.currentData || pageData;

    const page = data.page || {};
    const overviewCards = data.overviewCards || [];
    const filters = data.filters || {};
    const messages = data.messages || [];
    const interactionText = data.interactionText || {};

    const unreadCount = messages.filter(m => m.unread).length;

    // 渲染页面头部
    const headerHtml = `
      <div class="message-center-header">
        <div class="message-center-title">
          <h1 class="text-2xl font-bold text-white">${escapeHtml(page.title || '消息中心')}</h1>
          <div class="unread-badge">
            <span class="unread-count">${unreadCount}</span>
            <span class="unread-label">${escapeHtml(page.unreadSuffix || '条未读')}</span>
          </div>
          <p class="text-gray-500 text-sm">${escapeHtml(page.subtitle || '')}</p>
        </div>
        <div class="message-center-actions">
          <button onclick="markAllRead()" class="btn btn-secondary">
            <span class="btn-icon">✓</span> ${escapeHtml(page.markAllReadLabel || '全部已读')}
          </button>
          <button onclick="clearAllMessages()" class="btn btn-secondary btn-danger">
            <span class="btn-icon">🗑</span> ${escapeHtml(page.clearAllLabel || '清空消息')}
          </button>
        </div>
      </div>
    `;

    // 渲染统计卡片
    const cardsHtml = overviewCards.map(card => `
      <button onclick="setMessageFilter('${escapeHtml(card.filterValue)}')" class="message-card message-card--${card.tone || 'gray'}">
        <div class="message-card-icon">${card.icon === 'list' ? '📋' : card.icon === 'warning' ? '⚠' : card.icon === 'error' ? '❌' : '✓'}</div>
        <div class="message-card-value">${escapeHtml(card.value)}</div>
        <div class="message-card-label">${escapeHtml(card.label)}</div>
      </button>
    `).join('');

    // 渲染筛选器
    const filtersHtml = (filters.items || []).map(item => `
      <button
        onclick="setMessageFilter('${escapeHtml(item.value)}')"
        class="filter-btn ${data.activeFilter === item.value ? 'filter-btn--active' : ''}"
        data-filter="${escapeHtml(item.value)}">
        ${escapeHtml(item.label)}
      </button>
    `).join('');

    // 渲染消息列表
    const messagesHtml = messages.length > 0 ? messages.map(msg => {
      const unreadClass = msg.unread ? 'message-item--unread' : '';
      const toneClass = msg.tone || 'gray';
      return `
        <div class="message-item ${unreadClass}" onclick="openMessageDetail('${escapeHtml(msg.id)}')" data-message-id="${escapeHtml(msg.id)}">
          <div class="message-icon message-icon--${toneClass}">
            ${msg.icon === 'success' ? '✓' : msg.icon === 'error' ? '✕' : msg.icon === 'warning' ? '⚠' : 'ℹ'}
          </div>
          <div class="message-content">
            <div class="message-header">
              <h4 class="message-title">${escapeHtml(msg.title)}</h4>
              ${msg.statusBadge ? `<span class="status-badge status-badge--${msg.statusBadge.tone || 'gray'}">${escapeHtml(msg.statusBadge.label)}</span>` : ''}
              ${msg.unread ? '<span class="unread-dot"></span>' : ''}
            </div>
            <p class="message-summary">${escapeHtml(msg.summary || '')}</p>
            <div class="message-meta">
              ${(msg.platformTags || []).map(tag => `<span class="platform-tag">${escapeHtml(tag.label)}</span>`).join('')}
              <span>•</span>
              <span class="message-time">${escapeHtml(msg.timeText || '')}</span>
              ${msg.highlightText ? `<span>•</span><span class="message-highlight message-highlight--${msg.highlightTone || 'cyan'}">${escapeHtml(msg.highlightText)}</span>` : ''}
            </div>
          </div>
          <button onclick="deleteMessage(event, '${escapeHtml(msg.id)}')" class="btn-icon btn-icon-danger" title="删除">✕</button>
        </div>
      `;
    }).join('') : `<div class="empty-state">${escapeHtml(page.emptyText || '暂无消息')}</div>`;

    content.innerHTML = `
      ${headerHtml}
      <section class="message-cards">${cardsHtml}</section>
      <section class="message-center-main">
        <div class="message-filters">${filtersHtml}</div>
        <div class="message-list">
          <div class="message-list-header">
            <h2 class="message-list-title">${escapeHtml(page.listTitle || '消息列表')}</h2>
            <div class="auto-refresh-indicator">
              <span class="refresh-text">${escapeHtml(page.autoRefreshLabel || '自动刷新')}</span>
              <span class="refresh-dot"></span>
            </div>
          </div>
          <div class="message-items">
            ${messagesHtml}
          </div>
        </div>
      </section>
      <div id="messageDetailPanel" class="detail-panel hidden"></div>
    `;

    // 设置动作按钮
    setActions([
      { label: '刷新消息', variant: 'btn-primary', onClick: () => global.PageAdapter.refreshCurrentPage() },
      { label: page.markAllReadLabel || '全部已读', variant: 'btn-secondary', onClick: () => markAllRead() },
    ]);
  }

  /**
   * 渲染分析页 - 完整实现
   */
  async function renderAnalytics(pageData, routeParams) {
    const content = global.PageAdapter.getPageContent('analytics');
    const page = pageData.page || {};
    const config = pageData.config || {};
    const dashboard = pageData.dashboard || {};

    // 当前选中的周期和指标
    const currentPeriod = config.defaultPeriod || 'day';
    const currentMetric = config.defaultMetric || 'read';
    const periodData = dashboard.periods?.[currentPeriod] || {};

    // 渲染页面头部
    const headerHtml = `
      <div class="analytics-header">
        <div>
          <h1 class="text-3xl font-bold text-white mb-1">${escapeHtml(page.title || '数据分析')}</h1>
          <p class="text-gray-500 text-sm">${escapeHtml(page.subtitle || '')}</p>
        </div>
        <div class="flex items-center gap-4">
          <div class="glass-panel rounded-lg p-1 flex gap-1" id="timeFilter">
            ${Object.entries(config.periods || {}).map(([key, item]) => `
              <button class="time-btn ${key === currentPeriod ? 'active' : ''} px-3 py-1.5 rounded-md text-xs font-medium transition-all" data-period="${escapeHtml(key)}">${escapeHtml(item.label)}</button>
            `).join('')}
          </div>
          <button class="glass-panel hover:bg-dark-700 text-gray-300 px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l4 4m4-4v12"></path></svg>
            导出报告
          </button>
        </div>
      </div>
    `;

    // 渲染聚合卡片
    const cardsHtml = (periodData.summaryCards || []).map(card => {
      const trendIcon = card.trend?.direction === 'up' ? '↑' : card.trend?.direction === 'down' ? '↓' : '—';
      const trendClass = card.trend?.direction === 'up' ? 'text-green-400' : card.trend?.direction === 'down' ? 'text-red-400' : 'text-yellow-400';
      return `
        <div class="glass-panel rounded-2xl p-6 glow-border metric-card">
          <div class="flex justify-between items-start mb-4">
            <span class="text-xs text-gray-500 uppercase tracking-wider">${escapeHtml(card.label)}</span>
            <span class="text-xs flex items-center gap-1 px-2 py-1 rounded-full ${trendClass} bg-gray-800">
              <span>${trendIcon}</span>
              <span>${escapeHtml(card.trend?.value || '')}</span>
            </span>
          </div>
          <div class="text-4xl font-bold text-white mb-2 font-mono">${escapeHtml(card.value || '')}</div>
          <div class="text-xs text-gray-600">${escapeHtml(card.detail || '')}</div>
        </div>
      `;
    }).join('');

    const metricsGridHtml = `<div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">${cardsHtml}</div>`;

    // 渲染趋势图部分
    const trendSection = `
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        <div class="lg:col-span-2 glass-panel rounded-2xl p-6 glow-border">
          <div class="flex justify-between items-center mb-6">
            <div>
              <h3 class="text-lg font-semibold text-white">趋势分析</h3>
              <p class="text-xs text-gray-500 mt-1">${escapeHtml(periodData.trend?.subtitle || '')}</p>
            </div>
            <div class="flex gap-2 flex-wrap justify-end">
              ${Object.entries(config.metrics || {}).map(([key, item]) => `
                <button class="trend-metric-btn ${key === currentMetric ? 'active' : ''} px-3 py-1 rounded-lg text-xs transition-all" data-metric="${escapeHtml(key)}">${escapeHtml(item.label)}</button>
              `).join('')}
            </div>
          </div>
          <div class="h-80 chart-container">
            <canvas id="trendChart"></canvas>
          </div>
        </div>
        <div class="glass-panel rounded-2xl p-6 glow-border">
          <h3 class="text-lg font-semibold text-white mb-4">平台占比分布</h3>
          <div class="h-64 chart-container mb-4">
            <canvas id="platformChart"></canvas>
          </div>
          <div class="space-y-3" id="platformList">
            <div class="text-sm text-gray-500">加载中...</div>
          </div>
        </div>
      </div>
    `;

    // 渲染热力图和热门内容
    const heatmapAndTopContent = `
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        <div class="lg:col-span-2 glass-panel rounded-2xl p-6 glow-border">
          <h3 class="text-lg font-semibold text-white mb-4">发布活跃度热力图</h3>
          <p class="text-xs text-gray-500 mb-4">${escapeHtml(dashboard.heatmap?.subtitle || '')}</p>
          <div class="space-y-1" id="heatmapRows">
            <div class="text-sm text-gray-500">正在加载热力图...</div>
          </div>
        </div>
        <div class="glass-panel rounded-2xl p-6 glow-border">
          <h3 class="text-lg font-semibold text-white mb-4">热门内容 TOP 5</h3>
          <div class="space-y-4" id="contentRankList">
            <div class="text-sm text-gray-500">正在加载热门内容...</div>
          </div>
        </div>
      </div>
    `;

    // 渲染平台效能表和标签
    const platformAndTags = `
      <div class="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div class="lg:col-span-2 glass-panel rounded-2xl p-6 glow-border">
          <h3 class="text-lg font-semibold text-white mb-4">平台效能对比</h3>
          <div class="overflow-x-auto">
            <table class="w-full text-sm">
              <thead>
                <tr class="text-left text-gray-500 border-b border-dark-600">
                  <th class="pb-3 font-medium">平台</th>
                  <th class="pb-3 font-medium text-right">发布数</th>
                  <th class="pb-3 font-medium text-right">阅读量</th>
                  <th class="pb-3 font-medium text-right">互动率</th>
                  <th class="pb-3 font-medium text-right">粉丝增长</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-dark-600/50" id="platformPerformanceBody">
                <tr><td colspan="5" class="py-6 text-center text-gray-500">正在加载平台效能数据...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
        <div class="glass-panel rounded-2xl p-6 glow-border">
          <h3 class="text-lg font-semibold text-white mb-4">热门标签</h3>
          <div class="flex flex-wrap gap-2 mb-6" id="tagCloud">
            <span class="text-sm text-gray-500">正在加载标签云...</span>
          </div>
          <div class="border-t border-dark-600 pt-4">
            <h4 class="text-sm font-medium text-gray-400 mb-3">标签效能分析</h4>
            <div class="space-y-3" id="tagPerformanceList">
              <div class="text-sm text-gray-500">正在加载标签效能...</div>
            </div>
          </div>
        </div>
      </div>
    `;

    content.innerHTML = `
      <main class="ml-64 p-8 max-w-[1600px]">
        ${headerHtml}
        ${metricsGridHtml}
        ${trendSection}
        ${heatmapAndTopContent}
        ${platformAndTags}
      </main>
    `;

    // 设置动作按钮
    setActions([
      { label: '刷新数据', variant: 'btn-primary', onClick: () => global.PageAdapter.refreshCurrentPage() },
      { label: '导出报告', variant: 'btn-secondary', onClick: () => {} },
    ]);
  }

  /**
   * 渲染配额管理页 - 完整实现
   */
  async function renderQuota(pageData, routeParams) {
    const content = global.PageAdapter.getPageContent('quota');
    const page = pageData.page || {};
    const overviewCards = pageData.overviewCards || [];
    const filters = pageData.filters || {};
    const quotaGroups = pageData.quotaGroups || [];
    const headerSummary = pageData.headerSummary || {};
    const pagination = pageData.pagination || {};

    // 渲染页面头部
    const headerHtml = `
      <div class="flex justify-between items-center mb-8">
        <div>
          <h1 class="text-3xl font-bold text-white mb-1">${escapeHtml(page.title || '配额管理')}</h1>
          <p class="text-gray-500 text-sm">${escapeHtml(page.subtitle || '')}</p>
        </div>
        <div class="flex items-center gap-4">
          ${headerSummary.items ? headerSummary.items.map(item => `
            <div class="flex items-center gap-2 text-sm">
              <div class="w-2 h-2 rounded-full bg-${item.tone === 'cyan' ? 'accent-cyan' : item.tone === 'green' ? 'accent-green' : 'accent-yellow'} ${item.pulse ? 'animate-pulse' : ''}"></div>
              <span class="text-gray-400">${escapeHtml(item.label)}</span>
            </div>
          `).join('') : ''}
          <button class="bg-accent-purple hover:bg-accent-purple/80 text-white px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2 shadow-lg shadow-accent-purple/20" onclick="window.PageAdapter.refreshCurrentPage()">
            <span>+</span> ${escapeHtml(page.primaryActionLabel || '创建分组')}
          </button>
        </div>
      </div>
    `;

    // 渲染概览卡片
    const cardsHtml = overviewCards.map(card => `
      <div class="glass-panel rounded-2xl p-6 glow-border">
        <div class="flex justify-between items-start mb-4">
          <div class="w-12 h-12 rounded-xl bg-${card.tone === 'purple' ? 'accent-purple/20' : card.tone === 'cyan' ? 'accent-cyan/20' : 'accent-green/20'} flex items-center justify-center text-${card.tone === 'purple' ? 'accent-purple' : card.tone === 'cyan' ? 'accent-cyan' : 'accent-green'}">
            <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 7h6m0 10v-3m-3 3h.01M9 17h.01M9 14h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path></svg>
          </div>
          <span class="text-xs text-gray-500 uppercase tracking-wider">${escapeHtml(card.label)}</span>
        </div>
        <div class="text-3xl font-bold text-white mb-1">${escapeHtml(card.value)}${card.suffix ? escapeHtml(card.suffix) : ''}</div>
        ${card.sideValue ? `<div class="text-sm text-gray-400">${escapeHtml(card.sideValue)} ${escapeHtml(card.sideLabel || '')}</div>` : ''}
      </div>
    `).join('');

    // 渲染配额分组列表
    const groupsTableHtml = `
      <div class="glass-panel rounded-2xl overflow-hidden glow-border">
        <div class="p-4 border-b border-dark-600/50 flex items-center justify-between">
          <div class="flex items-center gap-4">
            <input type="text" placeholder="${escapeHtml(page.searchPlaceholder || '搜索分组')}" class="bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-gray-300 w-64">
            <select class="bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-gray-300">
              ${filters.typeOptions?.map(opt => `<option value="${escapeHtml(opt.value)}">${escapeHtml(opt.label)}</option>`).join('')}
            </select>
            <select class="bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-gray-300">
              ${filters.statusOptions?.map(opt => `<option value="${escapeHtml(opt.value)}">${escapeHtml(opt.label)}</option>`).join('')}
            </select>
          </div>
          <button class="text-sm text-gray-400 hover:text-white flex items-center gap-2">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l4 4m4-4v12"></path></svg>
            ${escapeHtml(page.exportLabel || '导出')}
          </button>
        </div>
        <div class="overflow-x-auto">
          <table class="w-full text-sm text-left">
            <thead class="bg-dark-700/50 text-gray-400">
              <tr>
                <th class="px-6 py-4 font-medium">分组信息</th>
                <th class="px-6 py-4 font-medium">配额类型</th>
                <th class="px-6 py-4 font-medium">剩余额度</th>
                <th class="px-6 py-4 font-medium">使用进度</th>
                <th class="px-6 py-4 font-medium">状态</th>
                <th class="px-6 py-4 font-medium text-right">操作</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-dark-600/50">
              ${quotaGroups.length > 0 ? quotaGroups.map(group => `
                <tr class="group hover:bg-dark-700/30 transition-colors">
                  <td class="px-6 py-4">
                    <div class="font-medium text-white">${escapeHtml(group.name)}</div>
                    <div class="text-xs text-gray-500">${escapeHtml(group.description || '')}</div>
                  </td>
                  <td class="px-6 py-4">
                    <span class="px-2 py-1 rounded text-xs ${group.quotaType === 'time' ? 'bg-accent-cyan/20 text-accent-cyan' : 'bg-accent-green/20 text-accent-green'}">${escapeHtml(group.quotaTypeLabel)}</span>
                  </td>
                  <td class="px-6 py-4">
                    <div class="text-white">${escapeHtml(group.remainingValue)}</div>
                    <div class="text-xs text-gray-500">${escapeHtml(group.remainingHint)}</div>
                  </td>
                  <td class="px-6 py-4">
                    <div class="w-full bg-dark-600 rounded-full h-2">
                      <div class="h-2 rounded-full bg-gradient-to-r ${group.statusTone === 'green' ? 'from-green-500 to-green-400' : 'from-yellow-500 to-orange-500'}" style="width: ${group.remainingPercent || 0}%"></div>
                    </div>
                  </td>
                  <td class="px-6 py-4">
                    <span class="px-2 py-1 rounded text-xs ${group.statusTone === 'green' ? 'bg-green-500/20 text-green-400' : group.statusTone === 'yellow' ? 'bg-yellow-500/20 text-yellow-400' : 'bg-gray-500/20 text-gray-400'}">${escapeHtml(group.statusLabel)}</span>
                  </td>
                  <td class="px-6 py-4 text-right">
                    <button class="text-accent-purple hover:text-accent-cyan text-xs">管理</button>
                  </td>
                </tr>
              `).join('') : '<tr><td colspan="6" class="px-6 py-10 text-center text-gray-500">暂无配额分组</td></tr>'}
            </tbody>
          </table>
        </div>
        <div class="px-6 py-4 border-t border-dark-600/50 flex items-center justify-between bg-dark-800/30 text-sm text-gray-500">
          <span>显示 0-0 条，共 ${quotaGroups.length} 条</span>
          <div class="flex items-center gap-2">
            <button class="px-3 py-1.5 rounded-lg border border-dark-600 text-gray-400">${escapeHtml(pagination.prevLabel || '上一页')}</button>
            <button class="px-3 py-1.5 rounded-lg border border-dark-600 text-gray-400">${escapeHtml(pagination.nextLabel || '下一页')}</button>
          </div>
        </div>
      </div>
    `;

    content.innerHTML = `
      <main class="ml-64 p-8 max-w-[1600px]">
        ${headerHtml}
        <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">${cardsHtml}</div>
        ${groupsTableHtml}
      </main>
    `;

    // 设置动作按钮
    setActions([
      { label: '刷新配额', variant: 'btn-primary', onClick: () => global.PageAdapter.refreshCurrentPage() },
      { label: '创建分组', variant: 'btn-secondary', onClick: () => {} },
    ]);
  }

  // ============================================================
  // 导出
  // ============================================================

  global.PageRenderers = {
    renderOverview,
    renderPlugins,
    renderAccounts,
    renderArticles,
    renderPublish,
    renderMessages,
    renderAnalytics,
    renderQuota,
    renderSettings,
  };

  console.log('[PageRenderers] 页面渲染器已加载');
})(window);
