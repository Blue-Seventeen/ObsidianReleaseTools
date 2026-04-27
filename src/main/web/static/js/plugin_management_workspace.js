const pluginManagementState = {
    pageData: null,
    filters: {
        category: 'all',
        search: '',
        sort: 'comprehensive',
    },
    visibleCount: 0,
    selectedConfigId: null,
    uploadGitUrl: '',
    advancedExpanded: true,
    uploadInProgress: false,
    isDraggingOver: false,
};

const pluginManagementElements = {
    root: document.getElementById('pluginManagementApp'),
    loading: document.getElementById('pluginManagementLoading'),
    error: document.getElementById('pluginManagementError'),
    content: document.getElementById('pluginManagementContent'),
    configModal: document.getElementById('configModal'),
    configModalContent: document.getElementById('configModalContent'),
    configModalSlot: document.getElementById('configModalSlot'),
    uploadModal: document.getElementById('uploadModal'),
    uploadModalContent: document.getElementById('uploadModalContent'),
    uploadModalSlot: document.getElementById('uploadModalSlot'),
};

function pluginManagementInitialVisibleCount() {
    return pluginManagementState.pageData?.marketplaceSection?.initialVisibleCount || 6;
}

function escapeHtml(value) {
    return String(value ?? '')
        .replaceAll('&', '&amp;')
        .replaceAll('<', '&lt;')
        .replaceAll('>', '&gt;')
        .replaceAll('"', '&quot;')
        .replaceAll("'", '&#39;');
}

function cloneData(value) {
    if (typeof structuredClone === 'function') {
        return structuredClone(value);
    }

    return JSON.parse(JSON.stringify(value));
}

function formatTemplate(template, values) {
    return Object.entries(values).reduce(
        (text, [key, value]) => text.replaceAll(`{${key}}`, String(value)),
        template,
    );
}

function notify(message, type = 'success') {
    const toneClass = type === 'success'
        ? 'bg-accent-green/90'
        : type === 'warning'
            ? 'bg-accent-yellow/90'
            : 'bg-accent-red/90';

    const iconPath = type === 'success'
        ? '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>'
        : '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path>';

    const node = document.createElement('div');
    node.className = `fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg transform transition-all duration-300 translate-x-full ${toneClass} text-white max-w-sm`;
    node.innerHTML = `
        <div class="flex items-center gap-2">
            <svg class="w-5 h-5 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                ${iconPath}
            </svg>
            <span class="text-sm font-medium">${escapeHtml(message)}</span>
        </div>
    `;

    document.body.appendChild(node);
    setTimeout(() => node.classList.remove('translate-x-full'), 30);
    setTimeout(() => {
        node.classList.add('translate-x-full');
        setTimeout(() => node.remove(), 280);
    }, 2600);
}

function toneClasses(tone) {
    const map = {
        gradient: 'bg-gradient-to-br from-accent-purple to-accent-cyan text-white',
        green: 'bg-accent-green/20 text-accent-green',
        blue: 'bg-blue-500/20 text-blue-400',
        orange: 'bg-accent-orange/20 text-accent-orange',
        red: 'bg-red-500/20 text-red-400',
        purple: 'bg-purple-500/20 text-purple-400',
        pink: 'bg-pink-500/20 text-pink-400',
        yellow: 'bg-yellow-500/20 text-yellow-400',
        cyan: 'bg-accent-cyan/20 text-accent-cyan',
        muted: 'bg-dark-600 text-gray-400',
    };

    return map[tone] || map.muted;
}

function badgeClasses(tone, style = 'soft') {
    if (style === 'solid' && tone === 'muted') {
        return 'text-[10px] text-gray-500 bg-dark-600 px-1.5 py-0.5 rounded';
    }

    const softMap = {
        cyan: 'text-[10px] px-1.5 py-0.5 rounded bg-accent-cyan/20 text-accent-cyan border border-accent-cyan/20',
        purple: 'text-[10px] px-1.5 py-0.5 rounded bg-accent-purple/20 text-accent-purple border border-accent-purple/20',
        orange: 'text-[10px] px-1.5 py-0.5 rounded bg-accent-orange/20 text-accent-orange border border-accent-orange/20',
        pink: 'text-[10px] px-1.5 py-0.5 rounded bg-accent-pink/20 text-accent-pink border border-accent-pink/20',
        yellow: 'text-[10px] px-1.5 py-0.5 rounded bg-accent-yellow/20 text-accent-yellow border border-accent-yellow/20',
        green: 'text-[10px] px-1.5 py-0.5 rounded bg-accent-green/20 text-accent-green border border-accent-green/20',
        muted: 'text-[10px] px-1.5 py-0.5 rounded bg-dark-600 text-gray-500 border border-dark-500',
    };

    const outlinedMap = {
        cyan: 'text-[10px] text-accent-cyan bg-accent-cyan/10 px-1.5 py-0.5 rounded border border-accent-cyan/30',
        yellow: 'text-[10px] text-accent-yellow bg-accent-yellow/10 px-1.5 py-0.5 rounded border border-accent-yellow/30',
        green: 'text-[10px] text-accent-green bg-accent-green/10 px-1.5 py-0.5 rounded border border-accent-green/30',
        pink: 'text-[10px] text-accent-pink bg-accent-pink/10 px-1.5 py-0.5 rounded border border-accent-pink/30',
        purple: 'text-[10px] text-accent-purple bg-accent-purple/10 px-1.5 py-0.5 rounded border border-accent-purple/30',
    };

    const source = style === 'outlined' ? outlinedMap : softMap;
    return source[tone] || softMap.muted;
}

function statusBadgeClasses(tone) {
    const map = {
        green: 'text-xs text-accent-green bg-accent-green/10 px-2 py-1 rounded-full',
        muted: 'text-xs text-gray-500 bg-dark-600 px-2 py-1 rounded-full',
        yellow: 'text-xs text-accent-yellow bg-accent-yellow/10 px-2 py-1 rounded-full',
        red: 'text-xs text-accent-red bg-accent-red/10 px-2 py-1 rounded-full',
        cyan: 'text-xs text-accent-cyan bg-accent-cyan/10 px-2 py-1 rounded-full',
    };

    return map[tone] || map.muted;
}

function textToneClasses(tone) {
    const map = {
        yellow: 'text-accent-yellow',
        green: 'text-accent-green',
        red: 'text-accent-red',
        cyan: 'text-accent-cyan',
        purple: 'text-accent-purple',
        muted: 'text-gray-500',
    };

    return map[tone] || map.muted;
}

function dotToneClasses(tone) {
    const map = {
        green: 'bg-accent-green',
        gray: 'bg-gray-500',
        yellow: 'bg-accent-yellow',
        red: 'bg-accent-red',
        cyan: 'bg-accent-cyan',
    };

    return map[tone] || map.gray;
}

function renderSvgIcon(iconName, className = 'w-6 h-6') {
    const iconMap = {
        'cloud-upload': `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"></path></svg>`,
        wechat: `<svg class="${className}" fill="currentColor" viewBox="0 0 24 24"><path d="M8.691 2.188C3.891 2.188 0 5.476 0 9.53c0 2.212 1.17 4.203 3.002 5.55a.59.59 0 01.213.665l-.39 1.48c-.019.07-.048.141-.048.213 0 .163.13.295.29.295a.326.326 0 00.167-.054l1.903-1.114a.864.864 0 01.717-.098 10.16 10.16 0 002.837.403c.276 0 .543-.027.811-.05-.857-2.578.157-4.972 1.932-6.446 1.703-1.415 3.882-1.98 5.853-1.838-.576-3.583-4.196-6.348-8.596-6.348z"></path></svg>`,
        zhihu: `<svg class="${className}" fill="currentColor" viewBox="0 0 24 24"><path d="M5.721 0C2.251 0 0 5.373 0 5.373s0 5.374 0 5.374S2.251 0 5.721 0z"></path></svg>`,
        document: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path></svg>`,
        csdn: `<svg class="${className}" fill="currentColor" viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2z"></path></svg>`,
        juejin: `<svg class="${className}" fill="currentColor" viewBox="0 0 24 24"><path d="M12 2l7 5-7 5-7-5 7-5zm7 10-7 5-7-5m14 5-7 5-7-5"></path></svg>`,
        'image-upload': `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"></path></svg>`,
        mail: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"></path></svg>`,
        tag: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z"></path></svg>`,
        clock: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>`,
        developer: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4"></path></svg>`,
        refresh: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path></svg>`,
        warning: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path></svg>`,
        search: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path></svg>`,
        download: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4-4m0 0l-4 4m4-4v12"></path></svg>`,
        star: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z"></path></svg>`,
        close: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path></svg>`,
        eye: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"></path></svg>`,
        upload: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"></path></svg>`,
        trash: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path></svg>`,
        check: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path></svg>`,
        clone: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2M10 18h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"></path></svg>`,
        chevron: `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path></svg>`,
    };

    return iconMap[iconName] || iconMap.document;
}

function renderStatItem(iconName, value) {
    return `
        <span class="flex items-center gap-1">
            ${renderSvgIcon(iconName, 'w-3.5 h-3.5')}
            ${escapeHtml(value)}
        </span>
    `;
}

function findInstalledPlugin(pluginId) {
    return pluginManagementState.pageData.installedSection.cards.find((card) => card.id === pluginId);
}

function findMarketplacePlugin(pluginId) {
    return pluginManagementState.pageData.marketplaceSection.cards.find((card) => card.id === pluginId);
}

function findPluginConfig(pluginId) {
    return pluginManagementState.pageData.pluginConfigs[pluginId];
}

function resetMarketplaceVisibleCount() {
    pluginManagementState.visibleCount = pluginManagementInitialVisibleCount();
}

function renderInstalledCard(card) {
    const topMeta = card.topMetaLabel
        ? `
            <div class="absolute top-3 right-3 flex items-center gap-2">
                <span class="text-xs ${textToneClasses(card.topMetaTone)}">${escapeHtml(card.topMetaLabel)}</span>
                <div class="w-2 h-2 ${dotToneClasses(card.statusDotTone)} rounded-full status-dot ${card.toggleActive ? 'animate-pulse' : ''}"></div>
            </div>
        `
        : `
            <div class="absolute top-3 right-3">
                <div class="w-2 h-2 ${dotToneClasses(card.statusDotTone)} rounded-full status-dot ${card.toggleActive ? 'animate-pulse' : ''}"></div>
            </div>
        `;

    return `
        <div
            class="bg-dark-700/50 rounded-xl p-4 border ${card.toggleActive ? 'border-accent-green/30 hover:border-accent-green/60' : 'border-dark-600 hover:border-accent-purple/30'} relative group transition-all cursor-pointer"
            data-action="open-config"
            data-plugin-id="${escapeHtml(card.configRef || card.id)}">
            ${topMeta}
            <div class="w-12 h-12 rounded-xl ${toneClasses(card.iconTone)} flex items-center justify-center mb-3">
                ${renderSvgIcon(card.icon, 'w-6 h-6')}
            </div>
            <h3 class="text-white font-medium mb-1">${escapeHtml(card.name)}</h3>
            <p class="text-xs text-gray-500 mb-3">${escapeHtml(card.summary)}</p>
            <div class="flex items-center justify-between">
                <span class="${statusBadgeClasses(card.statusTone)}">${escapeHtml(card.statusLabel)}</span>
                <button
                    type="button"
                    class="toggle-switch ${card.toggleActive ? 'active' : ''}"
                    data-action="toggle-installed"
                    data-plugin-id="${escapeHtml(card.id)}"
                    aria-label="toggle-${escapeHtml(card.id)}"></button>
            </div>
        </div>
    `;
}

function renderMarketplaceCard(card) {
    const badges = (card.badges || [])
        .map((badge) => `<span class="${badgeClasses(badge.tone, badge.style)}">${escapeHtml(badge.label)}</span>`)
        .join('');

    const actionContent = card.installed
        ? `
            <div class="flex gap-2">
                <button
                    type="button"
                    class="flex-1 py-2 rounded-lg bg-dark-700 text-gray-400 hover:text-white transition-all text-sm font-medium"
                    data-action="open-config"
                    data-plugin-id="${escapeHtml(card.configRef || card.id)}">
                    配置
                </button>
                <button
                    type="button"
                    class="px-3 py-2 rounded-lg bg-accent-red/20 text-accent-red hover:bg-accent-red/30 transition-all"
                    data-action="uninstall-marketplace"
                    data-plugin-id="${escapeHtml(card.id)}">
                    ${renderSvgIcon('trash', 'w-4 h-4')}
                </button>
            </div>
        `
        : `
            <button
                type="button"
                class="w-full py-2 rounded-lg bg-accent-purple/20 text-accent-purple hover:bg-accent-purple hover:text-white transition-all text-sm font-medium border border-accent-purple/30"
                data-action="install-marketplace"
                data-plugin-id="${escapeHtml(card.id)}">
                安装
            </button>
        `;

    return `
        <div class="plugin-card ${card.installed ? 'installed ' : ''}glass-panel rounded-xl p-5 relative glow-border">
            <div class="flex items-start gap-4 mb-4">
                <div class="w-14 h-14 rounded-xl ${toneClasses(card.iconTone)} flex items-center justify-center flex-shrink-0">
                    ${renderSvgIcon(card.icon, 'w-7 h-7')}
                </div>
                <div class="flex-1 min-w-0">
                    <div class="flex items-center gap-2 mb-1 flex-wrap">
                        <h3 class="text-white font-medium truncate">${escapeHtml(card.name)}</h3>
                        ${badges}
                    </div>
                    <p class="text-xs text-gray-500 line-clamp-2">${escapeHtml(card.description)}</p>
                </div>
            </div>
            <div class="flex items-center gap-4 text-xs text-gray-500 mb-4">
                ${renderStatItem('download', card.stats.downloadsText)}
                ${renderStatItem('star', card.stats.ratingText)}
                <span>${escapeHtml(card.stats.versionText)}</span>
            </div>
            ${actionContent}
        </div>
    `;
}

function filterMarketplaceCards() {
    const { search, category, sort } = pluginManagementState.filters;
    const keyword = search.trim().toLowerCase();
    let cards = [...pluginManagementState.pageData.marketplaceSection.cards];

    if (category !== 'all') {
        cards = cards.filter((card) => card.category === category);
    }

    if (keyword) {
        cards = cards.filter((card) => {
            const badgeText = (card.badges || []).map((badge) => badge.label).join(' ');
            const haystack = `${card.name} ${card.description} ${badgeText}`.toLowerCase();
            return haystack.includes(keyword);
        });
    }

    const sorters = {
        comprehensive: (left, right) => (right.stats.rating * 1000 + right.stats.downloads) - (left.stats.rating * 1000 + left.stats.downloads),
        updated: (left, right) => new Date(right.updatedAt) - new Date(left.updatedAt),
        downloads: (left, right) => right.stats.downloads - left.stats.downloads,
        rating: (left, right) => right.stats.rating - left.stats.rating,
    };

    cards.sort(sorters[sort] || sorters.comprehensive);
    return cards;
}

function renderMainContent() {
    const { page, summary, installedSection, marketplaceSection, developerCallout } = pluginManagementState.pageData;
    const filteredCards = filterMarketplaceCards();
    const visibleCards = filteredCards.slice(0, pluginManagementState.visibleCount);
    const hasMore = filteredCards.length > pluginManagementState.visibleCount;

    return `
        <header class="flex justify-between items-center mb-8">
            <div>
                <h1 class="text-3xl font-bold text-white mb-1">${escapeHtml(page.title)}</h1>
                <p class="text-gray-500 text-sm">${escapeHtml(page.subtitle)}</p>
            </div>
            <div class="flex items-center gap-4">
                <div class="glass-panel rounded-lg px-4 py-2 flex items-center gap-3">
                    <div class="w-2 h-2 bg-accent-green rounded-full status-dot animate-pulse"></div>
                    <span class="text-sm font-medium text-gray-300">${escapeHtml(`${summary.runningCount} 个插件运行中`)}</span>
                    <span class="text-xs text-gray-600 font-mono">${escapeHtml(`${summary.pendingUpdateCount} 个待更新`)}</span>
                </div>
                <button
                    type="button"
                    data-action="show-upload-modal"
                    class="glass-panel hover:bg-dark-700 text-gray-300 px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2 border border-dark-600 hover:border-accent-purple">
                    ${renderSvgIcon('upload', 'w-4 h-4')}
                    ${escapeHtml(page.installLocalLabel)}
                </button>
            </div>
        </header>

        <div class="glass-panel rounded-2xl p-6 mb-8 glow-border">
            <div class="flex justify-between items-center mb-6">
                <h2 class="text-lg font-semibold text-white flex items-center gap-2">
                    <span class="w-2 h-2 bg-accent-green rounded-full animate-pulse"></span>
                    ${escapeHtml(installedSection.title)}
                </h2>
                <div class="flex items-center gap-3">
                    <button
                        type="button"
                        data-action="refresh-plugins"
                        class="text-xs text-gray-500 hover:text-white transition-colors flex items-center gap-1">
                        ${renderSvgIcon('refresh', 'w-4 h-4')}
                        ${escapeHtml(page.checkUpdateLabel)}
                    </button>
                    <button type="button" class="text-xs text-accent-red hover:text-accent-red/80 transition-colors flex items-center gap-1">
                        ${renderSvgIcon('warning', 'w-4 h-4')}
                        ${escapeHtml(formatTemplate(installedSection.issueLabelTemplate, { count: summary.issueCount }))}
                    </button>
                </div>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                ${installedSection.cards.map(renderInstalledCard).join('')}
            </div>
        </div>

        <div class="glass-panel rounded-2xl p-6 glow-border">
            <div class="flex flex-wrap items-center justify-between gap-4 mb-6">
                <div class="flex items-center gap-4 flex-1">
                    <div class="relative flex-1 max-w-md">
                        <span class="w-4 h-4 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500">
                            ${renderSvgIcon('search', 'w-4 h-4')}
                        </span>
                        <input
                            type="text"
                            data-role="marketplace-search"
                            value="${escapeHtml(pluginManagementState.filters.search)}"
                            placeholder="${escapeHtml(marketplaceSection.searchPlaceholder)}"
                            class="search-input w-full bg-dark-700 border border-dark-600 rounded-xl pl-10 pr-4 py-2.5 text-sm text-gray-300 placeholder-gray-500 focus:outline-none focus:border-accent-purple transition-all">
                    </div>
                    <select
                        data-role="marketplace-sort"
                        class="bg-dark-700 border border-dark-600 rounded-xl px-4 py-2.5 text-sm text-gray-300 focus:outline-none focus:border-accent-purple">
                        ${marketplaceSection.sortOptions.map((option) => `
                            <option value="${escapeHtml(option.value)}" ${pluginManagementState.filters.sort === option.value ? 'selected' : ''}>${escapeHtml(option.label)}</option>
                        `).join('')}
                    </select>
                </div>
                <div class="flex items-center gap-2 flex-wrap">
                    ${marketplaceSection.categories.map((category) => `
                        <button
                            type="button"
                            data-action="set-category"
                            data-category-value="${escapeHtml(category.value)}"
                            class="category-pill ${pluginManagementState.filters.category === category.value ? 'active text-accent-purple' : 'text-gray-500 hover:text-gray-300'} px-4 py-2 rounded-full border border-dark-600 text-xs font-medium cursor-pointer">
                            ${escapeHtml(category.label)}
                        </button>
                    `).join('')}
                </div>
            </div>

            <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                ${visibleCards.length > 0
                    ? visibleCards.map(renderMarketplaceCard).join('')
                    : `<div class="glass-panel rounded-xl p-8 text-center text-gray-500 md:col-span-2 lg:col-span-3">${escapeHtml(page.emptyText)}</div>`}
            </div>

            ${hasMore ? `
                <div class="mt-8 text-center">
                    <button
                        type="button"
                        data-action="load-more-marketplace"
                        class="px-6 py-3 rounded-xl border border-dark-600 text-gray-400 hover:text-white hover:border-accent-purple transition-all text-sm">
                        ${escapeHtml(page.loadMoreLabel)}
                    </button>
                </div>
            ` : ''}
        </div>

        <div class="mt-8 glass-panel rounded-xl p-6 border-l-4 border-accent-cyan flex items-center justify-between">
            <div class="flex items-center gap-4">
                <div class="w-12 h-12 rounded-full bg-accent-cyan/20 flex items-center justify-center text-accent-cyan">
                    ${renderSvgIcon('developer', 'w-6 h-6')}
                </div>
                <div>
                    <div class="text-white font-medium">${escapeHtml(developerCallout.title)}</div>
                    <div class="text-sm text-gray-400">${escapeHtml(developerCallout.description)}</div>
                </div>
            </div>
            <div class="flex items-center gap-3">
                <button type="button" data-action="open-docs" class="px-4 py-2 rounded-lg bg-dark-700 hover:bg-dark-600 text-gray-300 text-sm transition-all">
                    ${escapeHtml(developerCallout.docLabel)}
                </button>
                <button type="button" data-action="create-plugin" class="px-4 py-2 rounded-lg bg-accent-cyan/20 text-accent-cyan hover:bg-accent-cyan/30 text-sm transition-all border border-accent-cyan/30">
                    ${escapeHtml(developerCallout.createLabel)}
                </button>
            </div>
        </div>
    `;
}

function renderConfigModal() {
    const configId = pluginManagementState.selectedConfigId;
    if (!configId) {
        pluginManagementElements.configModalSlot.innerHTML = '';
        return;
    }

    const config = findPluginConfig(configId);
    if (!config) {
        pluginManagementElements.configModalSlot.innerHTML = `
            <div class="text-center text-gray-400 py-8">暂无可展示的插件配置。</div>
        `;
        return;
    }

    const fieldHtml = (config.fields || []).map((field) => {
        const inputType = field.type === 'password' ? 'password' : 'text';
        const readonlyAttr = field.readonly ? 'readonly' : '';
        const suffixButton = field.type === 'password'
            ? `
                <button type="button" class="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-500 hover:text-white">
                    ${renderSvgIcon('eye', 'w-4 h-4')}
                </button>
            `
            : '';

        return `
            <div>
                <label class="block text-sm text-gray-400 mb-2">${escapeHtml(field.label)}</label>
                <div class="relative">
                    <input
                        type="${inputType}"
                        value="${escapeHtml(field.value)}"
                        data-config-field-id="${escapeHtml(field.id || field.label)}"
                        ${readonlyAttr}
                        class="w-full bg-dark-700 border border-dark-600 rounded-lg px-4 py-3 text-white ${field.type === 'password' ? 'pr-10' : ''} ${field.readonly ? 'font-mono text-sm' : 'text-sm'} focus:outline-none focus:border-accent-purple transition-all">
                    ${suffixButton}
                </div>
                ${field.hint ? `<p class="text-xs text-gray-500 mt-1">${escapeHtml(field.hint)}</p>` : ''}
            </div>
        `;
    }).join('');

    const toggleHtml = (config.toggles || []).map((toggle) => `
        <div class="flex items-center justify-between p-4 bg-dark-700/30 rounded-lg">
            <div>
                <div class="text-sm text-gray-300">${escapeHtml(toggle.label)}</div>
                <div class="text-xs text-gray-500">${escapeHtml(toggle.description)}</div>
            </div>
            <button
                type="button"
                class="toggle-switch ${toggle.active ? 'active' : ''}"
                data-action="toggle-config-switch"
                data-plugin-id="${escapeHtml(configId)}"
                data-setting-id="${escapeHtml(toggle.id)}"></button>
        </div>
    `).join('');

    pluginManagementElements.configModalSlot.innerHTML = `
        <div class="flex justify-between items-center mb-6">
            <div class="flex items-center gap-3">
                <div class="w-10 h-10 rounded-xl ${toneClasses(config.iconTone)} flex items-center justify-center">
                    ${renderSvgIcon(config.icon, 'w-5 h-5')}
                </div>
                <div>
                    <h3 class="text-xl font-bold text-white">${escapeHtml(config.title)}</h3>
                    <p class="text-xs text-gray-500">${escapeHtml(config.version)}</p>
                </div>
            </div>
            <button type="button" data-action="close-config-modal" class="text-gray-400 hover:text-white">
                ${renderSvgIcon('close', 'w-6 h-6')}
            </button>
        </div>

        <div class="space-y-6">
            ${fieldHtml}
            ${toggleHtml}

            <div class="border-t border-dark-600 pt-4">
                <button
                    type="button"
                    data-action="toggle-advanced-config"
                    class="text-sm text-accent-cyan hover:text-accent-cyan/80 flex items-center gap-1 mb-4">
                    ${renderSvgIcon('chevron', `w-4 h-4 transition-transform ${pluginManagementState.advancedExpanded ? 'rotate-0' : '-rotate-90'}`)}
                    高级设置
                </button>
                ${pluginManagementState.advancedExpanded ? `
                    <div class="code-block rounded-lg p-4 text-xs text-gray-400 overflow-x-auto">
                        <pre>${escapeHtml(JSON.stringify(config.advancedConfig, null, 2))}</pre>
                    </div>
                ` : ''}
            </div>
        </div>

        <div class="flex gap-3 mt-8 pt-6 border-t border-white/10 backdrop-blur-sm">
            <button
                type="button"
                data-action="uninstall-from-config"
                data-plugin-id="${escapeHtml(configId)}"
                class="group relative flex-1 px-5 py-3.5 rounded-xl border border-white/10 bg-dark-700/50 text-gray-400 hover:text-red-400 hover:border-red-500/30 hover:bg-red-500/5 transition-all duration-300 ease-out overflow-hidden">
                <span class="relative z-10 flex items-center justify-center gap-2 font-medium">
                    ${renderSvgIcon('trash', 'w-4 h-4')}
                    ${escapeHtml(config.dangerActionLabel)}
                </span>
            </button>

            <button
                type="button"
                data-action="save-plugin-config"
                data-plugin-id="${escapeHtml(configId)}"
                class="group relative flex-1 px-5 py-3.5 rounded-xl bg-gradient-to-r from-violet-600 to-fuchsia-600 text-white font-medium shadow-lg shadow-violet-500/25 hover:shadow-violet-500/40 hover:scale-[1.02] active:scale-[0.98] transition-all duration-300 ease-out overflow-hidden">
                <span class="relative z-10 flex items-center justify-center gap-2">
                    ${renderSvgIcon('check', 'w-4 h-4')}
                    ${escapeHtml(config.saveActionLabel)}
                </span>
            </button>
        </div>
    `;
}

function renderUploadModal() {
    const uploadModal = pluginManagementState.pageData.uploadModal;
    const dropzoneClass = pluginManagementState.isDraggingOver
        ? 'border-accent-purple bg-accent-purple/10'
        : 'border-dark-600 hover:border-accent-purple/50';

    pluginManagementElements.uploadModalSlot.innerHTML = `
        <div class="flex justify-between items-center mb-6">
            <h3 class="text-xl font-bold text-white">${escapeHtml(uploadModal.title)}</h3>
            <button type="button" data-action="close-upload-modal" class="text-gray-400 hover:text-white">
                ${renderSvgIcon('close', 'w-6 h-6')}
            </button>
        </div>

        <div
            id="uploadDropzone"
            class="border-2 border-dashed ${dropzoneClass} rounded-xl p-8 text-center transition-all cursor-pointer"
            data-action="trigger-upload-file">
            <div class="w-16 h-16 rounded-full bg-dark-700 flex items-center justify-center text-gray-500 mx-auto mb-4">
                ${renderSvgIcon('upload', 'w-8 h-8')}
            </div>
            <p class="text-gray-300 font-medium mb-1">${escapeHtml(uploadModal.dropzoneTitle)}</p>
            <p class="text-xs text-gray-500">${escapeHtml(uploadModal.dropzoneHint)}</p>
            <input type="file" data-role="upload-file-input" class="hidden" accept="${escapeHtml(uploadModal.accept)}">
        </div>

        <div id="uploadProgress" class="hidden mt-4">
            <div class="flex items-center justify-between mb-2">
                <span class="text-sm text-gray-400" id="uploadFileName"></span>
                <span class="text-xs text-gray-500" id="uploadProgressPercent"></span>
            </div>
            <div class="w-full bg-dark-700 rounded-full h-2">
                <div id="uploadProgressBar" class="bg-accent-purple h-2 rounded-full transition-all duration-300" style="width: 0%"></div>
            </div>
            <p class="text-xs text-gray-500 mt-2" id="uploadStatusText">准备上传...</p>
        </div>

        <div class="mt-6">
            <label class="block text-sm text-gray-400 mb-2">${escapeHtml(uploadModal.gitInstallLabel)}</label>
            <div class="flex gap-2">
                <input
                    type="text"
                    data-role="git-url"
                    value="${escapeHtml(pluginManagementState.uploadGitUrl)}"
                    placeholder="${escapeHtml(uploadModal.gitPlaceholder)}"
                    class="flex-1 bg-dark-700 border border-dark-600 rounded-lg px-4 py-3 text-white text-sm focus:outline-none focus:border-accent-purple transition-all">
                <button
                    type="button"
                    data-action="clone-plugin"
                    class="px-4 py-3 rounded-lg bg-accent-purple text-white hover:bg-accent-purple/80 transition-all">
                    ${escapeHtml(uploadModal.cloneLabel)}
                </button>
            </div>
        </div>

        <div class="flex gap-3 mt-6">
            <button
                type="button"
                data-action="close-upload-modal"
                class="flex-1 px-4 py-3 rounded-lg border border-dark-600 text-gray-400 hover:text-white hover:border-gray-500 transition-all">
                ${escapeHtml(uploadModal.cancelLabel)}
            </button>
        </div>
    `;

    // Bind drag events after rendering
    bindDropzoneEvents();
}

function openConfigModal(pluginId) {
    pluginManagementState.selectedConfigId = pluginId;
    pluginManagementState.advancedExpanded = true;
    renderConfigModal();
    pluginManagementElements.configModal.classList.remove('hidden');
    pluginManagementElements.configModal.classList.add('flex');
    setTimeout(() => {
        pluginManagementElements.configModalContent.classList.remove('scale-95', 'opacity-0');
        pluginManagementElements.configModalContent.classList.add('scale-100', 'opacity-100');
    }, 10);
}

function closeConfigModal() {
    pluginManagementElements.configModalContent.classList.remove('scale-100', 'opacity-100');
    pluginManagementElements.configModalContent.classList.add('scale-95', 'opacity-0');
    setTimeout(() => {
        pluginManagementElements.configModal.classList.add('hidden');
        pluginManagementElements.configModal.classList.remove('flex');
        pluginManagementState.selectedConfigId = null;
    }, 260);
}

function openUploadModal() {
    renderUploadModal();
    pluginManagementElements.uploadModal.classList.remove('hidden');
    pluginManagementElements.uploadModal.classList.add('flex');
    setTimeout(() => {
        pluginManagementElements.uploadModalContent.classList.remove('scale-95', 'opacity-0');
        pluginManagementElements.uploadModalContent.classList.add('scale-100', 'opacity-100');
    }, 10);
}

function closeUploadModal() {
    pluginManagementElements.uploadModalContent.classList.remove('scale-100', 'opacity-100');
    pluginManagementElements.uploadModalContent.classList.add('scale-95', 'opacity-0');
    setTimeout(() => {
        pluginManagementElements.uploadModal.classList.add('hidden');
        pluginManagementElements.uploadModal.classList.remove('flex');
    }, 260);
}

function rerenderPage() {
    pluginManagementElements.content.innerHTML = renderMainContent();
    pluginManagementElements.loading.classList.add('hidden');
    pluginManagementElements.error.classList.add('hidden');
    pluginManagementElements.content.classList.remove('hidden');
}

async function postPluginJson(endpoint, payload = {}) {
    const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            Accept: 'application/json',
        },
        body: JSON.stringify(payload),
    });
    const json = await response.json().catch(() => ({}));
    if (!response.ok || json.ok === false) {
        const message = json.error?.message || json.message || `HTTP ${response.status}`;
        throw new Error(message);
    }
    return json.data || json;
}

async function loadPluginManagementPageData(options = {}) {
    const { silent = false } = options;
    const endpoint = pluginManagementElements.root?.dataset.endpoint;

    if (!endpoint) {
        return;
    }

    if (!silent) {
        pluginManagementElements.loading.classList.remove('hidden');
        pluginManagementElements.error.classList.add('hidden');
        pluginManagementElements.content.classList.add('hidden');
    }

    try {
        const response = await fetch(endpoint, { headers: { Accept: 'application/json' } });
        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        const json = await response.json();
        // Handle both wrapped and direct response formats
        const data = json.data || json;
        pluginManagementState.pageData = cloneData(data);

        if (!pluginManagementState.visibleCount) {
            resetMarketplaceVisibleCount();
        }

        rerenderPage();
        renderConfigModal();
        renderUploadModal();
    } catch (error) {
        console.error('plugin management load failed', error);
        const message = pluginManagementState.pageData?.messages?.loadFailed || '插件管理数据加载失败，请稍后重试。';
        pluginManagementElements.loading.classList.add('hidden');
        pluginManagementElements.content.classList.add('hidden');
        pluginManagementElements.error.classList.remove('hidden');
        pluginManagementElements.error.innerHTML = `
            <div class="flex items-center gap-3 mb-3 text-accent-red">
                ${renderSvgIcon('warning', 'w-5 h-5')}
                <span class="font-medium">${escapeHtml(message)}</span>
            </div>
            <button
                type="button"
                data-action="refresh-plugins"
                class="px-4 py-2 rounded-lg bg-dark-700 text-gray-300 hover:text-white transition-all">
                重新加载
            </button>
        `;
    }
}

function removeInstalledBadge(card) {
    card.badges = (card.badges || []).filter((badge) => badge.label !== '已安装');
}

function ensureInstalledBadge(card) {
    if (!(card.badges || []).some((badge) => badge.label === '已安装')) {
        card.badges = [{ label: '已安装', tone: 'green', style: 'outlined' }, ...(card.badges || [])];
    }
}

function toggleInstalledPlugin(pluginId) {
    const card = findInstalledPlugin(pluginId);
    if (!card) {
        return;
    }

    card.toggleActive = !card.toggleActive;
    card.statusLabel = card.toggleActive ? '运行中' : '已停用';
    card.statusTone = card.toggleActive ? 'green' : 'muted';
    card.statusDotTone = card.toggleActive ? 'green' : 'gray';
    pluginManagementState.pageData.summary.runningCount += card.toggleActive ? 1 : -1;
    rerenderPage();
    notify(
        card.toggleActive ? pluginManagementState.pageData.messages.toggleOn : pluginManagementState.pageData.messages.toggleOff,
        card.toggleActive ? 'success' : 'warning',
    );
}

function installMarketplacePlugin(pluginId) {
    const card = findMarketplacePlugin(pluginId);
    if (!card || card.installed) {
        return;
    }

    card.installed = true;
    ensureInstalledBadge(card);
    pluginManagementState.pageData.summary.runningCount += 1;
    rerenderPage();
    notify(pluginManagementState.pageData.messages.installDone, 'success');
}

function uninstallMarketplacePlugin(pluginId, usePrompt = true) {
    const card = findMarketplacePlugin(pluginId);
    if (!card || !card.installed) {
        return;
    }

    const confirmText = formatTemplate(pluginManagementState.pageData.messages.uninstallConfirmTemplate, { name: card.name });
    if (usePrompt && !window.confirm(confirmText)) {
        return;
    }

    card.installed = false;
    removeInstalledBadge(card);
    pluginManagementState.pageData.summary.runningCount = Math.max(0, pluginManagementState.pageData.summary.runningCount - 1);
    rerenderPage();
    notify(formatTemplate(pluginManagementState.pageData.messages.uninstallDoneTemplate, { name: card.name }), 'warning');
}

function savePluginConfig() {
    notify(pluginManagementState.pageData.messages.saveConfigDone, 'success');
    closeConfigModal();
}

function uninstallFromConfig(pluginId) {
    const marketCard = findMarketplacePlugin(pluginId);
    if (marketCard?.installed) {
        uninstallMarketplacePlugin(pluginId, true);
        closeConfigModal();
        return;
    }

    const card = findInstalledPlugin(pluginId);
    if (!card) {
        closeConfigModal();
        return;
    }

    const confirmText = formatTemplate(pluginManagementState.pageData.messages.uninstallConfirmTemplate, { name: card.name });
    if (!window.confirm(confirmText)) {
        return;
    }

    pluginManagementState.pageData.installedSection.cards = pluginManagementState.pageData.installedSection.cards.filter((item) => item.id !== pluginId);
    if (card.toggleActive) {
        pluginManagementState.pageData.summary.runningCount = Math.max(0, pluginManagementState.pageData.summary.runningCount - 1);
    }
    rerenderPage();
    notify(formatTemplate(pluginManagementState.pageData.messages.uninstallDoneTemplate, { name: card.name }), 'warning');
    closeConfigModal();
}

async function toggleInstalledPlugin(pluginId) {
    const card = findInstalledPlugin(pluginId);
    if (!card) return;
    const nextActive = !card.toggleActive;
    const endpoint = `/api/plugins/${encodeURIComponent(pluginId)}/${nextActive ? 'enable' : 'disable'}`;
    try {
        await postPluginJson(endpoint);
        await loadPluginManagementPageData({ silent: true });
        notify(
            nextActive ? pluginManagementState.pageData.messages.toggleOn : pluginManagementState.pageData.messages.toggleOff,
            nextActive ? 'success' : 'warning',
        );
    } catch (error) {
        notify(error.message || '插件状态更新失败', 'error');
    }
}

async function installMarketplacePlugin(pluginId) {
    const card = findMarketplacePlugin(pluginId);
    if (!card || card.installed) return;
    try {
        await postPluginJson('/api/plugins/install-from-marketplace', { plugin_id: pluginId });
        await loadPluginManagementPageData({ silent: true });
        notify(pluginManagementState.pageData.messages.installDone, 'success');
    } catch (error) {
        notify(error.message || '插件安装失败', 'error');
    }
}

async function uninstallMarketplacePlugin(pluginId, usePrompt = true) {
    const card = findMarketplacePlugin(pluginId);
    if (!card || !card.installed) return;
    const confirmText = formatTemplate(pluginManagementState.pageData.messages.uninstallConfirmTemplate, { name: card.name });
    if (usePrompt && !window.confirm(confirmText)) return;
    try {
        await postPluginJson('/api/plugins/uninstall', { plugin_id: pluginId });
        await loadPluginManagementPageData({ silent: true });
        notify(formatTemplate(pluginManagementState.pageData.messages.uninstallDoneTemplate, { name: card.name }), 'warning');
    } catch (error) {
        notify(error.message || '插件卸载失败', 'error');
    }
}

async function savePluginConfig() {
    const pluginId = pluginManagementState.selectedConfigId;
    if (!pluginId) return;
    const configPayload = {};
    pluginManagementElements.configModalSlot
        .querySelectorAll('[data-config-field-id]')
        .forEach((input) => {
            configPayload[input.dataset.configFieldId] = input.value;
        });
    const config = findPluginConfig(pluginId);
    (config?.toggles || []).forEach((toggle) => {
        configPayload[toggle.id] = Boolean(toggle.active);
    });
    try {
        await postPluginJson(`/api/plugins/${encodeURIComponent(pluginId)}/config`, { config: configPayload });
        notify(pluginManagementState.pageData.messages.saveConfigDone, 'success');
        closeConfigModal();
    } catch (error) {
        notify(error.message || '配置保存失败', 'error');
    }
}

async function uninstallFromConfig(pluginId) {
    const marketCard = findMarketplacePlugin(pluginId);
    if (marketCard?.installed) {
        await uninstallMarketplacePlugin(pluginId, true);
        closeConfigModal();
        return;
    }
    const card = findInstalledPlugin(pluginId);
    if (!card) {
        closeConfigModal();
        return;
    }
    const confirmText = formatTemplate(pluginManagementState.pageData.messages.uninstallConfirmTemplate, { name: card.name });
    if (!window.confirm(confirmText)) return;
    try {
        await postPluginJson('/api/plugins/uninstall', { plugin_id: pluginId });
        await loadPluginManagementPageData({ silent: true });
        notify(formatTemplate(pluginManagementState.pageData.messages.uninstallDoneTemplate, { name: card.name }), 'warning');
        closeConfigModal();
    } catch (error) {
        notify(error.message || '插件卸载失败', 'error');
    }
}

function toggleConfigSetting(pluginId, settingId) {
    const config = findPluginConfig(pluginId);
    const setting = config?.toggles?.find((item) => item.id === settingId);
    if (!setting) {
        return;
    }

    setting.active = !setting.active;
    renderConfigModal();
}

function handleRootClick(event) {
    const target = event.target;

    const actionButton = target.closest('[data-action]');
    if (!actionButton) {
        return;
    }

    const action = actionButton.dataset.action;
    const pluginId = actionButton.dataset.pluginId;

    switch (action) {
        case 'show-upload-modal':
            openUploadModal();
            break;
        case 'refresh-plugins':
            loadPluginManagementPageData({ silent: true }).then(() => {
                if (pluginManagementState.pageData) {
                    notify(pluginManagementState.pageData.messages.refreshDone, 'success');
                }
            });
            break;
        case 'set-category':
            pluginManagementState.filters.category = actionButton.dataset.categoryValue || 'all';
            resetMarketplaceVisibleCount();
            rerenderPage();
            break;
        case 'load-more-marketplace':
            pluginManagementState.visibleCount += pluginManagementInitialVisibleCount();
            rerenderPage();
            break;
        case 'toggle-installed':
            event.stopPropagation();
            toggleInstalledPlugin(pluginId);
            break;
        case 'install-marketplace':
            installMarketplacePlugin(pluginId);
            break;
        case 'uninstall-marketplace':
            uninstallMarketplacePlugin(pluginId);
            break;
        case 'open-config':
            openConfigModal(pluginId);
            break;
        case 'open-docs':
            notify(pluginManagementState.pageData.messages.documentationHint, 'warning');
            break;
        case 'create-plugin':
            notify(pluginManagementState.pageData.messages.createHint, 'success');
            break;
        case 'close-config-modal':
            closeConfigModal();
            break;
        case 'toggle-advanced-config':
            pluginManagementState.advancedExpanded = !pluginManagementState.advancedExpanded;
            renderConfigModal();
            break;
        case 'toggle-config-switch':
            toggleConfigSetting(pluginId, actionButton.dataset.settingId);
            break;
        case 'save-plugin-config':
            savePluginConfig();
            break;
        case 'uninstall-from-config':
            uninstallFromConfig(pluginId);
            break;
        case 'close-upload-modal':
            closeUploadModal();
            break;
        case 'trigger-upload-file': {
            const input = pluginManagementElements.uploadModalSlot.querySelector('[data-role="upload-file-input"]');
            input?.click();
            break;
        }
        case 'clone-plugin':
            notify(pluginManagementState.pageData.messages.cloneStarted, 'success');
            break;
        default:
            break;
    }
}

function handleRootInput(event) {
    const target = event.target;

    if (target.matches('[data-role="marketplace-search"]')) {
        pluginManagementState.filters.search = target.value;
        resetMarketplaceVisibleCount();
        rerenderPage();
        const searchInput = pluginManagementElements.content.querySelector('[data-role="marketplace-search"]');
        if (searchInput) {
            searchInput.focus();
            const cursor = pluginManagementState.filters.search.length;
            searchInput.setSelectionRange(cursor, cursor);
        }
        return;
    }

    if (target.matches('[data-role="marketplace-sort"]')) {
        pluginManagementState.filters.sort = target.value;
        resetMarketplaceVisibleCount();
        rerenderPage();
        return;
    }

    if (target.matches('[data-role="git-url"]')) {
        pluginManagementState.uploadGitUrl = target.value;
    }
}

function handleRootChange(event) {
    const target = event.target;
    if (!target.matches('[data-role="upload-file-input"]')) {
        return;
    }

    const file = target.files?.[0];
    if (!file) {
        return;
    }

    // Reset input for re-upload
    target.value = '';
    processUploadFile(file);
}

function bindDropzoneEvents() {
    const dropzone = document.getElementById('uploadDropzone');
    if (!dropzone) {
        return;
    }

    dropzone.addEventListener('dragover', (event) => {
        event.preventDefault();
        event.stopPropagation();
        if (!pluginManagementState.isDraggingOver) {
            pluginManagementState.isDraggingOver = true;
            dropzone.classList.remove('border-dark-600', 'hover:border-accent-purple/50');
            dropzone.classList.add('border-accent-purple', 'bg-accent-purple/10');
        }
    });

    dropzone.addEventListener('dragleave', (event) => {
        event.preventDefault();
        event.stopPropagation();
        // Only trigger if actually leaving the dropzone
        if (!dropzone.contains(event.relatedTarget)) {
            pluginManagementState.isDraggingOver = false;
            dropzone.classList.remove('border-accent-purple', 'bg-accent-purple/10');
            dropzone.classList.add('border-dark-600', 'hover:border-accent-purple/50');
        }
    });

    dropzone.addEventListener('drop', (event) => {
        event.preventDefault();
        event.stopPropagation();
        pluginManagementState.isDraggingOver = false;
        dropzone.classList.remove('border-accent-purple', 'bg-accent-purple/10');
        dropzone.classList.add('border-dark-600', 'hover:border-accent-purple/50');

        const files = event.dataTransfer?.files;
        if (!files || files.length === 0) {
            return;
        }

        const file = files[0];
        processUploadFile(file);
    });
}

function processUploadFile(file) {
    const uploadModal = pluginManagementState.pageData.uploadModal;

    // Validate file extension
    const acceptTypes = uploadModal.accept || '.zip';
    const allowedExtensions = acceptTypes.split(',').map((ext) => ext.trim().toLowerCase());
    const fileExt = '.' + file.name.split('.').pop().toLowerCase();
    if (!allowedExtensions.includes(fileExt)) {
        notify(`不支持的文件格式，仅支持 ${acceptTypes} 文件。`, 'error');
        return;
    }

    uploadPluginFile(file);
}

async function uploadPluginFile(file, forceReplace = false) {
    if (pluginManagementState.uploadInProgress) {
        return;
    }
    pluginManagementState.uploadInProgress = true;

    // Show progress UI
    const progressSection = document.getElementById('uploadProgress');
    const fileNameEl = document.getElementById('uploadFileName');
    const progressPercentEl = document.getElementById('uploadProgressPercent');
    const progressBar = document.getElementById('uploadProgressBar');
    const statusText = document.getElementById('uploadStatusText');

    if (progressSection) {
        progressSection.classList.remove('hidden');
    }
    if (fileNameEl) {
        fileNameEl.textContent = file.name;
    }
    if (progressBar) {
        progressBar.style.width = '0%';
    }
    if (statusText) {
        statusText.textContent = '准备上传...';
    }

    const formData = new FormData();
    formData.append('file', file);
    if (forceReplace) {
        formData.append('replace', 'true');
    }

    try {
        const xhr = new XMLHttpRequest();

        const result = await new Promise((resolve, reject) => {
            xhr.upload.addEventListener('progress', (event) => {
                if (event.lengthComputable) {
                    const percent = Math.round((event.loaded / event.total) * 100);
                    if (progressBar) {
                        progressBar.style.width = percent + '%';
                    }
                    if (progressPercentEl) {
                        progressPercentEl.textContent = percent + '%';
                    }
                }
            });

            xhr.addEventListener('load', () => {
                console.log('[Plugin Upload] HTTP Status:', xhr.status, xhr.statusText);
                console.log('[Plugin Upload] Response:', xhr.responseText.substring(0, 500));

                if (xhr.status >= 200 && xhr.status < 300) {
                    try {
                        const response = JSON.parse(xhr.responseText);
                        resolve(response);
                    } catch (e) {
                        console.error('[Plugin Upload] JSON parse error:', e);
                        reject(new Error('服务器返回数据格式错误'));
                    }
                } else {
                    // HTTP error status
                    let errorMsg = `服务器错误 (${xhr.status})`;
                    try {
                        const errorResponse = JSON.parse(xhr.responseText);
                        errorMsg = errorResponse.message || errorResponse.error || errorMsg;
                    } catch {
                        // Use default error message
                    }
                    reject(new Error(errorMsg));
                }
            });

            xhr.addEventListener('error', (e) => {
                console.error('[Plugin Upload] Network error:', e);
                reject(new Error('网络错误，上传失败。请检查服务器是否运行中。'));
            });

            xhr.addEventListener('abort', () => {
                reject(new Error('上传已取消'));
            });

            xhr.open('POST', '/api/plugins/install');
            xhr.send(formData);
        });

        // Handle response
        const data = result.data !== undefined ? result.data : result;

        if (result.ok === false || result.error) {
            const errorMsg = data?.message || result.message || '安装失败';
            notify(errorMsg, 'error');
            if (statusText) {
                statusText.textContent = errorMsg;
            }
            return;
        }

        // Plugin already installed, ask user to confirm overwrite
        if (data?.status === 'conflict') {
            const overwrite = window.confirm(
                `插件「${data.plugin_name || data.plugin_id || file.name}」已安装。\n是否覆盖安装？`
            );
            if (overwrite) {
                pluginManagementState.uploadInProgress = false;
                await uploadPluginFile(file, true);
                return;
            }
            if (statusText) {
                statusText.textContent = '已取消安装';
            }
            return;
        }

        // Success
        if (statusText) {
            statusText.textContent = '安装成功！';
        }
        if (progressBar) {
            progressBar.style.width = '100%';
        }
        notify(data?.message || pluginManagementState.pageData.messages.installDone, 'success');

        // Refresh plugin list after a short delay
        setTimeout(() => {
            loadPluginManagementPageData({ silent: true });
            closeUploadModal();
        }, 800);
    } catch (error) {
        const errorMsg = error.message || '上传失败，请重试';
        if (statusText) {
            statusText.textContent = errorMsg;
        }
        notify(errorMsg, 'error');
    } finally {
        pluginManagementState.uploadInProgress = false;
    }
}

function registerPluginManagementEvents() {
    pluginManagementElements.root.addEventListener('click', handleRootClick);
    pluginManagementElements.root.addEventListener('input', handleRootInput);
    pluginManagementElements.configModalSlot.addEventListener('click', handleRootClick);
    pluginManagementElements.uploadModalSlot.addEventListener('click', handleRootClick);
    pluginManagementElements.uploadModalSlot.addEventListener('input', handleRootInput);
    pluginManagementElements.uploadModalSlot.addEventListener('change', handleRootChange);

    pluginManagementElements.configModal.addEventListener('click', (event) => {
        if (event.target === pluginManagementElements.configModal) {
            closeConfigModal();
        }
    });

    pluginManagementElements.uploadModal.addEventListener('click', (event) => {
        if (event.target === pluginManagementElements.uploadModal) {
            closeUploadModal();
        }
    });

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') {
            closeConfigModal();
            closeUploadModal();
        }
    });
}

async function initPluginManagementPage() {
    if (!pluginManagementElements.root) {
        return;
    }

    registerPluginManagementEvents();
    await loadPluginManagementPageData();
}

if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initPluginManagementPage);
} else {
    initPluginManagementPage();
}
