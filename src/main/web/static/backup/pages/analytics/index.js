/**
 * 数据分析页面 - Page interactions
 *
 * 此页面使用 PageAdapter + renderers.js 模式
 * 主渲染逻辑在 renderers.js 的 renderAnalytics() 中
 */

(function () {
  'use strict';

  const PAGE_KEY = 'analytics';
  const root = document.getElementById(`${PAGE_KEY}-page-root`);

  if (!root) {
    console.error(`[${PAGE_KEY}] Page root not found`);
    return;
  }

  const state = {
    currentPeriod: 'day',
    currentMetric: 'read',
    chartInstances: {},
  };

  // ============================================================
  // 初始化
  // ============================================================

  function init() {
    bindEvents();
    initCharts();
  }

  function bindEvents() {
    // 时间周期筛选
    root.addEventListener('click', (event) => {
      const timeBtn = event.target.closest('[data-period]');
      if (timeBtn) {
        event.preventDefault();
        switchPeriod(timeBtn.dataset.period);
      }
    });

    // 指标筛选
    root.addEventListener('click', (event) => {
      const metricBtn = event.target.closest('[data-metric]');
      if (metricBtn) {
        event.preventDefault();
        switchMetric(metricBtn.dataset.metric);
      }
    });

    // 重试按钮
    root.addEventListener('click', (event) => {
      const retryBtn = event.target.closest('#analytics-error button, [data-retry-btn]');
      if (retryBtn) {
        event.preventDefault();
        if (window.PageAdapter) {
          window.PageAdapter.refreshCurrentPage();
        }
      }
    });
  }

  // ============================================================
  // 状态切换
  // ============================================================

  function switchPeriod(period) {
    state.currentPeriod = period;
    updateTimeButtons();
    // 触发数据重新加载或图表更新
    if (window.PageAdapter) {
      window.PageAdapter.refreshCurrentPage();
    }
  }

  function switchMetric(metric) {
    state.currentMetric = metric;
    updateMetricButtons();
    updateTrendChart();
  }

  function updateTimeButtons() {
    root.querySelectorAll('[data-period]').forEach(btn => {
      const active = btn.dataset.period === state.currentPeriod;
      btn.classList.toggle('active', active);
      btn.classList.toggle('bg-accent-purple', active);
      btn.classList.toggle('text-white', active);
      btn.classList.toggle('text-gray-400', !active);
    });
  }

  function updateMetricButtons() {
    root.querySelectorAll('[data-metric]').forEach(btn => {
      const active = btn.dataset.metric === state.currentMetric;
      btn.classList.toggle('active', active);
      btn.classList.toggle('bg-accent-purple/20', active);
      btn.classList.toggle('text-accent-purple', active);
      btn.classList.toggle('text-gray-400', !active);
    });
  }

  // ============================================================
  // 图表初始化 (使用简单的 CSS 图表，不依赖外部库)
  // ============================================================

  function initCharts() {
    // 图表将通过 PageAdapter 加载数据后渲染
    // 这里只注册图表容器的 ready 状态
    requestAnimationFrame(() => {
      renderPlatformChart();
      renderHeatmap();
      renderContentRanking();
      renderPlatformPerformance();
      renderTagCloud();
    });
  }

  function renderPlatformChart() {
    const canvas = document.getElementById('platformChart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const parent = canvas.parentElement;
    canvas.width = parent.offsetWidth;
    canvas.height = parent.offsetHeight;

    // 简单的饼图占位
    ctx.fillStyle = '#374151';
    ctx.beginPath();
    ctx.arc(canvas.width / 2, canvas.height / 2, 80, 0, 2 * Math.PI);
    ctx.fill();

    ctx.fillStyle = '#9CA3AF';
    ctx.font = '14px sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('平台占比分布', canvas.width / 2, canvas.height / 2);

    // 更新平台列表
    const list = document.getElementById('platformList');
    if (list && window.PageAdapter?.currentData) {
      const data = window.PageAdapter.currentData;
      const platforms = data.dashboard?.platforms || [];
      list.innerHTML = platforms.map(p => `
        <div class="flex items-center justify-between">
          <span class="text-sm text-gray-300">${escapeHtml(p.name)}</span>
          <span class="text-sm text-gray-500">${escapeHtml(p.percent)}%</span>
        </div>
      `).join('');
    }
  }

  function renderHeatmap() {
    const container = document.getElementById('heatmapRows');
    if (!container) return;

    // 渲染最近 12 周的热力图
    const weeks = Array.from({ length: 12 }, (_, i) => {
      const date = new Date();
      date.setDate(date.getDate() - (11 - i) * 7);
      return date;
    });

    container.innerHTML = weeks.map(week => {
      const weekNum = getWeekNumber(week);
      const days = Array.from({ length: 7 }, (_, i) => {
        const date = new Date(week);
        date.setDate(date.getDate() - (6 - i));
        const intensity = Math.random(); // 模拟数据
        return `
          <div class="w-3 h-3 rounded-sm ${getHeatmapColor(intensity)}" title="${date.toLocaleDateString()}"></div>
        `;
      }).join('');

      return `
        <div class="flex items-center gap-2">
          <span class="text-xs text-gray-500 w-8">W${weekNum}</span>
          <div class="flex gap-1">${days}</div>
        </div>
      `;
    }).join('');
  }

  function renderContentRanking() {
    const container = document.getElementById('contentRankList');
    if (!container) return;

    // 模拟热门内容数据
    const items = [
      { rank: 1, title: '如何使用 Obsidian 发布到多个平台', views: '12.5K' },
      { rank: 2, title: 'Obsidian 插件开发入门教程', views: '8.3K' },
      { rank: 3, title: 'Markdown 写作最佳实践', views: '6.7K' },
      { rank: 4, title: '知识管理系统的设计与实现', views: '5.2K' },
      { rank: 5, title: '跨平台发布工具对比分析', views: '4.1K' },
    ];

    container.innerHTML = items.map(item => `
      <div class="flex items-start gap-3">
        <span class="flex-shrink-0 w-6 h-6 rounded-full ${item.rank <= 3 ? 'bg-accent-purple/30 text-accent-purple' : 'bg-dark-700 text-gray-500'} flex items-center justify-center text-xs font-medium">${item.rank}</span>
        <div class="flex-1 min-w-0">
          <div class="text-sm text-white truncate">${escapeHtml(item.title)}</div>
          <div class="text-xs text-gray-500">${item.views} 阅读</div>
        </div>
      </div>
    `).join('');
  }

  function renderPlatformPerformance() {
    const tbody = document.getElementById('platformPerformanceBody');
    if (!tbody) return;

    // 模拟平台效能数据
    const platforms = [
      { name: '微信公众号', published: 156, reads: '45.2K', engagement: '3.8%', followers: '+128' },
      { name: '知乎', published: 143, reads: '32.1K', engagement: '5.2%', followers: '+89' },
      { name: '掘金', published: 98, reads: '18.7K', engagement: '4.1%', followers: '+56' },
      { name: 'CSDN', published: 87, reads: '15.3K', engagement: '2.9%', followers: '+42' },
    ];

    tbody.innerHTML = platforms.map(p => `
      <tr class="hover:bg-dark-700/30 transition-colors">
        <td class="px-6 py-4 font-medium text-white">${escapeHtml(p.name)}</td>
        <td class="px-6 py-4 text-right text-gray-300">${p.published}</td>
        <td class="px-6 py-4 text-right text-gray-300">${p.reads}</td>
        <td class="px-6 py-4 text-right text-accent-cyan">${p.engagement}</td>
        <td class="px-6 py-4 text-right text-green-400">${p.followers}</td>
      </tr>
    `).join('');
  }

  function renderTagCloud() {
    const container = document.getElementById('tagCloud');
    const performanceList = document.getElementById('tagPerformanceList');
    if (!container || !performanceList) return;

    // 模拟标签数据
    const tags = [
      { name: 'Obsidian', count: 45, avgReads: '3.2K' },
      { name: 'Python', count: 38, avgReads: '2.8K' },
      { name: '前端开发', count: 32, avgReads: '2.1K' },
      { name: '知识管理', count: 28, avgReads: '1.9K' },
      { name: 'Markdown', count: 25, avgReads: '1.7K' },
    ];

    container.innerHTML = tags.map(t => `
      <span class="px-3 py-1.5 rounded-full text-sm ${getTagColor(t.count)}">${escapeHtml(t.name)}</span>
    `).join('');

    performanceList.innerHTML = tags.slice(0, 3).map(t => `
      <div class="flex items-center justify-between">
        <span class="text-sm text-gray-300">${escapeHtml(t.name)}</span>
        <span class="text-sm text-accent-cyan">${t.avgReads}</span>
      </div>
    `).join('');
  }

  function updateTrendChart() {
    const canvas = document.getElementById('trendChart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    const parent = canvas.parentElement;
    canvas.width = parent.offsetWidth;
    canvas.height = parent.offsetHeight;

    // 清空画布
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // 绘制简单的趋势线
    ctx.strokeStyle = '#A78BFA';
    ctx.lineWidth = 2;
    ctx.beginPath();

    const points = 7;
    const stepX = canvas.width / (points - 1);
    const data = Array.from({ length: points }, () => Math.random() * 0.6 + 0.2);

    data.forEach((value, i) => {
      const x = i * stepX;
      const y = canvas.height * (1 - value);
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });

    ctx.stroke();

    // 绘制渐变填充
    const gradient = ctx.createLinearGradient(0, 0, 0, canvas.height);
    gradient.addColorStop(0, 'rgba(167, 139, 250, 0.2)');
    gradient.addColorStop(1, 'rgba(167, 139, 250, 0)');

    ctx.fillStyle = gradient;
    ctx.lineTo(canvas.width, canvas.height);
    ctx.lineTo(0, canvas.height);
    ctx.closePath();
    ctx.fill();
  }

  // ============================================================
  // 工具函数
  // ============================================================

  function getWeekNumber(date) {
    const d = new Date(Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()));
    const dayNum = d.getUTCDay() || 7;
    d.setUTCDate(d.getUTCDate() + 4 - dayNum);
    const yearStart = new Date(Date.UTC(d.getUTCFullYear(), 0, 1));
    return Math.ceil((((d - yearStart) / 86400000) + 1) / 7);
  }

  function getHeatmapColor(intensity) {
    if (intensity < 0.2) return 'bg-dark-700';
    if (intensity < 0.4) return 'bg-accent-purple/30';
    if (intensity < 0.6) return 'bg-accent-purple/60';
    return 'bg-accent-purple';
  }

  function getTagColor(count) {
    if (count > 40) return 'bg-accent-purple/30 text-accent-purple border border-accent-purple/30';
    if (count > 30) return 'bg-accent-cyan/20 text-accent-cyan border border-accent-cyan/20';
    return 'bg-dark-700 text-gray-400 border border-dark-600';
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
