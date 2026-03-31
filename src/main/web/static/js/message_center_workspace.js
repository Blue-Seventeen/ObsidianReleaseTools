const MESSAGE_CENTER_API = '/api/messages';
const MESSAGE_CENTER_ACTION_API = '/api/messages';

const messageCenterState = {
    pageData: null,
    messages: [],
    activeFilter: 'all',
    currentMessageId: null,
    drawerOpen: false,
    unreadCount: 0,
    loading: true,
    errorText: '',
    refreshIntervalSeconds: 10,  // Default, will be updated from API
    refreshTimer: null,
    isAutoRefreshEnabled: true,
};

// Handle both cases: script loaded before DOM is ready and after
function initMessageCenterWrapper() {
    initMessageCenterPage();
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initMessageCenterWrapper);
} else {
    // DOM is already ready, initialize immediately
    initMessageCenterWrapper();
}

async function initMessageCenterPage() {
    renderMessageCenterPage();

    try {
        const response = await fetch(MESSAGE_CENTER_API, {
            headers: {
                'Accept': 'application/json',
            },
        });

        if (!response.ok) {
            throw new Error(`加载失败: ${response.status}`);
        }

        const payload = await response.json();
        // Handle both wrapped and direct response formats
        const data = payload.data || payload;
        messageCenterState.pageData = cloneData(data);
        messageCenterState.messages = cloneData(data.messages || []);
        messageCenterState.activeFilter = data.filters?.defaultValue || 'all';
        messageCenterState.unreadCount = Number(data.page?.unreadCount || 0);
        // Get refresh interval from API response
        messageCenterState.refreshIntervalSeconds = data.refreshIntervalSeconds || 10;
        applyMessageCenterQueryState(data);
        messageCenterState.loading = false;
        messageCenterState.errorText = '';
    } catch (error) {
        messageCenterState.loading = false;
        messageCenterState.errorText = error.message || '消息数据加载失败';
        console.error('消息中心数据加载失败:', error);
    }

    renderMessageCenterPage();

    // Start auto-refresh timer
    startAutoRefresh();
}

/**
 * Start auto-refresh timer for message polling
 */
function startAutoRefresh() {
    // Clear existing timer if any
    stopAutoRefresh();

    if (messageCenterState.isAutoRefreshEnabled && messageCenterState.refreshIntervalSeconds > 0) {
        messageCenterState.refreshTimer = setInterval(() => {
            refreshMessagesSilently();
        }, messageCenterState.refreshIntervalSeconds * 1000);
    }
}

/**
 * Stop auto-refresh timer
 */
function stopAutoRefresh() {
    if (messageCenterState.refreshTimer) {
        clearInterval(messageCenterState.refreshTimer);
        messageCenterState.refreshTimer = null;
    }
}

/**
 * Toggle auto-refresh on/off
 */
function toggleAutoRefresh() {
    messageCenterState.isAutoRefreshEnabled = !messageCenterState.isAutoRefreshEnabled;
    if (messageCenterState.isAutoRefreshEnabled) {
        startAutoRefresh();
    } else {
        stopAutoRefresh();
    }
    renderMessageListPanelHeader();
}

/**
 * Refresh messages silently (without loading indicator)
 */
async function refreshMessagesSilently() {
    try {
        const response = await fetch(MESSAGE_CENTER_API, {
            headers: {
                'Accept': 'application/json',
            },
        });

        if (!response.ok) {
            throw new Error(`加载失败: ${response.status}`);
        }

        const payload = await response.json();
        const data = payload.data || payload;

        // Only update if there are changes
        const newMessages = cloneData(data.messages || []);
        const newUnreadCount = Number(data.page?.unreadCount || 0);

        // Check if messages changed
        const currentIds = messageCenterState.messages.map(m => m.id).sort().join(',');
        const newIds = newMessages.map(m => m.id).sort().join(',');

        if (currentIds !== newIds || messageCenterState.unreadCount !== newUnreadCount) {
            messageCenterState.messages = newMessages;
            messageCenterState.pageData = cloneData(data);
            messageCenterState.unreadCount = newUnreadCount;
            renderMessageCenterPage();
        }
    } catch (error) {
        console.error('自动刷新消息失败:', error);
    }
}

function applyMessageCenterQueryState(payload) {
    const filterParam = (new URLSearchParams(window.location.search).get('filter') || '').trim();
    if (!filterParam) {
        return;
    }

    const normalized = filterParam.toLowerCase();
    const filters = payload?.filters?.items || [];
    const matchedFilter = filters.find((item) => {
        return String(item.value || '').toLowerCase() === normalized
            || String(item.label || '').toLowerCase() === normalized;
    });

    if (matchedFilter) {
        messageCenterState.activeFilter = matchedFilter.value;
    }
}

function renderMessageCenterPage() {
    renderMessagePageHeader();
    renderOverviewCards();
    renderFilterBar();
    renderMessageListPanelHeader();
    renderMessageList();
    renderMessageDrawer();
}

function renderMessagePageHeader() {
    const container = document.getElementById('messagePageHeader');
    if (!container) {
        return;
    }

    if (messageCenterState.loading) {
        container.innerHTML = `
            <div>
                <h1 class="text-3xl font-bold text-white mb-1">消息中心</h1>
                <p class="text-gray-500 text-sm">消息数据加载中...</p>
            </div>
        `;
        return;
    }

    const page = messageCenterState.pageData?.page;
    if (!page) {
        container.innerHTML = `
            <div>
                <h1 class="text-3xl font-bold text-white mb-1">消息中心</h1>
                <p class="text-red-400 text-sm">${escapeHtml(messageCenterState.errorText || '消息数据加载失败')}</p>
            </div>
        `;
        return;
    }

    container.innerHTML = `
        <div>
            <h1 class="text-3xl font-bold text-white mb-1 flex items-center gap-3">
                ${escapeHtml(page.title)}
                <span class="text-sm font-normal text-gray-500 bg-dark-700 px-3 py-1 rounded-full">${escapeHtml(String(messageCenterState.unreadCount))} ${escapeHtml(page.unreadSuffix || '')}</span>
            </h1>
            <p class="text-gray-500 text-sm">${escapeHtml(page.subtitle)}</p>
        </div>
        <div class="flex items-center gap-4">
            <button onclick="markAllRead()" class="glass-panel hover:bg-dark-700 text-gray-300 px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2">
                ${renderIcon('check', 'w-4 h-4')}
                ${escapeHtml(page.markAllReadLabel)}
            </button>
            <button onclick="clearAllMessages()" class="glass-panel hover:bg-accent-red/20 hover:text-accent-red text-gray-300 px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2">
                ${renderIcon('trash', 'w-4 h-4')}
                ${escapeHtml(page.clearAllLabel)}
            </button>
        </div>
    `;
}

function renderOverviewCards() {
    const container = document.getElementById('messageOverviewCards');
    if (!container) {
        return;
    }

    if (messageCenterState.loading) {
        container.innerHTML = `
            <div class="glass-panel rounded-2xl p-6 text-sm text-gray-500 col-span-full">消息统计加载中...</div>
        `;
        return;
    }

    const cards = messageCenterState.pageData?.overviewCards || [];
    container.innerHTML = cards.map((card) => `
        <button onclick="setMessageFilter('${escapeAttr(card.filterValue)}')" class="glass-panel rounded-2xl p-4 glow-border text-left cursor-pointer transition-transform hover:-translate-y-0.5">
            <div class="flex items-center justify-between mb-3">
                <div class="w-10 h-10 rounded-xl ${getToneIconContainerClasses(card.tone)} flex items-center justify-center">
                    ${renderIcon(card.icon, 'w-5 h-5')}
                </div>
                <span class="text-2xl font-bold text-white font-mono">${escapeHtml(card.value)}</span>
            </div>
            <div class="text-sm text-gray-400">${escapeHtml(card.label)}</div>
        </button>
    `).join('');
}

function renderFilterBar() {
    const container = document.getElementById('messageFilterBar');
    if (!container) {
        return;
    }

    if (messageCenterState.loading) {
        container.innerHTML = '';
        return;
    }

    const filters = messageCenterState.pageData?.filters?.items || [];
    container.innerHTML = filters.map((item) => `
        <button
            onclick="setMessageFilter('${escapeAttr(item.value)}')"
            class="filter-btn ${messageCenterState.activeFilter === item.value ? 'active' : 'text-gray-400 hover:text-white'} px-4 py-2 rounded-lg border border-dark-600 text-sm font-medium transition-all whitespace-nowrap"
            data-filter="${escapeAttr(item.value)}">
            ${escapeHtml(item.label)}
        </button>
    `).join('');
}

function renderMessageListPanelHeader() {
    const container = document.getElementById('messageListPanelHeader');
    if (!container) {
        return;
    }

    const page = messageCenterState.pageData?.page;
    if (!page) {
        return;
    }

    const refreshStatus = messageCenterState.isAutoRefreshEnabled
        ? `<div class="w-2 h-2 rounded-full bg-accent-green animate-pulse"></div>`
        : `<div class="w-2 h-2 rounded-full bg-gray-500"></div>`;

    container.innerHTML = `
        <h3 class="text-lg font-semibold text-white">${escapeHtml(page.listTitle)}</h3>
        <div class="flex items-center gap-3">
            <button onclick="toggleAutoRefresh()" class="flex items-center gap-2 text-sm ${messageCenterState.isAutoRefreshEnabled ? 'text-gray-400 hover:text-white' : 'text-gray-500 hover:text-gray-300'} transition-colors cursor-pointer">
                ${refreshStatus}
                <span>${escapeHtml(page.autoRefreshLabel)}</span>
            </button>
            <button onclick="refreshMessagesManually()" class="p-1.5 rounded-lg hover:bg-dark-700 text-gray-400 hover:text-white transition-all" title="立即刷新">
                ${renderIcon('refresh', 'w-4 h-4')}
            </button>
        </div>
    `;
}

/**
 * Manually refresh messages (with visual feedback)
 */
async function refreshMessagesManually() {
    // Show loading state briefly
    const refreshBtn = document.querySelector('[onclick="refreshMessagesManually()"]');
    if (refreshBtn) {
        refreshBtn.innerHTML = renderIcon('refresh', 'w-4 h-4 animate-spin');
    }

    try {
        const response = await fetch(MESSAGE_CENTER_API, {
            headers: {
                'Accept': 'application/json',
            },
        });

        if (!response.ok) {
            throw new Error(`加载失败: ${response.status}`);
        }

        const payload = await response.json();
        const data = payload.data || payload;

        messageCenterState.messages = cloneData(data.messages || []);
        messageCenterState.pageData = cloneData(data);
        messageCenterState.unreadCount = Number(data.page?.unreadCount || 0);
        messageCenterState.refreshIntervalSeconds = data.refreshIntervalSeconds || 10;

        renderMessageCenterPage();
    } catch (error) {
        console.error('手动刷新消息失败:', error);
    } finally {
        // Restore button
        if (refreshBtn) {
            refreshBtn.innerHTML = renderIcon('refresh', 'w-4 h-4');
        }
    }
}

function renderMessageList() {
    const container = document.getElementById('messageList');
    if (!container) {
        return;
    }

    if (messageCenterState.loading) {
        container.innerHTML = `
            <div class="p-8 text-center text-gray-500">${escapeHtml(getInteractionText('loadingText', '消息数据加载中...'))}</div>
        `;
        return;
    }

    if (messageCenterState.errorText && !messageCenterState.pageData) {
        container.innerHTML = `
            <div class="p-8 text-center text-red-400">${escapeHtml(messageCenterState.errorText)}</div>
        `;
        return;
    }

    const visibleMessages = getVisibleMessages();
    if (visibleMessages.length === 0) {
        container.innerHTML = `
            <div class="p-8 text-center text-gray-500">${escapeHtml(messageCenterState.pageData?.page?.emptyText || '暂无消息')}</div>
        `;
        return;
    }

    container.innerHTML = visibleMessages.map((message) => `
        <div class="message-item ${message.unread ? 'message-unread' : ''} group p-5 cursor-pointer" onclick="openMessageDetailById('${escapeAttr(message.id)}')">
            <div class="flex items-start gap-4">
                <div class="w-10 h-10 rounded-xl ${getToneIconContainerClasses(message.tone)} flex items-center justify-center ${getToneTextClasses(message.tone)} flex-shrink-0">
                    ${renderIcon(message.icon, 'w-5 h-5')}
                </div>
                <div class="flex-1 min-w-0">
                    <div class="flex items-center gap-2 mb-1">
                        <h4 class="text-white font-medium">${escapeHtml(message.title)}</h4>
                        ${renderStatusBadge(message.statusBadge)}
                        ${message.unread ? '<span class="w-2 h-2 rounded-full bg-accent-purple status-dot"></span>' : ''}
                    </div>
                    <p class="text-sm text-gray-400 mb-2 line-clamp-2">${escapeHtml(message.summary)}</p>
                    <div class="flex items-center gap-4 text-xs text-gray-500 flex-wrap">
                        ${renderPlatformTags(message.platformTags)}
                        <span>•</span>
                        <span>${escapeHtml(message.timeText)}</span>
                        ${message.highlightText ? `<span>•</span><span class="${getToneTextClasses(message.highlightTone)}">${escapeHtml(message.highlightText)}</span>` : ''}
                    </div>
                </div>
                <button onclick="deleteMessageById(event, '${escapeAttr(message.id)}')" class="p-2 rounded-lg hover:bg-accent-red/20 text-gray-500 hover:text-accent-red transition-all opacity-0 group-hover:opacity-100">
                    ${renderIcon('close', 'w-4 h-4')}
                </button>
            </div>
        </div>
    `).join('');
}

function renderMessageDrawer() {
    const drawer = document.getElementById('messageDrawer');
    const overlay = document.getElementById('overlay');
    const container = document.getElementById('messageDrawerContent');
    if (!drawer || !overlay || !container) {
        return;
    }

    if (!messageCenterState.drawerOpen) {
        drawer.classList.add('translate-x-full');
        overlay.classList.add('opacity-0', 'pointer-events-none');
        return;
    }

    const message = getCurrentMessage();
    if (!message) {
        drawer.classList.add('translate-x-full');
        overlay.classList.add('opacity-0', 'pointer-events-none');
        container.innerHTML = '<div class="text-sm text-gray-500">请选择一条消息查看详情。</div>';
        return;
    }

    const detail = message.detail || {};
    container.innerHTML = `
        <div class="flex justify-between items-center mb-6">
            <div class="flex items-center gap-3">
                <h3 class="text-xl font-bold text-white">消息详情</h3>
                ${renderStatusBadge(detail.statusBadge)}
            </div>
            <div class="flex items-center gap-2">
                <button onclick="prevMessage()" class="p-2 rounded-lg hover:bg-dark-700 text-gray-400 hover:text-white transition-all">
                    ${renderIcon('prev', 'w-5 h-5')}
                </button>
                <button onclick="nextMessage()" class="p-2 rounded-lg hover:bg-dark-700 text-gray-400 hover:text-white transition-all">
                    ${renderIcon('next', 'w-5 h-5')}
                </button>
                <button onclick="closeDrawer()" class="p-2 rounded-lg hover:bg-accent-red/20 text-gray-400 hover:text-accent-red transition-all ml-2">
                    ${renderIcon('close', 'w-6 h-6')}
                </button>
            </div>
        </div>

        <div class="mb-6">
            <div class="w-12 h-12 rounded-xl ${getToneIconContainerClasses(detail.headerTone || message.tone)} flex items-center justify-center ${getToneTextClasses(detail.headerTone || message.tone)} mb-4">
                ${renderIcon(detail.headerIcon || message.icon, 'w-6 h-6')}
            </div>
            <h4 class="text-lg font-medium text-white mb-2">${escapeHtml(detail.title || message.title)}</h4>
            <div class="flex items-center gap-3 text-sm text-gray-400 flex-wrap">
                ${detail.platform ? `<span class="flex items-center gap-1"><div class="w-1.5 h-1.5 rounded-full ${getToneDotClasses(detail.platform.tone)}"></div>${escapeHtml(detail.platform.label)}</span><span>•</span>` : ''}
                <span>${escapeHtml(detail.occurredAt || message.timeText)}</span>
            </div>
        </div>

        ${renderQrSection(detail.qrSection)}
        ${renderFlowSection(detail.flowTitle, detail.flowSteps)}
        ${renderErrorSection(detail.errorSection)}

        <div class="flex gap-3">
            <button onclick="retryTask(this)" class="flex-1 py-2.5 rounded-lg bg-accent-cyan/20 text-accent-cyan hover:bg-accent-cyan/30 transition-all text-sm font-medium flex items-center justify-center gap-2">
                ${renderIcon('refresh', 'w-4 h-4')}
                ${escapeHtml(detail.actions?.primaryLabel || '重试任务')}
            </button>
            <button onclick="viewOriginal()" class="flex-1 py-2.5 rounded-lg bg-dark-700 text-gray-300 hover:bg-dark-600 transition-all text-sm font-medium">
                ${escapeHtml(detail.actions?.secondaryLabel || '查看原文')}
            </button>
            <button onclick="dismissMessage()" class="px-4 py-2.5 rounded-lg border border-dark-600 text-gray-400 hover:text-white hover:border-gray-500 transition-all text-sm">
                ${escapeHtml(detail.actions?.tertiaryLabel || '忽略')}
            </button>
        </div>
    `;

    drawer.classList.remove('translate-x-full');
    overlay.classList.remove('opacity-0', 'pointer-events-none');
}

function renderQrSection(qrSection) {
    if (!qrSection) {
        return '';
    }

    // Check if custom image is provided
    const customImage = qrSection.customImageBase64 || qrSection.custom_image_base64;
    const qrImageHtml = customImage
        ? `<img src="${escapeHtml(customImage)}" alt="QR Code" class="w-48 h-48 rounded-lg">`
        : `<div class="w-48 h-48 bg-gradient-to-br from-gray-100 to-gray-200 rounded-lg flex items-center justify-center relative overflow-hidden">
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
            <div class="absolute inset-0 flex items-center justify-center">
                <div class="w-12 h-12 bg-green-500 rounded-xl flex items-center justify-center shadow-lg">
                    ${renderIcon(qrSection.provider === 'wechat' ? 'wechat' : 'qr', 'w-8 h-8 text-white')}
                </div>
            </div>
        </div>`;

    return `
        <div class="mb-6 p-6 bg-dark-700/30 rounded-xl border border-dark-600">
            <h5 class="text-sm font-medium text-gray-400 mb-4 uppercase tracking-wider">${escapeHtml(qrSection.title)}</h5>
            <div class="flex flex-col items-center">
                <div class="qr-container mb-4 relative">
                    ${qrImageHtml}
                    <div class="absolute -bottom-2 -right-2 w-6 h-6 bg-accent-cyan rounded-full animate-pulse"></div>
                </div>
                <p class="text-sm text-gray-400 text-center mb-2">${escapeHtml(qrSection.instruction)}</p>
                <p class="text-xs text-gray-500 text-center">${escapeHtml(qrSection.expireText)}</p>
                <button onclick="refreshQR(this)" class="mt-4 px-4 py-2 rounded-lg bg-accent-cyan/20 text-accent-cyan hover:bg-accent-cyan/30 transition-all text-sm flex items-center gap-2">
                    ${renderIcon('refresh', 'w-4 h-4')}
                    ${escapeHtml(qrSection.refreshLabel)}
                </button>
            </div>
        </div>
    `;
}

function renderFlowSection(title, steps) {
    if (!steps || steps.length === 0) {
        return '';
    }

    return `
        <div class="mb-6">
            <h5 class="text-sm font-medium text-gray-400 mb-4 uppercase tracking-wider">${escapeHtml(title || '流程追踪')}</h5>
            <div class="space-y-0">
                ${steps.map((step, index) => renderFlowStep(step, index, steps.length)).join('')}
            </div>
        </div>
    `;
}

function renderFlowStep(step, index, total) {
    const stateClass = step.state === 'completed'
        ? 'completed'
        : step.state === 'active'
            ? 'active'
            : step.state === 'failed'
                ? 'failed'
                : 'waiting';
    const paddingClass = index === total - 1 ? '' : 'pb-6';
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

    return `
        <div class="flow-step ${stateClass} flex gap-4 ${paddingClass}">
            <div class="step-icon w-8 h-8 rounded-full border-2 border-dark-500 flex items-center justify-center flex-shrink-0">
                ${renderFlowStepIcon(step.state)}
            </div>
            <div class="flex-1 pt-1">
                <div class="text-sm ${titleClass} font-medium mb-1 flex items-center gap-2">
                    ${escapeHtml(step.title)}
                    ${step.badgeLabel ? `<span class="px-1.5 py-0.5 rounded text-[10px] bg-accent-cyan/20 text-accent-cyan">${escapeHtml(step.badgeLabel)}</span>` : ''}
                </div>
                <div class="text-xs ${descClass} mb-1">${escapeHtml(step.description || '')}</div>
                ${step.timeText ? `<div class="text-xs ${timeClass} font-mono">${escapeHtml(step.timeText)}</div>` : ''}
                ${step.hintText ? `<div class="mt-2 p-2 bg-dark-700/50 rounded text-xs text-gray-400"><span class="${getToneTextClasses(step.hintTone)}">提示：</span>${escapeHtml(step.hintText)}</div>` : ''}
            </div>
        </div>
    `;
}

function renderFlowStepIcon(state) {
    if (state === 'completed') {
        return renderIcon('check', 'w-4 h-4 text-white');
    }

    if (state === 'active') {
        return '<div class="w-2 h-2 rounded-full bg-white animate-pulse"></div>';
    }

    if (state === 'failed') {
        return renderIcon('close', 'w-4 h-4 text-white');
    }

    return '<div class="w-2 h-2 rounded-full bg-gray-600"></div>';
}

function renderErrorSection(errorSection) {
    if (!errorSection) {
        return '';
    }

    return `
        <div class="mb-6">
            <h5 class="text-sm font-medium text-gray-400 mb-4 uppercase tracking-wider">错误详情</h5>
            <div class="p-4 bg-accent-red/10 border border-accent-red/30 rounded-xl">
                <div class="flex items-start gap-3">
                    ${renderIcon('error', 'w-5 h-5 text-accent-red flex-shrink-0 mt-0.5')}
                    <div>
                        <div class="text-sm text-accent-red font-medium mb-1">${escapeHtml(errorSection.title)}</div>
                        <div class="text-xs text-gray-400 mb-2">${escapeHtml(errorSection.subtitle)}</div>
                        <div class="bg-dark-800 rounded p-2 font-mono text-xs text-gray-500 overflow-x-auto">
                            ${errorSection.lines.map((line) => escapeHtml(line)).join('<br>')}
                        </div>
                    </div>
                </div>
            </div>
        </div>
    `;
}

function renderPlatformTags(tags) {
    if (!tags || tags.length === 0) {
        return '';
    }

    return tags.map((tag) => {
        if (tag.style === 'icon') {
            return `<span class="flex items-center gap-1">${renderIcon('plugin', 'w-3 h-3')}<span>${escapeHtml(tag.label)}</span></span>`;
        }

        return `<span class="flex items-center gap-1"><div class="w-1.5 h-1.5 rounded-full ${getToneDotClasses(tag.tone)}"></div>${escapeHtml(tag.label)}</span>`;
    }).join('');
}

function renderStatusBadge(badge) {
    if (!badge || !badge.label) {
        return '';
    }

    return `<span class="px-2 py-0.5 rounded text-[10px] border ${getToneBadgeClasses(badge.tone)}">${escapeHtml(badge.label)}</span>`;
}

function getVisibleMessages() {
    if (!messageCenterState.activeFilter || messageCenterState.activeFilter === 'all') {
        return messageCenterState.messages;
    }

    return messageCenterState.messages.filter((message) => {
        return Array.isArray(message.filters) && message.filters.includes(messageCenterState.activeFilter);
    });
}

function getCurrentMessage() {
    if (!messageCenterState.currentMessageId) {
        return null;
    }

    return messageCenterState.messages.find((message) => message.id === messageCenterState.currentMessageId) || null;
}

function setMessageFilter(filterValue) {
    messageCenterState.activeFilter = filterValue;
    renderFilterBar();
    renderMessageList();
}

async function openMessageDetailById(messageId) {
    messageCenterState.currentMessageId = messageId;
    messageCenterState.drawerOpen = true;
    renderMessageDrawer();

    // Mark message as read if it's unread
    const message = getCurrentMessage();
    if (message && message.unread) {
        try {
            await fetch(`${MESSAGE_CENTER_ACTION_API}/${encodeURIComponent(messageId)}/read`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Accept': 'application/json',
                },
            });

            // Update local state
            message.unread = false;
            if (messageCenterState.unreadCount > 0) {
                messageCenterState.unreadCount -= 1;
            }

            // Re-render to reflect the change
            renderMessagePageHeader();
            renderMessageList();
        } catch (error) {
            console.error('标记消息已读失败:', error);
        }
    }
}

function closeDrawer() {
    messageCenterState.drawerOpen = false;
    renderMessageDrawer();
}

async function markAllRead() {
    const response = await postMessageAction(`${MESSAGE_CENTER_ACTION_API}/mark-all-read`);
    messageCenterState.messages.forEach((message) => {
        message.unread = false;
    });
    messageCenterState.unreadCount = 0;
    renderMessageCenterPage();
    if (response?.message) {
        window.alert(response.message);
    }
}

async function clearAllMessages() {
    if (!window.confirm(getInteractionText('clearConfirm', '确定要清空所有消息吗？此操作不可恢复。'))) {
        return;
    }

    const response = await postMessageAction(`${MESSAGE_CENTER_ACTION_API}/clear`);
    messageCenterState.messages = [];
    messageCenterState.unreadCount = 0;
    messageCenterState.drawerOpen = false;
    messageCenterState.currentMessageId = null;

    const cards = messageCenterState.pageData?.overviewCards || [];
    cards.forEach((card) => {
        card.value = '0';
    });

    renderMessageCenterPage();
    if (response?.message) {
        window.alert(response.message);
    }
}

async function deleteMessageById(event, messageId) {
    event.stopPropagation();

    if (!window.confirm(getInteractionText('deleteConfirm', '确定要删除这条消息吗？'))) {
        return;
    }

    await postMessageAction(`${MESSAGE_CENTER_ACTION_API}/${encodeURIComponent(messageId)}/dismiss`);
    removeMessageLocally(messageId);
    renderMessageCenterPage();
}

async function dismissMessage() {
    const currentMessage = getCurrentMessage();
    if (!currentMessage) {
        return;
    }

    await postMessageAction(`${MESSAGE_CENTER_ACTION_API}/${encodeURIComponent(currentMessage.id)}/dismiss`);
    removeMessageLocally(currentMessage.id);
    renderMessageCenterPage();
}

function removeMessageLocally(messageId) {
    const target = messageCenterState.messages.find((message) => message.id === messageId);
    if (target?.unread && messageCenterState.unreadCount > 0) {
        messageCenterState.unreadCount -= 1;
    }

    messageCenterState.messages = messageCenterState.messages.filter((message) => message.id !== messageId);
    if (messageCenterState.currentMessageId === messageId) {
        messageCenterState.currentMessageId = null;
        messageCenterState.drawerOpen = false;
    }
}

async function retryTask(button) {
    const currentMessage = getCurrentMessage();
    if (!currentMessage) {
        return;
    }

    const originalHtml = button.innerHTML;
    button.innerHTML = `${renderIcon('refresh', 'w-4 h-4 animate-spin')}处理中...`;

    try {
        const response = await postMessageAction(`${MESSAGE_CENTER_ACTION_API}/${encodeURIComponent(currentMessage.id)}/retry`);
        if (currentMessage.unread && messageCenterState.unreadCount > 0) {
            messageCenterState.unreadCount -= 1;
        }
        currentMessage.statusBadge = cloneData(response.statusBadge || currentMessage.statusBadge);
        currentMessage.detail.statusBadge = cloneData(response.statusBadge || currentMessage.detail.statusBadge);
        currentMessage.highlightText = response.highlightText || currentMessage.highlightText;
        currentMessage.highlightTone = response.highlightTone || currentMessage.highlightTone;
        currentMessage.timeText = response.timeText || currentMessage.timeText;
        currentMessage.unread = false;
        renderMessageCenterPage();
        window.alert(response.message || '伪后端已接收重试请求');
    } finally {
        button.innerHTML = originalHtml;
    }
}

async function refreshQR(button) {
    const currentMessage = getCurrentMessage();
    if (!currentMessage?.detail?.qrSection) {
        return;
    }

    const originalHtml = button.innerHTML;
    button.innerHTML = `${renderIcon('refresh', 'w-4 h-4 animate-spin')}刷新中...`;

    try {
        const response = await postMessageAction(`${MESSAGE_CENTER_ACTION_API}/${encodeURIComponent(currentMessage.id)}/refresh-qr`);
        currentMessage.detail.qrSection.expireText = response.expireText || currentMessage.detail.qrSection.expireText;
        renderMessageDrawer();
    } finally {
        button.innerHTML = originalHtml;
    }
}

function viewOriginal() {
    window.alert(getInteractionText('viewOriginalHint', '伪后端仅用于测试前端渲染，这里没有真实原文地址。'));
}

function prevMessage() {
    moveCurrentMessage(-1);
}

function nextMessage() {
    moveCurrentMessage(1);
}

function moveCurrentMessage(offset) {
    const visibleMessages = getVisibleMessages();
    if (visibleMessages.length === 0) {
        return;
    }

    const currentIndex = visibleMessages.findIndex((message) => message.id === messageCenterState.currentMessageId);
    const baseIndex = currentIndex >= 0 ? currentIndex : 0;
    const nextIndex = baseIndex + offset;
    if (nextIndex < 0 || nextIndex >= visibleMessages.length) {
        return;
    }

    messageCenterState.currentMessageId = visibleMessages[nextIndex].id;
    messageCenterState.drawerOpen = true;
    renderMessageDrawer();
}

async function postMessageAction(url, payload) {
    const response = await fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
        },
        body: JSON.stringify(payload || {}),
    });

    if (!response.ok) {
        throw new Error(`请求失败: ${response.status}`);
    }

    return response.json();
}

function getInteractionText(key, fallback) {
    return messageCenterState.pageData?.interactionText?.[key] || fallback;
}

function renderIcon(iconName, className) {
    const cssClass = className || 'w-5 h-5';
    const icons = {
        list: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16"></path></svg>`,
        info: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>`,
        success: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>`,
        error: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>`,
        warning: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path></svg>`,
        quota: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>`,
        qr: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v1m6 11h2m-6 0h-2v4m0-11v3m0 0h.01M12 12h4.01M16 20h4M4 12h4m12 0h.01M5 8h2a1 1 0 001-1V5a1 1 0 00-1-1H5a1 1 0 00-1 1v2a1 1 0 001 1zm12 0h2a1 1 0 001-1V5a1 1 0 00-1-1h-2a1 1 0 00-1 1v2a1 1 0 001 1zM5 20h2a1 1 0 001-1v-2a1 1 0 00-1-1H5a1 1 0 00-1 1v2a1 1 0 001 1z"></path></svg>`,
        plugin: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4"></path></svg>`,
        conflict: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7h12m0 0l-4-4m4 4l-4 4m0 6H4m0 0l4 4m-4-4l4-4"></path></svg>`,
        refresh: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path></svg>`,
        trash: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path></svg>`,
        close: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path></svg>`,
        prev: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"></path></svg>`,
        next: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path></svg>`,
        check: `<svg class="${cssClass}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path></svg>`,
        wechat: `<svg class="${cssClass}" fill="currentColor" viewBox="0 0 24 24"><path d="M8.5,13.5A1.5,1.5 0 1,0 7,12A1.5,1.5 0 0,0 8.5,13.5M14.5,13.5A1.5,1.5 0 1,0 13,12A1.5,1.5 0 0,0 14.5,13.5M12,2C6.5,2 2,6 2,11C2,13.5 3.5,15.5 5.5,17C5.5,18 4.5,19 4.5,19C4.5,19 7,19 8.5,18C9.5,18.5 10.5,18.5 12,18.5C17.5,18.5 22,14.5 22,9.5C22,6 17.5,2 12,2Z"></path></svg>`,
    };

    return icons[iconName] || icons.list;
}

function getToneIconContainerClasses(tone) {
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

function getToneTextClasses(tone) {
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

function getToneDotClasses(tone) {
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

function getToneBadgeClasses(tone) {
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

function cloneData(value) {
    return JSON.parse(JSON.stringify(value));
}

function escapeHtml(value) {
    return String(value ?? '')
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#39;');
}

function escapeAttr(value) {
    return escapeHtml(value).replace(/`/g, '&#96;');
}

// Visibility change detection for auto-refresh control
// Stop refreshing when page is hidden, resume when visible
document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
        // Page is hidden, stop auto-refresh to save resources
        stopAutoRefresh();
    } else {
        // Page is visible again, restart auto-refresh if enabled
        if (messageCenterState.isAutoRefreshEnabled) {
            startAutoRefresh();
            // Also do an immediate refresh to get latest messages
            refreshMessagesSilently();
        }
    }
});

// ========================================
// Create Test Message Modal Functions
// ========================================

let flowStepCounter = 0;
let qrImageBase64 = '';

function openCreateMessageModal() {
    const modal = document.getElementById('createMessageModal');
    if (modal) {
        modal.classList.remove('hidden');
        // Reset state
        flowStepCounter = 0;
        qrImageBase64 = '';
        // Setup event listeners
        setupModalFieldListeners();
        // Add initial flow step if needed
        const flowCheckbox = document.getElementById('includeFlowCheckbox');
        if (flowCheckbox && flowCheckbox.checked) {
            const container = document.getElementById('flowStepsContainer');
            if (container && container.children.length === 0) {
                addFlowStep();
            }
        }
    }
}

function closeCreateMessageModal() {
    const modal = document.getElementById('createMessageModal');
    const form = document.getElementById('createMessageForm');
    if (modal) {
        modal.classList.add('hidden');
    }
    if (form) {
        form.reset();
        // Reset state
        flowStepCounter = 0;
        qrImageBase64 = '';
        // Hide conditional groups
        document.getElementById('qrConfigSection')?.classList.add('hidden');
        document.getElementById('flowConfigSection')?.classList.add('hidden');
        document.getElementById('errorConfigSection')?.classList.add('hidden');
        document.getElementById('qrImagePreview')?.classList.add('hidden');
        // Clear flow steps
        const container = document.getElementById('flowStepsContainer');
        if (container) container.innerHTML = '';
    }
}

function setupModalFieldListeners() {
    // QR checkbox
    const qrCheckbox = document.getElementById('includeQrCheckbox');
    const qrSection = document.getElementById('qrConfigSection');
    if (qrCheckbox && qrSection) {
        qrCheckbox.addEventListener('change', function() {
            qrSection.classList.toggle('hidden', !this.checked);
        });
    }

    // QR image input
    const qrImageInput = document.getElementById('qrImageInput');
    if (qrImageInput) {
        qrImageInput.addEventListener('change', handleQrImageUpload);
    }

    // Flow checkbox
    const flowCheckbox = document.getElementById('includeFlowCheckbox');
    const flowSection = document.getElementById('flowConfigSection');
    if (flowCheckbox && flowSection) {
        flowCheckbox.addEventListener('change', function() {
            flowSection.classList.toggle('hidden', !this.checked);
            // Add initial step if enabled and no steps exist
            if (this.checked) {
                const container = document.getElementById('flowStepsContainer');
                if (container && container.children.length === 0) {
                    addFlowStep();
                }
            }
        });
    }

    // Error checkbox
    const errorCheckbox = document.getElementById('includeErrorCheckbox');
    const errorSection = document.getElementById('errorConfigSection');
    if (errorCheckbox && errorSection) {
        errorCheckbox.addEventListener('change', function() {
            errorSection.classList.toggle('hidden', !this.checked);
        });
    }
}

function handleQrImageUpload(event) {
    const file = event.target.files[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = function(e) {
        qrImageBase64 = e.target.result;
        // Show preview
        const preview = document.getElementById('qrImagePreview');
        const img = document.getElementById('qrPreviewImg');
        if (preview && img) {
            img.src = qrImageBase64;
            preview.classList.remove('hidden');
        }
    };
    reader.readAsDataURL(file);
}

function addFlowStep() {
    flowStepCounter++;
    const container = document.getElementById('flowStepsContainer');
    if (!container) return;

    const stepId = `flow-step-${flowStepCounter}`;
    const stepHtml = `
        <div id="${stepId}" class="bg-dark-700/50 rounded-lg p-3 space-y-2">
            <div class="flex justify-between items-center">
                <span class="text-sm text-gray-400">步骤 ${flowStepCounter}</span>
                <button type="button" onclick="removeFlowStep('${stepId}')" class="text-gray-500 hover:text-red-400 transition-colors">
                    <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path></svg>
                </button>
            </div>
            <div class="grid grid-cols-2 gap-2">
                <input type="text" data-step-field="title" placeholder="步骤标题" class="bg-dark-700 border border-dark-600 rounded px-3 py-1.5 text-sm text-white placeholder-gray-500 focus:border-accent-purple focus:outline-none">
                <select data-step-field="state" class="bg-dark-700 border border-dark-600 rounded px-3 py-1.5 text-sm text-white focus:border-accent-purple focus:outline-none">
                    <option value="completed">已完成</option>
                    <option value="active" selected>进行中</option>
                    <option value="waiting">等待中</option>
                    <option value="failed">已失败</option>
                </select>
            </div>
            <input type="text" data-step-field="description" placeholder="步骤描述（可选）" class="w-full bg-dark-700 border border-dark-600 rounded px-3 py-1.5 text-sm text-white placeholder-gray-500 focus:border-accent-purple focus:outline-none">
            <div class="grid grid-cols-2 gap-2">
                <input type="text" data-step-field="time_text" placeholder="时间文本（可选）" class="bg-dark-700 border border-dark-600 rounded px-3 py-1.5 text-sm text-white placeholder-gray-500 focus:border-accent-purple focus:outline-none">
                <input type="text" data-step-field="badge_label" placeholder="徽章标签（可选）" class="bg-dark-700 border border-dark-600 rounded px-3 py-1.5 text-sm text-white placeholder-gray-500 focus:border-accent-purple focus:outline-none">
            </div>
        </div>
    `;
    container.insertAdjacentHTML('beforeend', stepHtml);
}

function removeFlowStep(stepId) {
    const step = document.getElementById(stepId);
    if (step) step.remove();
}

function collectFlowSteps() {
    const container = document.getElementById('flowStepsContainer');
    if (!container) return [];

    const steps = [];
    container.querySelectorAll('[id^="flow-step-"]').forEach(stepEl => {
        const step = {};
        stepEl.querySelectorAll('[data-step-field]').forEach(field => {
            const fieldName = field.getAttribute('data-step-field');
            const value = field.value.trim();
            if (value) {
                // Convert snake_case to camelCase for API
                const apiField = fieldName.replace(/_([a-z])/g, (g) => g[1].toUpperCase());
                step[apiField] = value;
            }
        });
        if (step.title) {
            // Ensure state has a default value
            if (!step.state) step.state = 'waiting';
            steps.push(step);
        }
    });
    return steps;
}

async function submitCreateMessageForm(event) {
    event.preventDefault();

    const form = event.target;
    const formData = new FormData(form);

    // Collect flow steps if enabled
    const flowSteps = [];
    if (document.getElementById('includeFlowCheckbox')?.checked) {
        flowSteps.push(...collectFlowSteps());
    }

    // Collect error lines if enabled
    let errorLines = [];
    if (document.getElementById('includeErrorCheckbox')?.checked) {
        const errorLinesText = formData.get('error_lines') || '';
        errorLines = errorLinesText.split('\n').map(line => line.trim()).filter(line => line);
    }

    const payload = {
        title: formData.get('title'),
        message: formData.get('message'),
        level: formData.get('level'),
        category: formData.get('category'),
    };

    // Add QR section if enabled
    if (document.getElementById('includeQrCheckbox')?.checked) {
        payload.qr_image_base64 = qrImageBase64;
        payload.qr_title = formData.get('qr_title') || '扫码验证';
    }

    // Add flow steps if enabled
    if (flowSteps.length > 0) {
        payload.flow_steps = flowSteps;
    }

    // Add error section if enabled
    if (document.getElementById('includeErrorCheckbox')?.checked) {
        payload.error_title = formData.get('error_title') || '错误详情';
        payload.error_subtitle = formData.get('error_subtitle') || '发生错误';
        payload.error_lines = errorLines.length > 0 ? errorLines : ['发生未知错误'];
    }

    try {
        const response = await fetch('/api/test-messages/custom', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
            },
            body: JSON.stringify(payload),
        });

        if (!response.ok) {
            const errorData = await response.json();
            throw new Error(errorData.error?.message || `请求失败: ${response.status}`);
        }

        const result = await response.json();
        closeCreateMessageModal();

        // Refresh messages to show the new one
        await refreshMessagesManually();

        // Show success message
        window.alert(`消息创建成功！ID: ${result.data?.message_id || result.message_id}`);
    } catch (error) {
        console.error('创建消息失败:', error);
        window.alert(`创建消息失败: ${error.message}`);
    }
}

// Initialize form submission handler
document.addEventListener('DOMContentLoaded', () => {
    const form = document.getElementById('createMessageForm');
    if (form) {
        form.addEventListener('submit', submitCreateMessageForm);
    }
});
