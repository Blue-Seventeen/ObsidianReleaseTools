const OVERVIEW_API_URL = '/api/mock/overview/page-data';

const METRIC_ACCENT_STYLES = {
    purple: {
        iconBg: 'bg-accent-purple/10',
        iconText: 'text-accent-purple',
    },
    cyan: {
        iconBg: 'bg-accent-cyan/10',
        iconText: 'text-accent-cyan',
    },
    orange: {
        iconBg: 'bg-orange-500/10',
        iconText: 'text-orange-400',
    },
    green: {
        iconBg: 'bg-green-500/10',
        iconText: 'text-green-400',
    },
};

const PLATFORM_ACCENT_STYLES = {
    green: {
        iconBg: 'bg-green-600/20',
        iconText: 'text-green-500',
    },
    blue: {
        iconBg: 'bg-blue-600/20',
        iconText: 'text-blue-500',
    },
    red: {
        iconBg: 'bg-red-600/20',
        iconText: 'text-red-500',
    },
    gray: {
        iconBg: 'bg-gray-600/20',
        iconText: 'text-gray-400',
    },
    'red-dark': {
        iconBg: 'bg-red-900/30',
        iconText: 'text-red-400',
    },
    emerald: {
        iconBg: 'bg-green-500/20',
        iconText: 'text-green-400',
    },
    rose: {
        iconBg: 'bg-red-500/20',
        iconText: 'text-red-500',
    },
    amber: {
        iconBg: 'bg-yellow-500/20',
        iconText: 'text-yellow-500',
    },
};

const STATUS_STYLES = {
    success: {
        dot: 'bg-green-500',
        text: 'text-green-400',
        border: 'border-dark-600 hover:border-green-500/50',
        progress: 'from-green-500 to-green-400',
        hoverText: 'text-green-400',
    },
    warning: {
        dot: 'bg-yellow-500',
        text: 'text-yellow-400',
        border: 'border-dark-600 hover:border-yellow-500/50',
        progress: 'from-yellow-500 to-orange-500',
        hoverText: 'text-yellow-400',
    },
    danger: {
        dot: 'bg-red-500',
        text: 'text-red-400',
        border: 'border-red-500/30 hover:border-red-500/60',
        progress: 'from-red-600 to-red-500',
        hoverText: 'text-red-400',
    },
    muted: {
        dot: 'bg-gray-500',
        text: 'text-gray-400',
        border: 'border-dark-600 hover:border-gray-500/50',
        progress: 'from-gray-600 to-gray-500',
        hoverText: 'text-accent-purple',
    },
};

const TREND_STYLES = {
    up: {
        text: 'text-green-400',
        icon: 'trendUp',
    },
    online: {
        text: 'text-accent-cyan',
        icon: 'pulseDot',
    },
    queue: {
        text: 'text-orange-400',
        icon: 'none',
    },
    success: {
        text: 'text-green-400',
        icon: 'none',
    },
};

const ACTIVITY_STYLES = {
    success: 'bg-green-500',
    info: 'bg-accent-cyan',
    warning: 'bg-yellow-500',
    primary: 'bg-accent-purple',
    danger: 'bg-red-500',
};

const OVERVIEW_METRIC_LINKS = {
    published: '/analytics',
    platforms: '/accounts',
    tasks: '/messages?filter=auth',
    successRate: '/tasks',
};

const MESSAGE_CENTER_API = '/api/messages/page-data';
const MESSAGE_CENTER_ACTION_API = '/api/messages';

const ICONS = {
    document: `
        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
        </svg>
    `,
    share: `
        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M8.684 13.342A3 3 0 119 12c0 .482-.114.938-.316 1.342zm0 0l6.632 3.316m-6.632-6l6.632-3.316m0 0a3 3 0 105.367-2.684 3 3 0 00-5.367 2.684zm0 9.316a3 3 0 105.368 2.684 3 3 0 00-5.368-2.684z"></path>
        </svg>
    `,
    clock: `
        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path>
        </svg>
    `,
    success: `
        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>
        </svg>
    `,
    wechat: `
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"
                d="M8 17l-3 2 .8-3A6.5 6.5 0 015 4.5 7 7 0 0112 11a7.3 7.3 0 01-.2 1.8M14.5 20A5.5 5.5 0 1020 14.5 5.5 5.5 0 0014.5 20zm-7-11h.01M11 9h.01M14.5 14.5h.01M17.5 14.5h.01"></path>
        </svg>
    `,
    zhihu: `
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"
                d="M5 6h8M5 10h7M5 14h8m2-8h4v10h-4M8 4c-.5 2.4-1.7 4.8-3 6"></path>
        </svg>
    `,
    csdn: `
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"
                d="M8 8l-4 4 4 4M16 8l4 4-4 4M13 5l-2 14"></path>
        </svg>
    `,
    juejin: `
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"
                d="M12 3l7 5-7 5-7-5 7-5zm0 10l7 5-7 3-7-3 7-5z"></path>
        </svg>
    `,
    jianshu: `
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"
                d="M4 7h16M7 4h10a2 2 0 012 2v12a2 2 0 01-2 2H7a2 2 0 01-2-2V6a2 2 0 012-2zm3 7h4m-4 4h6"></path>
        </svg>
    `,
    segmentfault: `
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"
                d="M5 7h10M5 12h14M5 17h8"></path>
        </svg>
    `,
    xiaohongshu: `
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"
                d="M12 21s-6.5-4.35-8.5-8A5 5 0 0112 7a5 5 0 018.5 6c-2 3.65-8.5 8-8.5 8z"></path>
        </svg>
    `,
    weibo: `
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"
                d="M9 19c-3.314 0-6-1.79-6-4s2.686-4 6-4 6 1.79 6 4-2.686 4-6 4zm8.5-6.5a4.5 4.5 0 00-4.5-4.5m6.5 1a6.5 6.5 0 00-6.5-6.5"></path>
        </svg>
    `,
    trendUp: `
        <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6"></path>
        </svg>
    `,
    list: `
        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M4 6h16M4 10h16M4 14h16M4 18h16"></path>
        </svg>
    `,
    error: `
        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
        </svg>
    `,
    quota: `
        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
        </svg>
    `,
    plugin: `
        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4"></path>
        </svg>
    `,
    conflict: `
        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4"></path>
        </svg>
    `,
    refresh: `
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
        </svg>
    `,
    close: `
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M6 18L18 6M6 6l12 12"></path>
        </svg>
    `,
    check: `
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>
        </svg>
    `,
    qr: `
        <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                d="M12 4v1m6 11h2m-6 0h-2v4m0-11v3m0 0h.01M12 12h4.01M16 20h4M4 12h4m12 0h.01M5 8h2a1 1 0 001-1V5a1 1 0 00-1-1H5a1 1 0 00-1 1v2a1 1 0 001 1zm12 0h2a1 1 0 001-1V5a1 1 0 00-1-1h-2a1 1 0 00-1 1v2a1 1 0 001 1zM5 20h2a1 1 0 001-1v-2a1 1 0 00-1-1H5a1 1 0 00-1 1v2a1 1 0 001 1z"></path>
        </svg>
    `,
};

function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, (char) => ({
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#39;',
    }[char]));
}

function escapeAttr(value) {
    return escapeHtml(value).replace(/`/g, '&#96;');
}

function cloneData(value) {
    return JSON.parse(JSON.stringify(value));
}

function getMessageToneIconContainerClasses(tone) {
    const classes = {
        purple: 'bg-accent-purple/20 text-accent-purple',
        cyan: 'bg-accent-cyan/20 text-accent-cyan',
        green: 'bg-accent-green/20 text-accent-green',
        red: 'bg-accent-red/20 text-accent-red',
        yellow: 'bg-accent-yellow/20 text-accent-yellow',
        orange: 'bg-accent-orange/20 text-accent-orange',
        pink: 'bg-accent-pink/20 text-accent-pink',
        blue: 'bg-blue-500/20 text-blue-400',
        blueLight: 'bg-blue-400/20 text-blue-400',
    };

    return classes[tone] || 'bg-dark-700 text-gray-300';
}

function getMessageToneTextClasses(tone) {
    const classes = {
        purple: 'text-accent-purple',
        cyan: 'text-accent-cyan',
        green: 'text-accent-green',
        red: 'text-accent-red',
        yellow: 'text-accent-yellow',
        orange: 'text-accent-orange',
        pink: 'text-accent-pink',
        blue: 'text-blue-400',
        blueLight: 'text-blue-400',
    };

    return classes[tone] || 'text-gray-400';
}

function getMessageToneDotClasses(tone) {
    const classes = {
        purple: 'bg-accent-purple',
        cyan: 'bg-accent-cyan',
        green: 'bg-accent-green',
        red: 'bg-accent-red',
        yellow: 'bg-accent-yellow',
        orange: 'bg-accent-orange',
        pink: 'bg-accent-pink',
        blue: 'bg-blue-500',
        blueLight: 'bg-blue-400',
    };

    return classes[tone] || 'bg-gray-500';
}

function getMessageToneBadgeClasses(tone) {
    const classes = {
        purple: 'bg-accent-purple/20 text-accent-purple border-accent-purple/30',
        cyan: 'bg-accent-cyan/20 text-accent-cyan border-accent-cyan/30',
        green: 'bg-accent-green/20 text-accent-green border-accent-green/30',
        red: 'bg-accent-red/20 text-accent-red border-accent-red/30',
        yellow: 'bg-accent-yellow/20 text-accent-yellow border-accent-yellow/30',
        orange: 'bg-accent-orange/20 text-accent-orange border-accent-orange/30',
        pink: 'bg-accent-pink/20 text-accent-pink border-accent-pink/30',
        blue: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
        blueLight: 'bg-blue-400/20 text-blue-400 border-blue-400/30',
    };

    return classes[tone] || 'bg-dark-700 text-gray-400 border-dark-600';
}

class GlobalOverviewPage {
    constructor(root) {
        this.root = root;
        this.refreshTimer = null;
        this.cleanupActivityScroll = null;
        this.messageCenterData = null;
        this.activeActivityMessageId = null;
        this.modalMount = this.ensureMessageModalMount();
        this.handleRootClick = this.handleRootClick.bind(this);
        this.handleModalClick = this.handleModalClick.bind(this);
    }

    async init() {
        if (!this.root) {
            return;
        }

        if (!this.root.dataset.activityDetailBound) {
            this.root.addEventListener('click', this.handleRootClick);
            this.root.dataset.activityDetailBound = 'true';
        }

        if (this.modalMount && !this.modalMount.dataset.activityDetailBound) {
            this.modalMount.addEventListener('click', this.handleModalClick);
            this.modalMount.dataset.activityDetailBound = 'true';
        }

        try {
            const payload = await this.fetchOverview();
            this.render(payload);
            this.scheduleRefresh(payload.meta);
        } catch (error) {
            console.error('Failed to load global overview payload:', error);
            this.renderError();
        }
    }

    async fetchOverview() {
        const response = await fetch(OVERVIEW_API_URL, {
            headers: {
                Accept: 'application/json',
            },
        });

        if (!response.ok) {
            throw new Error(`Request failed with status ${response.status}`);
        }

        const json = await response.json();
        // Handle both wrapped and direct response formats
        return json.data || json;
    }

    async fetchMessageCenterData(force = false) {
        if (this.messageCenterData && !force) {
            return this.messageCenterData;
        }

        const response = await fetch(MESSAGE_CENTER_API, {
            headers: {
                Accept: 'application/json',
            },
        });

        if (!response.ok) {
            throw new Error(`Message center request failed with status ${response.status}`);
        }

        const json = await response.json();
        // Handle both wrapped and direct response formats
        this.messageCenterData = json.data || json;
        return this.messageCenterData;
    }

    async postMessageAction(url, payload = {}) {
        const response = await fetch(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                Accept: 'application/json',
            },
            body: JSON.stringify(payload),
        });

        if (!response.ok) {
            throw new Error(`Message action failed with status ${response.status}`);
        }

        return response.json();
    }

    ensureMessageModalMount() {
        let mount = document.getElementById('overview-activity-message-modal');
        if (mount) {
            return mount;
        }

        mount = document.createElement('div');
        mount.id = 'overview-activity-message-modal';
        document.body.appendChild(mount);
        return mount;
    }

    scheduleRefresh(meta = {}) {
        if (this.refreshTimer) {
            clearInterval(this.refreshTimer);
        }

        const interval = Number(meta.refreshIntervalMs);
        if (!Number.isFinite(interval) || interval <= 0) {
            return;
        }

        this.refreshTimer = setInterval(async () => {
            try {
                const payload = await this.fetchOverview();
                this.render(payload);
            } catch (error) {
                console.error('Failed to refresh global overview payload:', error);
            }
        }, interval);
    }

    render(payload) {
        if (this.cleanupActivityScroll) {
            this.cleanupActivityScroll();
            this.cleanupActivityScroll = null;
        }

        const page = payload.page || {};
        const metrics = Array.isArray(payload.metrics) ? payload.metrics : [];
        const platformSection = payload.platformSection || {};
        const activitySection = payload.activitySection || {};
        const systemStatus = page.systemStatus || {};
        const uptime = activitySection.systemUptime || {};
        const systemTone = STATUS_STYLES[systemStatus.tone] || STATUS_STYLES.success;

        document.title = `Obsidian Publisher - ${page.title || '全局概览'}`;

        this.root.innerHTML = `
            <header class="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between mb-8">
                <div>
                    <h1 class="text-3xl font-bold text-white mb-1">${escapeHtml(page.title || '')}</h1>
                    <p class="text-gray-500 text-sm">${escapeHtml(page.description || '')}</p>
                </div>
                <div class="flex items-center gap-4">
                    <div class="glass-panel rounded-lg px-4 py-2 flex items-center gap-3">
                        <div class="w-2 h-2 rounded-full status-dot animate-pulse ${systemTone.dot}"></div>
                        <span class="text-sm font-medium text-gray-300">${escapeHtml(systemStatus.label || '')}</span>
                        <span class="text-xs text-gray-600 font-mono">${escapeHtml(systemStatus.version || '')}</span>
                    </div>
                </div>
            </header>

            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8" id="metrics-cards">
                ${metrics.map((metric) => this.buildMetricCard(metric)).join('')}
            </div>

            <div class="grid grid-cols-1 lg:grid-cols-3 gap-6 items-stretch flex-1 min-h-0">
                <div class="lg:col-span-2 glass-panel rounded-2xl p-6 flex flex-col h-full">
                    <div class="flex justify-between items-center mb-6 flex-shrink-0">
                        <h2 class="text-lg font-semibold text-white flex items-center gap-2">
                            <span class="w-2 h-2 bg-accent-purple rounded-full"></span>
                            ${escapeHtml(platformSection.title || '')}
                        </h2>
                        <a href="/accounts" class="text-xs text-accent-purple hover:text-accent-cyan transition-colors">${escapeHtml(platformSection.actionText || '')}</a>
                    </div>
                    <div class="grid grid-cols-1 md:grid-cols-2 gap-4 h-[420px] overflow-y-auto nav-scroll pr-2">
                        ${(platformSection.items || []).map((item) => this.buildPlatformCard(item)).join('')}
                    </div>
                </div>

                <div
                    class="glass-panel rounded-2xl p-6 flex flex-col recent-activity-panel"
                    data-activity-panel>
                    <div class="flex justify-between items-center mb-6 flex-shrink-0">
                        <h2 class="text-lg font-semibold text-white flex items-center gap-2">
                            <span class="w-2 h-2 bg-accent-cyan rounded-full animate-pulse"></span>
                            ${escapeHtml(activitySection.title || '')}
                        </h2>
                        <a href="/messages" class="text-xs text-gray-500 hover:text-white transition-colors">${escapeHtml(activitySection.actionText || '')}</a>
                    </div>

                    <div
                        class="space-y-4 flex-1 min-h-0 overflow-y-auto nav-scroll pr-1 recent-activity-list"
                        data-activity-list>
                        ${(activitySection.items || []).map((item) => this.buildActivityItem(item)).join('')}
                    </div>

                    <div class="mt-auto pt-4 border-t border-dark-600 flex-shrink-0">
                        <div class="flex items-center justify-between text-xs">
                            <span class="text-gray-500">${escapeHtml(uptime.label || '')}</span>
                            <span class="text-accent-cyan font-mono">${escapeHtml(uptime.value || '')}</span>
                        </div>
                    </div>
                </div>
            </div>
        `;

        this.animateMetricValues();
        this.updateSidebarBadge(payload.sidebar || {});
        this.setupRecentActivityScroll();
    }

    buildMetricCard(metric) {
        const accent = METRIC_ACCENT_STYLES[metric.accent] || METRIC_ACCENT_STYLES.purple;
        const trend = metric.trend || {};
        const trendStyle = TREND_STYLES[trend.type] || TREND_STYLES.up;
        const decimals = this.countDecimals(metric.value);
        const href = OVERVIEW_METRIC_LINKS[metric.id] || '/';
        const trendIcon = trendStyle.icon === 'pulseDot'
            ? '<span class="w-2 h-2 bg-accent-cyan rounded-full animate-pulse"></span>'
            : trendStyle.icon === 'trendUp'
                ? ICONS.trendUp
                : '';

        return `
            <a href="${escapeHtml(href)}" class="glass-panel rounded-2xl p-6 glow-border group cursor-pointer metric-card block">
                <div class="flex justify-between items-start mb-4">
                    <div class="w-12 h-12 rounded-xl ${accent.iconBg} flex items-center justify-center ${accent.iconText} group-hover:scale-110 transition-transform">
                        ${ICONS[metric.icon] || ICONS.document}
                    </div>
                    <span class="text-xs text-gray-500 bg-dark-700 px-2 py-1 rounded">${escapeHtml(metric.tag || '')}</span>
                </div>
                <div
                    class="text-3xl font-bold text-white mb-1 metric-value"
                    data-metric-target="${escapeHtml(metric.value)}"
                    data-metric-suffix="${escapeHtml(metric.suffix || '')}"
                    data-metric-decimals="${decimals}">
                    ${this.formatMetricValue(0, decimals, metric.suffix || '')}
                </div>
                <div class="text-sm text-gray-500 mb-2">${escapeHtml(metric.label || '')}</div>
                <div class="flex items-center gap-2 text-xs metric-trend ${trendStyle.text}">
                    ${trendIcon}
                    <span class="trend-text">${escapeHtml(trend.label || '')}</span>
                </div>
            </a>
        `;
    }

    buildPlatformCard(item) {
        const accent = PLATFORM_ACCENT_STYLES[item.accent] || PLATFORM_ACCENT_STYLES.gray;
        const status = STATUS_STYLES[item.statusTone] || STATUS_STYLES.success;
        const progress = Number(item.progress) || 0;
        const href = `/accounts?platform=${encodeURIComponent(item.id || '')}`;
        const hoverText = item.hoverText
            ? `
                <div class="mt-3 text-xs ${status.hoverText} opacity-0 group-hover:opacity-100 transition-opacity">
                    ${escapeHtml(item.hoverText)}
                </div>
            `
            : '';

        return `
            <a href="${escapeHtml(href)}" class="bg-dark-700/50 rounded-xl p-4 border ${status.border} transition-all group cursor-pointer block">
                <div class="flex items-center justify-between mb-3">
                    <div class="flex items-center gap-3">
                        <div class="w-10 h-10 rounded-lg ${accent.iconBg} flex items-center justify-center ${accent.iconText} platform-icon">
                            ${ICONS[item.icon] || ICONS.share}
                        </div>
                        <div>
                            <div class="text-sm font-medium text-white">${escapeHtml(item.name || '')}</div>
                            <div class="text-xs text-gray-500">${escapeHtml(item.accountSummary || '')}</div>
                        </div>
                    </div>
                    <div class="flex items-center gap-2">
                        <span class="w-2 h-2 rounded-full status-dot ${status.dot} ${item.statusTone === 'danger' ? 'animate-pulse' : ''}"></span>
                        <span class="text-xs ${status.text}">${escapeHtml(item.statusLabel || '')}</span>
                    </div>
                </div>
                <div class="flex justify-between text-xs text-gray-500 mb-2">
                    <span>在线账号</span>
                    <span class="text-white font-mono">${escapeHtml(`${item.onlineAccounts || 0}/${item.totalAccounts || 0}`)}</span>
                </div>
                <div class="w-full bg-dark-600 rounded-full h-1.5">
                    <div class="bg-gradient-to-r ${status.progress} h-1.5 rounded-full" style="width: ${progress}%"></div>
                </div>
                ${hoverText}
            </a>
        `;
    }

    buildActivityItem(item) {
        const toneClass = ACTIVITY_STYLES[item.type] || ACTIVITY_STYLES.info;
        const wrapperTag = item.messageId ? 'button' : 'div';
        const wrapperAttrs = item.messageId
            ? `type="button" data-activity-message-id="${escapeAttr(item.messageId)}" class="w-full text-left flex gap-3 items-start group cursor-pointer"`
            : 'class="flex gap-3 items-start group cursor-pointer"';

        return `
            <${wrapperTag} ${wrapperAttrs}>
                <div class="w-2 h-2 rounded-full mt-2 status-dot ${toneClass}"></div>
                <div class="flex-1">
                    <div class="text-sm text-gray-300 group-hover:text-white transition-colors">${escapeHtml(item.message || '')}</div>
                    <div class="text-xs text-gray-600 mt-1">${escapeHtml(item.timeAgo || '')}</div>
                </div>
            </${wrapperTag}>
        `;
    }

    animateMetricValues() {
        const valueElements = this.root.querySelectorAll('[data-metric-target]');
        valueElements.forEach((element, index) => {
            const target = Number(element.dataset.metricTarget || 0);
            const decimals = Number(element.dataset.metricDecimals || 0);
            const suffix = element.dataset.metricSuffix || '';

            window.setTimeout(() => {
                this.animateValue(element, 0, target, 1200, decimals, suffix);
            }, index * 120);
        });
    }

    animateValue(element, start, end, duration, decimals, suffix) {
        const startTime = performance.now();

        const tick = (currentTime) => {
            const progress = Math.min((currentTime - startTime) / duration, 1);
            const currentValue = start + ((end - start) * progress);
            element.textContent = this.formatMetricValue(currentValue, decimals, suffix, progress < 1);

            if (progress < 1) {
                window.requestAnimationFrame(tick);
            }
        };

        window.requestAnimationFrame(tick);
    }

    formatMetricValue(value, decimals, suffix, floorWhenAnimating = false) {
        const numericValue = floorWhenAnimating && decimals === 0
            ? Math.floor(value)
            : Number(value).toFixed(decimals);

        return `${numericValue}${suffix}`;
    }

    countDecimals(value) {
        const numericValue = Number(value);
        if (!Number.isFinite(numericValue)) {
            return 0;
        }

        return Number.isInteger(numericValue) ? 0 : 1;
    }

    updateSidebarBadge(sidebar = {}) {
        const count = Number(sidebar.unreadMessageCount) || 0;
        const badge = document.querySelector('[data-sidebar-message-count]');
        const dot = document.querySelector('[data-sidebar-message-dot]');

        if (badge) {
            badge.textContent = count > 99 ? '99+' : String(count);
            badge.classList.toggle('hidden', count <= 0);
        }

        if (dot) {
            dot.classList.toggle('hidden', count <= 0);
        }
    }

    setupRecentActivityScroll() {
        const panel = this.root.querySelector('[data-activity-panel]');
        const list = this.root.querySelector('[data-activity-list]');

        if (!panel || !list) {
            return;
        }

        const handleWheel = (event) => {
            if (list.scrollHeight <= list.clientHeight) {
                return;
            }

            const delta = Math.abs(event.deltaY) >= Math.abs(event.deltaX)
                ? event.deltaY
                : event.deltaX;

            if (delta === 0) {
                return;
            }

            event.preventDefault();
            list.scrollTop += delta;
        };

        panel.addEventListener('wheel', handleWheel, { passive: false });
        this.cleanupActivityScroll = () => {
            panel.removeEventListener('wheel', handleWheel);
        };
    }

    handleRootClick(event) {
        const activityButton = event.target.closest('[data-activity-message-id]');
        if (!activityButton) {
            return;
        }

        event.preventDefault();
        this.openActivityMessage(activityButton.dataset.activityMessageId);
    }

    async handleModalClick(event) {
        const actionTarget = event.target.closest('[data-message-modal-action]');
        if (!actionTarget) {
            return;
        }

        const action = actionTarget.dataset.messageModalAction;

        if (action === 'close') {
            this.closeActivityMessageModal();
            return;
        }

        const message = this.getActiveActivityMessage();
        if (!message) {
            this.closeActivityMessageModal();
            return;
        }

        if (action === 'view-original') {
            const hint = this.messageCenterData?.interactionText?.viewOriginalHint || '当前仅展示伪后端消息详情。';
            window.alert(hint);
            return;
        }

        if (action === 'dismiss') {
            await this.postMessageAction(`${MESSAGE_CENTER_ACTION_API}/${encodeURIComponent(message.id)}/dismiss`);
            message.unread = false;
            this.closeActivityMessageModal();
            return;
        }

        if (action === 'retry') {
            const response = await this.postMessageAction(`${MESSAGE_CENTER_ACTION_API}/${encodeURIComponent(message.id)}/retry`);
            if (message.unread && this.messageCenterData?.page?.unreadCount) {
                this.messageCenterData.page.unreadCount = Math.max(0, Number(this.messageCenterData.page.unreadCount) - 1);
            }
            message.unread = false;
            message.statusBadge = cloneData(response.statusBadge || message.statusBadge);
            if (message.detail) {
                message.detail.statusBadge = cloneData(response.statusBadge || message.detail.statusBadge);
            }
            message.highlightText = response.highlightText || message.highlightText;
            message.highlightTone = response.highlightTone || message.highlightTone;
            message.timeText = response.timeText || message.timeText;
            this.renderActivityMessageModal(message);
            return;
        }

        if (action === 'refresh-qr' && message.detail?.qrSection) {
            const response = await this.postMessageAction(`${MESSAGE_CENTER_ACTION_API}/${encodeURIComponent(message.id)}/refresh-qr`);
            message.detail.qrSection.expireText = response.expireText || message.detail.qrSection.expireText;
            this.renderActivityMessageModal(message);
        }
    }

    async openActivityMessage(messageId) {
        if (!messageId) {
            return;
        }

        try {
            await this.fetchMessageCenterData();
            const message = this.messageCenterData?.messages?.find((item) => item.id === messageId);
            if (!message) {
                throw new Error('未找到对应的消息详情');
            }

            this.activeActivityMessageId = messageId;
            this.renderActivityMessageModal(message);
        } catch (error) {
            console.error('Failed to open activity detail modal:', error);
            window.alert(error.message || '消息详情加载失败');
        }
    }

    closeActivityMessageModal() {
        this.activeActivityMessageId = null;
        if (this.modalMount) {
            this.modalMount.innerHTML = '';
        }
        document.body.style.overflow = '';
    }

    getActiveActivityMessage() {
        if (!this.activeActivityMessageId || !this.messageCenterData?.messages) {
            return null;
        }

        return this.messageCenterData.messages.find((item) => item.id === this.activeActivityMessageId) || null;
    }

    renderActivityMessageModal(message) {
        if (!this.modalMount || !message) {
            return;
        }

        const detail = message.detail || {};
        document.body.style.overflow = 'hidden';
        this.modalMount.innerHTML = `
            <div class="fixed inset-0 bg-black/50 backdrop-blur-sm z-40" data-message-modal-action="close"></div>
            <div class="fixed inset-y-0 right-0 w-[520px] max-w-full bg-dark-800 border-l border-dark-600 z-50 overflow-y-auto shadow-2xl shadow-black/40">
                <div class="p-6">
                    <div class="flex justify-between items-center mb-6">
                        <div class="flex items-center gap-3">
                            <h3 class="text-xl font-bold text-white">消息详情</h3>
                            ${this.renderMessageStatusBadge(detail.statusBadge)}
                        </div>
                        <button type="button" data-message-modal-action="close" class="p-2 rounded-lg hover:bg-accent-red/20 text-gray-400 hover:text-accent-red transition-all">
                            ${ICONS.close}
                        </button>
                    </div>

                    <div class="mb-6">
                        <div class="w-12 h-12 rounded-xl ${getMessageToneIconContainerClasses(detail.headerTone || message.tone)} flex items-center justify-center ${getMessageToneTextClasses(detail.headerTone || message.tone)} mb-4">
                            ${ICONS[detail.headerIcon || message.icon] || ICONS.list}
                        </div>
                        <h4 class="text-lg font-medium text-white mb-2">${escapeHtml(detail.title || message.title)}</h4>
                        <div class="flex items-center gap-3 text-sm text-gray-400 flex-wrap">
                            ${detail.platform ? `<span class="flex items-center gap-1"><div class="w-1.5 h-1.5 rounded-full ${getMessageToneDotClasses(detail.platform.tone)}"></div>${escapeHtml(detail.platform.label)}</span>` : ''}
                            <span>·</span>
                            <span>${escapeHtml(detail.occurredAt || message.timeText || '')}</span>
                            <span>·</span>
                            <span class="font-mono text-xs">${escapeHtml(detail.messageCode || message.id)}</span>
                        </div>
                    </div>

                    ${this.renderMessageQrSection(detail.qrSection)}
                    ${this.renderMessageFlowSection(detail.flowTitle, detail.flowSteps)}
                    ${this.renderMessageErrorSection(detail.errorSection)}

                    <div class="flex gap-3">
                        <button type="button" data-message-modal-action="retry" class="flex-1 py-2.5 rounded-lg bg-accent-cyan/20 text-accent-cyan hover:bg-accent-cyan/30 transition-all text-sm font-medium flex items-center justify-center gap-2">
                            ${ICONS.refresh}
                            ${escapeHtml(detail.actions?.primaryLabel || '重试任务')}
                        </button>
                        <button type="button" data-message-modal-action="view-original" class="flex-1 py-2.5 rounded-lg bg-dark-700 text-gray-300 hover:bg-dark-600 transition-all text-sm font-medium">
                            ${escapeHtml(detail.actions?.secondaryLabel || '查看原文')}
                        </button>
                        <button type="button" data-message-modal-action="dismiss" class="px-4 py-2.5 rounded-lg border border-dark-600 text-gray-400 hover:text-white hover:border-gray-500 transition-all text-sm">
                            ${escapeHtml(detail.actions?.tertiaryLabel || '忽略')}
                        </button>
                    </div>
                </div>
            </div>
        `;
    }

    renderMessageStatusBadge(badge) {
        if (!badge?.label) {
            return '';
        }

        return `<span class="px-2 py-0.5 rounded text-[10px] border ${getMessageToneBadgeClasses(badge.tone)}">${escapeHtml(badge.label)}</span>`;
    }

    renderMessageQrSection(qrSection) {
        if (!qrSection) {
            return '';
        }

        return `
            <div class="mb-6 p-6 bg-dark-700/30 rounded-xl border border-dark-600">
                <h5 class="text-sm font-medium text-gray-400 mb-4 uppercase tracking-wider">${escapeHtml(qrSection.title)}</h5>
                <div class="flex flex-col items-center">
                    <div class="mb-4 relative">
                        <div class="w-48 h-48 bg-gradient-to-br from-gray-100 to-gray-200 rounded-lg flex items-center justify-center relative overflow-hidden">
                            <div class="absolute inset-0 grid grid-cols-6 grid-rows-6 gap-1 p-4">
                                <div class="col-span-2 row-span-2 bg-dark-800 rounded"></div>
                                <div class="col-span-1 row-span-1 bg-dark-800 rounded col-start-4"></div>
                                <div class="col-span-1 row-span-2 bg-dark-800 rounded col-start-6"></div>
                                <div class="col-span-2 row-span-1 bg-dark-800 rounded row-start-3"></div>
                                <div class="col-span-1 row-span-2 bg-dark-800 rounded col-start-3 row-start-4"></div>
                                <div class="col-span-2 row-span-2 bg-dark-800 rounded col-start-5 row-start-5"></div>
                                <div class="col-span-1 row-span-1 bg-dark-800 rounded col-start-1 row-start-5"></div>
                                <div class="col-span-1 row-span-1 bg-dark-800 rounded col-start-2 row-start-6"></div>
                            </div>
                            <div class="absolute inset-0 flex items-center justify-center text-white">
                                <div class="w-12 h-12 bg-green-500 rounded-xl flex items-center justify-center shadow-lg">
                                    ${ICONS[qrSection.provider === 'wechat' ? 'wechat' : 'qr'] || ICONS.qr}
                                </div>
                            </div>
                        </div>
                        <div class="absolute -bottom-2 -right-2 w-6 h-6 bg-accent-cyan rounded-full animate-pulse"></div>
                    </div>
                    <p class="text-sm text-gray-400 text-center mb-2">${escapeHtml(qrSection.instruction)}</p>
                    <p class="text-xs text-gray-500 text-center">${escapeHtml(qrSection.expireText)}</p>
                    <button type="button" data-message-modal-action="refresh-qr" class="mt-4 px-4 py-2 rounded-lg bg-accent-cyan/20 text-accent-cyan hover:bg-accent-cyan/30 transition-all text-sm flex items-center gap-2">
                        ${ICONS.refresh}
                        ${escapeHtml(qrSection.refreshLabel)}
                    </button>
                </div>
            </div>
        `;
    }

    renderMessageFlowSection(title, steps) {
        if (!steps || steps.length === 0) {
            return '';
        }

        return `
            <div class="mb-6">
                <h5 class="text-sm font-medium text-gray-400 mb-4 uppercase tracking-wider">${escapeHtml(title || '流程追踪')}</h5>
                <div class="space-y-0">
                    ${steps.map((step, index) => this.renderMessageFlowStep(step, index, steps.length)).join('')}
                </div>
            </div>
        `;
    }

    renderMessageFlowStep(step, index, total) {
        const titleClass = step.state === 'active'
            ? 'text-accent-cyan'
            : step.state === 'waiting'
                ? 'text-gray-500'
                : step.state === 'failed'
                    ? 'text-accent-red'
                    : 'text-white';
        const descClass = step.state === 'waiting' ? 'text-gray-600' : 'text-gray-400';
        const timeClass = step.state === 'active'
            ? 'text-accent-cyan'
            : step.state === 'failed'
                ? 'text-accent-red'
                : step.state === 'completed'
                    ? 'text-accent-green'
                    : 'text-gray-500';
        const iconHtml = step.state === 'completed'
            ? ICONS.check
            : step.state === 'active'
                ? '<div class="w-2 h-2 rounded-full bg-white animate-pulse"></div>'
                : step.state === 'failed'
                    ? ICONS.close
                    : '<div class="w-2 h-2 rounded-full bg-gray-600"></div>';

        return `
            <div class="flex gap-4 ${index === total - 1 ? '' : 'pb-6'}">
                <div class="w-8 h-8 rounded-full border-2 border-dark-500 flex items-center justify-center flex-shrink-0 ${step.state === 'active' ? 'bg-accent-cyan/20 border-accent-cyan/40' : step.state === 'completed' ? 'bg-accent-green/20 border-accent-green/40' : step.state === 'failed' ? 'bg-accent-red/20 border-accent-red/40' : ''}">
                    ${iconHtml}
                </div>
                <div class="flex-1 pt-1">
                    <div class="text-sm ${titleClass} font-medium mb-1 flex items-center gap-2">
                        ${escapeHtml(step.title)}
                        ${step.badgeLabel ? `<span class="px-1.5 py-0.5 rounded text-[10px] bg-accent-cyan/20 text-accent-cyan">${escapeHtml(step.badgeLabel)}</span>` : ''}
                    </div>
                    <div class="text-xs ${descClass} mb-1">${escapeHtml(step.description || '')}</div>
                    ${step.timeText ? `<div class="text-xs ${timeClass} font-mono">${escapeHtml(step.timeText)}</div>` : ''}
                    ${step.hintText ? `<div class="mt-2 p-2 bg-dark-700/50 rounded text-xs text-gray-400"><span class="${getMessageToneTextClasses(step.hintTone || 'yellow')}">提示：</span>${escapeHtml(step.hintText)}</div>` : ''}
                </div>
            </div>
        `;
    }

    renderMessageErrorSection(errorSection) {
        if (!errorSection) {
            return '';
        }

        return `
            <div class="mb-6">
                <h5 class="text-sm font-medium text-gray-400 mb-4 uppercase tracking-wider">错误详情</h5>
                <div class="p-4 bg-accent-red/10 border border-accent-red/30 rounded-xl">
                    <div class="flex items-start gap-3">
                        <div class="text-accent-red mt-0.5">${ICONS.error}</div>
                        <div>
                            <div class="text-sm text-accent-red font-medium mb-1">${escapeHtml(errorSection.title)}</div>
                            <div class="text-xs text-gray-400 mb-2">${escapeHtml(errorSection.subtitle)}</div>
                            <div class="bg-dark-800 rounded p-2 font-mono text-xs text-gray-500 overflow-x-auto">
                                ${(errorSection.lines || []).map((line) => escapeHtml(line)).join('<br>')}
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    renderError() {
        this.root.innerHTML = `
            <section class="glass-panel rounded-2xl p-8 text-center">
                <div class="text-xl font-semibold text-white mb-3">全局概览数据加载失败</div>
                <p class="text-sm text-gray-500 mb-6">请检查伪后端接口是否可访问，然后重新加载页面。</p>
                <button
                    type="button"
                    data-overview-retry
                    class="px-4 py-2 rounded-lg bg-accent-purple/20 text-accent-purple hover:bg-accent-purple/30 transition-colors">
                    重新加载
                </button>
            </section>
        `;

        const retryButton = this.root.querySelector('[data-overview-retry]');
        if (retryButton) {
            retryButton.addEventListener('click', () => this.init(), { once: true });
        }
    }
}

function initGlobalOverviewPage() {
    const root = document.getElementById('global-overview-root');
    if (!root) {
        console.warn('global-overview-root element not found');
        return;
    }
    const page = new GlobalOverviewPage(root);
    page.init();
}

// Handle both cases: script loaded before DOM is ready and after
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initGlobalOverviewPage);
} else {
    // DOM is already ready, initialize immediately
    initGlobalOverviewPage();
}
