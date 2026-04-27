const DATA_ANALYSIS_API = "/api/analytics/page-data";

const PLATFORM_COLORS = {
    wechat: "#10b981",
    zhihu: "#3b82f6",
    csdn: "#ef4444",
    juejin: "#60a5fa",
    xhs: "#ec4899"
};

const TAG_TONES = {
    primary: { chip: "bg-accent-purple/20 text-accent-purple border border-accent-purple/30 hover:bg-accent-purple/30", value: "text-accent-purple", progress: "bg-accent-purple" },
    cyan: { chip: "bg-accent-cyan/20 text-accent-cyan border border-accent-cyan/30 hover:bg-accent-cyan/30", value: "text-accent-cyan", progress: "bg-accent-cyan" },
    green: { chip: "bg-green-500/20 text-green-400 border border-green-500/30 hover:bg-green-500/30", value: "text-green-400", progress: "bg-green-400" },
    blue: { chip: "bg-blue-500/20 text-blue-400 border border-blue-500/30 hover:bg-blue-500/30", value: "text-blue-400", progress: "bg-blue-400" },
    orange: { chip: "bg-orange-500/20 text-orange-400 border border-orange-500/30 hover:bg-orange-500/30", value: "text-orange-400", progress: "bg-orange-400" },
    pink: { chip: "bg-pink-500/20 text-pink-400 border border-pink-500/30 hover:bg-pink-500/30", value: "text-pink-400", progress: "bg-pink-400" },
    muted: { chip: "bg-dark-700 text-gray-400 border border-dark-600 hover:border-gray-500", value: "text-gray-400", progress: "bg-gray-500" }
};

const TAG_CLOUD_TONE_ORDER = ["primary", "cyan", "green", "blue", "orange", "pink", "muted", "muted", "muted"];
const TAG_PERFORMANCE_TONE_ORDER = ["primary", "cyan", "blue", "green", "orange", "pink"];

const STAT_ICON_MARKUP = {
    eye: `<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"></path></svg>`,
    heart: `<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4.318 6.318a4.5 4.5 0 000 6.364L12 20.364l7.682-7.682a4.5 4.5 0 00-6.364-6.364L12 7.636l-1.318-1.318a4.5 4.5 0 00-6.364 0z"></path></svg>`,
    share: `<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8.684 13.342C9.882 12.511 11.336 12 12.9 12c1.565 0 3.018.511 4.217 1.342M8.684 13.342A3 3 0 115.34 8.658a3 3 0 013.344 4.684zm8.433 0a3 3 0 103.344-4.684 3 3 0 00-3.344 4.684zM12 20a3 3 0 100-6 3 3 0 000 6z"></path></svg>`,
    bookmark: `<svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 5a2 2 0 012-2h10a2 2 0 012 2v17l-7-4-7 4V5z"></path></svg>`
};

const state = {
    data: null,
    period: "day",
    metric: "read",
    rankingMetric: "read",
    visiblePlatforms: new Set(),
    trendChart: null,
    pieChart: null,
    bound: false
};

function esc(value) {
    return String(value ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function entries(record) {
    return Object.entries(record || {}).filter(([key]) => !key.startsWith("_"));
}

function sum(values) {
    return (values || []).reduce((total, value) => total + Number(value || 0), 0);
}

function trimZero(text) {
    return text.replace(/\.0(?=[A-Z]|$)/, "");
}

function compact(value) {
    const number = Number(value || 0);
    const abs = Math.abs(number);
    if (abs >= 1000000) return `${trimZero((number / 1000000).toFixed(abs >= 10000000 ? 1 : 2))}M`;
    if (abs >= 1000) return `${trimZero((number / 1000).toFixed(abs >= 100000 ? 0 : 1))}K`;
    return number.toLocaleString("en-US");
}

function integerCount(value) {
    const number = Number(value || 0);
    return Math.abs(number) >= 1000 ? compact(number) : number.toLocaleString("en-US");
}

function signed(value, formatter = compact) {
    const number = Number(value || 0);
    if (number === 0) return "0";
    return `${number > 0 ? "+" : "-"}${formatter(Math.abs(number))}`;
}

function percent(value, digits = 1) {
    return `${Number(value || 0).toFixed(digits)}%`;
}

function rgba(hex, alpha) {
    const raw = hex.replace("#", "");
    const full = raw.length === 3 ? raw.split("").map((char) => char + char).join("") : raw;
    return `rgba(${parseInt(full.slice(0, 2), 16)}, ${parseInt(full.slice(2, 4), 16)}, ${parseInt(full.slice(4, 6), 16)}, ${alpha})`;
}

function platformColor(key) {
    return PLATFORM_COLORS[key] || "#6b7280";
}

function platformEntries() {
    return entries((state.data?.config || state.data?.meta)?.platforms);
}

function currentPeriodData() {
    return state.data?.dashboard?.periods?.[state.period] || null;
}

function currentSeries(metric = state.metric) {
    return currentPeriodData()?.trend?.series?.[metric] || {};
}

function periodLabel(periodKey) {
    return (state.data?.config || state.data?.meta)?.periods?.[periodKey]?.label || periodKey;
}

function metricLabel(metricKey) {
    return (state.data?.config || state.data?.meta)?.metrics?.[metricKey]?.label || metricKey;
}

function setLoading() {
    document.getElementById("analyticsSubtitle").textContent = "正在从真实接口加载分析数据...";
    document.getElementById("trendSubtitle").textContent = "正在加载趋势数据...";
    document.getElementById("pieSubtitle").textContent = "正在加载占比数据...";
    document.getElementById("heatmapSubtitle").textContent = "正在加载热力图...";
}

function setError(message) {
    const safe = esc(message);
    document.getElementById("analyticsSubtitle").innerHTML = safe;
    document.getElementById("metricsGrid").innerHTML = `<div class="glass-panel rounded-2xl p-6 glow-border text-sm text-red-300 lg:col-span-4">${safe}</div>`;
    document.getElementById("platformList").innerHTML = `<div class="text-sm text-red-300">${safe}</div>`;
    document.getElementById("heatmapRows").innerHTML = `<div class="text-sm text-red-300">${safe}</div>`;
    document.getElementById("contentRankList").innerHTML = `<div class="text-sm text-red-300">${safe}</div>`;
    document.getElementById("tagCloud").innerHTML = `<span class="text-sm text-red-300">${safe}</span>`;
    document.getElementById("tagPerformanceList").innerHTML = `<div class="text-sm text-red-300">${safe}</div>`;
    document.getElementById("platformPerformanceBody").innerHTML = `<tr><td colspan="6" class="py-6 text-center text-red-300">${safe}</td></tr>`;
}

function chartDefaults() {
    if (typeof Chart === "undefined") return;
    Chart.defaults.color = "#6b7280";
    Chart.defaults.borderColor = "rgba(139, 92, 246, 0.1)";
    Chart.defaults.font.family = "Inter";
}

function syncMeta() {
    const { page, dashboard } = state.data;
    const meta = state.data.config || state.data.meta || {};
    document.title = `Obsidian Publisher - ${page.title}`;
    document.getElementById("analyticsTitle").textContent = page.title;
    document.getElementById("analyticsSubtitle").textContent = `${page.subtitle} · 数据更新时间 ${page.updatedAt}`;

    entries(meta.periods).forEach(([key, item]) => {
        const button = document.querySelector(`.time-btn[data-period="${key}"]`);
        if (button) button.textContent = item.label;
    });

    entries(meta.metrics).forEach(([key, item]) => {
        const button = document.querySelector(`.trend-metric-btn[data-metric="${key}"]`);
        if (button) button.textContent = item.label;
    });

    const select = document.getElementById("contentRankMetricSelect");
    select.innerHTML = entries(meta.rankingMetrics).map(([key, item]) => `<option value="${esc(key)}">${esc(item.label)}</option>`).join("");
    state.rankingMetric = dashboard.topContent.defaultMetric || state.rankingMetric;
    select.value = state.rankingMetric;
}

function syncButtons() {
    document.querySelectorAll(".time-btn").forEach((button) => {
        const active = button.dataset.period === state.period;
        button.classList.toggle("active", active);
        button.classList.toggle("text-gray-500", !active);
    });

    document.querySelectorAll(".trend-metric-btn").forEach((button) => {
        const active = button.dataset.metric === state.metric;
        button.classList.toggle("active", active);
        button.classList.toggle("bg-accent-purple/20", active);
        button.classList.toggle("text-accent-purple", active);
        button.classList.toggle("border-accent-purple/30", active);
        button.classList.toggle("text-gray-500", !active);
    });
}

function trendMeta(direction) {
    if (direction === "down") return { classes: "text-red-400 bg-red-500/10", symbol: "↓" };
    if (direction === "neutral") return { classes: "text-yellow-400 bg-yellow-500/10", symbol: "—" };
    return { classes: "text-green-400 bg-green-500/10", symbol: "↑" };
}

function renderCards() {
    const cards = currentPeriodData()?.summaryCards || [];
    const container = document.getElementById("metricsGrid");
    if (!cards.length) {
        container.innerHTML = `<div class="glass-panel rounded-2xl p-6 glow-border text-sm text-gray-500 lg:col-span-4">当前时间维度下没有核心指标。</div>`;
        return;
    }

    container.innerHTML = cards.map((card) => {
        const trend = trendMeta(card.trend.direction);
        return `
            <div class="glass-panel rounded-2xl p-6 glow-border metric-card">
                <div class="flex justify-between items-start mb-4">
                    <span class="text-xs text-gray-500 uppercase tracking-wider">${esc(card.label)}</span>
                    <span class="text-xs flex items-center gap-1 px-2 py-1 rounded-full ${trend.classes}">
                        <span>${trend.symbol}</span>
                        <span>${esc(card.trend.value)}</span>
                    </span>
                </div>
                <div class="text-4xl font-bold text-white mb-2 font-mono">${esc(card.value)}</div>
                <div class="text-xs text-gray-600">${esc(card.detail)}</div>
            </div>
        `;
    }).join("");
}

function renderLegend() {
    document.getElementById("platformLegend").innerHTML = platformEntries().map(([key, meta]) => `
        <div class="flex items-center gap-2 cursor-pointer hover:opacity-80 transition-opacity" data-platform="${esc(key)}" style="opacity:${state.visiblePlatforms.has(key) ? "1" : "0.4"}">
            <div class="w-3 h-3 rounded-full" style="background-color:${platformColor(key)}"></div>
            <span class="text-xs text-gray-400">${esc(meta.name)}</span>
        </div>
    `).join("");
}

function chartValue(metric, value) {
    if (metric === "revenue") return `¥${compact(value)}`;
    if (metric === "publish") return integerCount(value);
    return compact(value);
}

function fallbackCanvas(id, message) {
    const canvas = document.getElementById(id);
    if (!canvas?.parentElement) return;
    canvas.parentElement.innerHTML = `<div class="h-full flex items-center justify-center text-sm text-gray-500">${esc(message)}</div>`;
}

function renderTrendChart() {
    if (typeof Chart === "undefined") {
        fallbackCanvas("trendChart", "Chart.js 未加载，已跳过趋势图渲染。");
        return;
    }

    const period = currentPeriodData();
    const canvas = document.getElementById("trendChart");
    if (!period || !canvas) return;

    const datasets = platformEntries().map(([key, meta]) => ({
        label: meta.name,
        data: currentSeries()[key] || [],
        borderColor: platformColor(key),
        backgroundColor: rgba(platformColor(key), 0.12),
        borderWidth: 2,
        tension: 0.4,
        pointBackgroundColor: platformColor(key),
        pointBorderColor: "#fff",
        pointBorderWidth: 2,
        pointRadius: 4,
        pointHoverRadius: 6,
        fill: false,
        hidden: !state.visiblePlatforms.has(key)
    }));

    if (state.trendChart) state.trendChart.destroy();
    state.trendChart = new Chart(canvas.getContext("2d"), {
        type: "line",
        data: { labels: period.trend.labels, datasets },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            interaction: { mode: "index", intersect: false },
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: "rgba(26, 26, 37, 0.9)",
                    titleColor: "#fff",
                    bodyColor: "#9ca3af",
                    borderColor: "rgba(139, 92, 246, 0.3)",
                    borderWidth: 1,
                    padding: 12,
                    callbacks: { label(context) { return `${context.dataset.label}: ${chartValue(state.metric, context.parsed.y)}`; } }
                }
            },
            scales: {
                x: { grid: { display: false }, ticks: { color: "#6b7280" } },
                y: { grid: { color: "rgba(139, 92, 246, 0.05)" }, ticks: { callback(value) { return chartValue(state.metric, value); } } }
            }
        }
    });
}

function distributionData() {
    const totals = platformEntries().map(([key, meta]) => ({ key, name: meta.name, color: platformColor(key), total: sum(currentSeries()[key]) }))
        .sort((left, right) => right.total - left.total);
    const total = totals.reduce((all, item) => all + item.total, 0);
    return totals.map((item) => ({ ...item, percentage: total ? (item.total / total) * 100 : 0 }));
}

function renderPieList(top, other) {
    let html = top.map((item) => `
        <div class="flex items-center justify-between p-2 rounded-lg hover:bg-dark-700/50 transition-colors cursor-pointer">
            <div class="flex items-center gap-2">
                <div class="w-3 h-3 rounded-full" style="background-color:${item.color}"></div>
                <span class="text-sm text-gray-300">${esc(item.name)}</span>
            </div>
            <span class="text-sm font-mono text-white">${item.percentage.toFixed(1)}%</span>
        </div>
    `).join("");

    if (other > 0) {
        html += `
            <div class="flex items-center justify-between p-2 rounded-lg hover:bg-dark-700/50 transition-colors cursor-pointer border-t border-dark-600">
                <div class="flex items-center gap-2">
                    <div class="w-3 h-3 rounded-full bg-gray-500"></div>
                    <span class="text-sm text-gray-400">其他平台</span>
                </div>
                <span class="text-sm font-mono text-gray-400">${other.toFixed(1)}%</span>
            </div>
        `;
    }

    document.getElementById("platformList").innerHTML = html || `<div class="text-sm text-gray-500">暂无占比数据</div>`;
}

function renderPieChart() {
    if (typeof Chart === "undefined") {
        fallbackCanvas("platformChart", "Chart.js 未加载，已跳过占比图渲染。");
        return;
    }

    const canvas = document.getElementById("platformChart");
    if (!canvas) return;

    const distribution = distributionData();
    const top = distribution.slice(0, 4);
    const other = distribution.slice(4).reduce((total, item) => total + item.percentage, 0);

    if (state.pieChart) state.pieChart.destroy();
    state.pieChart = new Chart(canvas.getContext("2d"), {
        type: "pie",
        data: {
            labels: [...top.map((item) => item.name), ...(other > 0 ? ["其他平台"] : [])],
            datasets: [{ data: [...top.map((item) => item.percentage), ...(other > 0 ? [other] : [])], backgroundColor: [...top.map((item) => item.color), ...(other > 0 ? ["#6b7280"] : [])], borderWidth: 0, hoverOffset: 4 }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    backgroundColor: "rgba(26, 26, 37, 0.9)",
                    titleColor: "#fff",
                    bodyColor: "#9ca3af",
                    borderColor: "rgba(139, 92, 246, 0.3)",
                    borderWidth: 1,
                    callbacks: { label(context) { return `${context.label}: ${context.parsed.toFixed(1)}%`; } }
                }
            }
        }
    });

    renderPieList(top, other);
}

function heatColor(value, max) {
    if (!max) return "rgba(139, 92, 246, 0.05)";
    const ratio = value / max;
    if (ratio < 0.2) return "rgba(139, 92, 246, 0.05)";
    if (ratio < 0.4) return "rgba(139, 92, 246, 0.2)";
    if (ratio < 0.6) return "rgba(139, 92, 246, 0.4)";
    if (ratio < 0.8) return "rgba(139, 92, 246, 0.6)";
    return "rgba(139, 92, 246, 0.9)";
}

function renderHeatmap() {
    const heatmap = state.data?.dashboard?.heatmap;
    if (!heatmap) return;
    const max = Math.max(...heatmap.rows.flatMap((row) => row.values || []));
    document.getElementById("heatmapSubtitle").textContent = heatmap.subtitle;
    document.getElementById("heatmapMonths").innerHTML = heatmap.months.map((month) => `<span class="text-xs text-gray-600 w-8 text-center">${esc(month)}</span>`).join("");
    document.getElementById("heatmapRows").innerHTML = heatmap.rows.map((row) => `
        <div class="flex items-center gap-1">
            <span class="text-xs text-gray-600 w-10 text-right mr-2">${esc(row.label)}</span>
            <div class="flex gap-1">
                ${(row.values || []).map((value, index) => {
                    const title = `${heatmap.months[Math.floor(index / 4)] || ""}第${(index % 4) + 1}周 · ${row.label}: ${value} 篇发布`;
                    return `<div class="heatmap-cell w-8 h-8 rounded-md cursor-pointer" style="background-color:${heatColor(value, max)}" title="${esc(title)}"></div>`;
                }).join("")}
            </div>
        </div>
    `).join("");
}

function renderTopContent() {
    const topContent = state.data?.dashboard?.topContent;
    const items = topContent?.itemsByMetric?.[state.rankingMetric] || [];
    const container = document.getElementById("contentRankList");
    if (!items.length) {
        container.innerHTML = `<div class="text-sm text-gray-500">当前排序方式下没有热门内容数据。</div>`;
        return;
    }

    container.innerHTML = items.map((item, index) => {
        return `
            <div class="group cursor-pointer">
                <div class="flex items-start gap-3 mb-2">
                    <span class="text-2xl font-bold text-accent-purple/50 group-hover:text-accent-purple transition-colors">${String(index + 1).padStart(2, "0")}</span>
                    <div class="flex-1">
                        <h4 class="text-sm text-gray-300 group-hover:text-white transition-colors line-clamp-2">${esc(item.title)}</h4>
                        <div class="flex items-center gap-3 mt-1 text-xs text-gray-600">
                            <span class="flex items-center gap-1">
                                ${STAT_ICON_MARKUP[item.primaryStat.icon] || STAT_ICON_MARKUP.eye}
                                ${esc(item.primaryStat.value)}
                            </span>
                            <span class="flex items-center gap-1">
                                ${STAT_ICON_MARKUP[item.secondaryStat.icon] || STAT_ICON_MARKUP.eye}
                                ${esc(item.secondaryStat.value)}
                            </span>
                        </div>
                    </div>
                </div>
                <div class="w-full bg-dark-700 rounded-full h-1">
                    <div class="bg-gradient-to-r from-accent-purple to-accent-cyan h-1 rounded-full" style="width:${Number(item.progress || 0)}%"></div>
                </div>
            </div>
        `;
    }).join("");
}

function renderPlatformTable() {
    const rows = currentPeriodData()?.platformPerformance || [];
    const body = document.getElementById("platformPerformanceBody");
    if (!rows.length) {
        body.innerHTML = `<tr><td colspan="6" class="py-6 text-center text-gray-500">当前时间维度下没有平台效能数据。</td></tr>`;
        return;
    }

    body.innerHTML = rows.map((row) => {
        const platformMeta = (state.data?.config || state.data?.meta)?.platforms?.[row.platform] || {};
        const trend = trendMeta(row.trend?.direction);
        return `
            <tr class="group hover:bg-dark-700/30 transition-colors">
                <td class="py-4">
                    <div class="flex items-center gap-3">
                        <div class="w-8 h-8 rounded-lg flex items-center justify-center text-sm font-semibold" style="background-color:${rgba(platformColor(row.platform), 0.16)};color:${platformColor(row.platform)}">
                            ${esc(platformMeta.badgeText || (platformMeta.name || row.platform).slice(0, 1))}
                        </div>
                        <span class="text-gray-300 font-medium">${esc(platformMeta.name || row.platform)}</span>
                    </div>
                </td>
                <td class="py-4 text-right font-mono text-gray-300">${esc(row.publishCount)}</td>
                <td class="py-4 text-right font-mono text-white">${esc(row.readCount)}</td>
                <td class="py-4 text-right font-mono text-accent-cyan">${esc(row.engagementRate)}</td>
                <td class="py-4 text-right font-mono text-green-400">${esc(row.fanGrowth)}</td>
                <td class="py-4 text-center">
                    <div class="inline-flex items-center gap-1 text-xs px-2 py-1 rounded-full ${trend.classes}">
                        <span>${trend.symbol}</span>
                        <span>${esc(row.trend?.value || "0%")}</span>
                    </div>
                </td>
            </tr>
        `;
    }).join("");
}

function renderTags() {
    const tags = state.data?.dashboard?.tags;
    if (!tags) return;
    document.getElementById("tagCloud").innerHTML = (tags.cloud || []).map((item, index) => {
        const toneKey = TAG_CLOUD_TONE_ORDER[index] || "muted";
        const tone = TAG_TONES[toneKey] || TAG_TONES.muted;
        return `<span class="px-3 py-1.5 rounded-full text-xs font-medium cursor-pointer transition-all ${tone.chip}">${esc(item.label)}</span>`;
    }).join("");

    document.getElementById("tagPerformanceList").innerHTML = (tags.performance || []).map((item, index) => {
        const toneKey = TAG_PERFORMANCE_TONE_ORDER[index] || "muted";
        const tone = TAG_TONES[toneKey] || TAG_TONES.muted;
        return `
            <div>
                <div class="flex justify-between text-xs mb-1">
                    <span class="text-gray-400">${esc(item.label)}</span>
                    <span class="${tone.value}">${esc(item.valueLabel)}</span>
                </div>
                <div class="w-full bg-dark-700 rounded-full h-1.5">
                    <div class="${tone.progress} h-1.5 rounded-full" style="width:${Number(item.percentage || 0)}%"></div>
                </div>
            </div>
        `;
    }).join("");
}

function renderTexts() {
    const period = currentPeriodData();
    if (!period) return;
    document.getElementById("trendSubtitle").textContent = period.trend.subtitle;
    document.getElementById("pieSubtitle").textContent = `${periodLabel(state.period)}${metricLabel(state.metric)}占比`;
}

function renderAll() {
    if (!state.data) return;
    syncButtons();
    renderCards();
    renderLegend();
    renderTrendChart();
    renderPieChart();
    renderHeatmap();
    renderTopContent();
    renderPlatformTable();
    renderTags();
    renderTexts();
}

function bindEvents() {
    if (state.bound) return;

    document.querySelectorAll(".time-btn").forEach((button) => {
        button.addEventListener("click", () => {
            if (!state.data) return;
            state.period = button.dataset.period;
            renderAll();
        });
    });

    document.querySelectorAll(".trend-metric-btn").forEach((button) => {
        button.addEventListener("click", () => {
            if (!state.data) return;
            state.metric = button.dataset.metric;
            renderAll();
        });
    });

    document.getElementById("platformLegend").addEventListener("click", (event) => {
        if (!state.data) return;
        const target = event.target.closest("[data-platform]");
        if (!target) return;
        const key = target.dataset.platform;
        if (state.visiblePlatforms.has(key)) state.visiblePlatforms.delete(key);
        else state.visiblePlatforms.add(key);
        renderLegend();
        renderTrendChart();
    });

    document.getElementById("contentRankMetricSelect").addEventListener("change", (event) => {
        if (!state.data) return;
        state.rankingMetric = event.target.value;
        renderTopContent();
    });

    state.bound = true;
}

async function loadDashboard() {
    setLoading();
    bindEvents();
    chartDefaults();

    try {
        const response = await fetch(DATA_ANALYSIS_API, { headers: { Accept: "application/json" } });
        if (!response.ok) throw new Error(`数据分析请求失败，状态码 ${response.status}`);

        const json = await response.json();
        // Handle both wrapped and direct response formats
        state.data = json.data || json;
        const analyticsConfig = state.data.config || state.data.meta || {};
        state.period = analyticsConfig.defaultPeriod || "day";
        state.metric = analyticsConfig.defaultMetric || "read";
        state.rankingMetric = state.data.dashboard.topContent.defaultMetric || "read";
        state.visiblePlatforms = new Set(platformEntries().map(([key]) => key));

        syncMeta();
        renderAll();
    } catch (error) {
        console.error(error);
        setError(`数据分析接口加载失败：${error.message}`);
    }
}

document.addEventListener("DOMContentLoaded", loadDashboard);
