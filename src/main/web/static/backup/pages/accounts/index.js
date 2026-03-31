(() => {
    const state = {
        data: null,
        filters: {
            platform: 'all',
            status: 'all',
            search: '',
        },
        selectedAccounts: new Set(),
        addAccountTab: 'quota',
    };

    const root = document.getElementById('accounts-page');
    if (!root) {
        console.error('Accounts page root not found');
        return;
    }

    function init() {
        bindEvents();
        loadPageData();
    }

    function bindEvents() {
        root.addEventListener('click', handleClick);
        root.addEventListener('input', handleInput);
        root.addEventListener('change', handleChange);

        document.getElementById('addAccountModal')?.addEventListener('click', (e) => {
            if (e.target.id === 'addAccountModal') closeAddModal();
        });

        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') closeAddModal();
        });
    }

    async function loadPageData() {
        showLoading();

        try {
            const response = await fetchJson('/api/accounts/page-data');
            if (!response.ok) {
                throw new Error(response.message || 'Failed to load account data');
            }
            state.data = response.data;
            renderPage();
        } catch (error) {
            showError(error);
        }
    }

    function showLoading() {
        const loadingEl = root.querySelector('[data-page-loading]');
        const errorEl = root.querySelector('[data-page-error]');
        const contentEl = root.querySelector('[data-page-content]');

        if (loadingEl) loadingEl.classList.remove('hidden');
        if (errorEl) errorEl.classList.add('hidden');
        if (contentEl) contentEl.innerHTML = '';
    }

    function showError(error) {
        const loadingEl = root.querySelector('[data-page-loading]');
        const errorEl = root.querySelector('[data-page-error]');
        const contentEl = root.querySelector('[data-page-content]');
        const messageEl = root.querySelector('[data-error-message]');

        if (loadingEl) loadingEl.classList.add('hidden');
        if (errorEl) {
            errorEl.classList.remove('hidden');
            if (messageEl) {
                messageEl.textContent = error instanceof Error ? error.message : '未知错误';
            }
        }
        if (contentEl) contentEl.innerHTML = '';
    }

    function renderPage() {
        const contentEl = root.querySelector('[data-page-content]');
        if (!contentEl) return;

        const loadingEl = root.querySelector('[data-page-loading]');
        const errorEl = root.querySelector('[data-page-error]');

        if (loadingEl) loadingEl.classList.add('hidden');
        if (errorEl) errorEl.classList.add('hidden');

        contentEl.innerHTML = buildMainContent();
    }

    function buildMainContent() {
        const { page, headerSummary, filters, table, pagination, securityNotice } = state.data;
        const filteredAccounts = filterAccounts();

        return `
            <main class="ml-64 p-8 max-w-[1400px]">
                <header class="flex justify-between items-center mb-8">
                    <div>
                        <h1 class="text-3xl font-bold text-white mb-1">${escapeHtml(page.title)}</h1>
                        <p class="text-gray-500 text-sm">${escapeHtml(page.subtitle)}</p>
                    </div>
                    <button
                        type="button"
                        data-action="open-add-modal"
                        class="bg-accent-purple hover:bg-accent-purple/80 text-white px-6 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2">
                        ${renderIcon('plus', 'w-4 h-4')}
                        添加新账号
                    </button>
                </header>

                <div class="grid grid-cols-3 gap-4 mb-8">
                    ${headerSummary.items.map(item => `
                        <div class="glass-panel rounded-xl p-4 flex items-center gap-4">
                            <div class="w-10 h-10 rounded-full ${statusDotClasses(item.tone)} ${item.pulse ? 'animate-pulse' : ''} flex items-center justify-center">
                                <div class="w-2 h-2 ${statusDotBgClasses(item.tone)} rounded-full"></div>
                            </div>
                            <div>
                                <div class="text-2xl font-bold text-white">${getSummaryCount(item.statusKey)}</div>
                                <div class="text-xs text-gray-500">${item.suffix}</div>
                            </div>
                        </div>
                    `).join('')}
                </div>

                <div class="glass-panel rounded-2xl p-6">
                    <div class="flex flex-wrap items-center justify-between gap-4 mb-6">
                        <div class="flex items-center gap-4">
                            <div class="relative">
                                <span class="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">
                                    ${renderIcon('search', 'w-4 h-4')}
                                </span>
                                <input
                                    type="text"
                                    data-role="search-input"
                                    value="${escapeHtml(state.filters.search)}"
                                    placeholder="${escapeHtml(page.searchPlaceholder)}"
                                    class="w-64 bg-dark-700 border border-dark-600 rounded-xl pl-10 pr-4 py-2.5 text-sm text-gray-300 focus:outline-none focus:border-accent-purple">
                            </div>
                            <select
                                data-role="platform-filter"
                                class="bg-dark-700 border border-dark-600 rounded-xl px-4 py-2.5 text-sm text-gray-300 focus:outline-none">
                                <option value="all">${escapeHtml(filters.platformAllLabel)}</option>
                                ${state.data.platformCatalog.items.map(platform => `
                                    <option value="${escapeAttr(platform.id)}" ${state.filters.platform === platform.id ? 'selected' : ''}>
                                        ${escapeHtml(platform.name)}
                                    </option>
                                `).join('')}
                            </select>
                            <select
                                data-role="status-filter"
                                class="bg-dark-700 border border-dark-600 rounded-xl px-4 py-2.5 text-sm text-gray-300 focus:outline-none">
                                ${filters.statusOptions.map(option => `
                                    <option value="${escapeAttr(option.value)}" ${state.filters.status === option.value ? 'selected' : ''}>
                                        ${escapeHtml(option.label)}
                                    </option>
                                `).join('')}
                            </select>
                        </div>
                        <div class="flex items-center gap-2">
                            <label class="flex items-center gap-2 text-sm text-gray-400 cursor-pointer">
                                <input type="checkbox" data-role="select-all" class="rounded bg-dark-600 border-dark-500">
                                ${escapeHtml(page.selectAllLabel)}
                            </label>
                        </div>
                    </div>

                    <div class="overflow-x-auto">
                        <table class="w-full">
                            <thead>
                                <tr class="text-left text-sm text-gray-500 border-b border-dark-600">
                                    ${table.columns.map(col => `
                                        <th class="pb-3 ${col.width}">${escapeHtml(col.label)}</th>
                                    `).join('')}
                                </tr>
                            </thead>
                            <tbody>
                                ${filteredAccounts.length > 0 ? filteredAccounts.map(account => renderAccountRow(account)).join('') : `
                                    <tr>
                                        <td colspan="${table.columns.length}" class="py-8 text-center text-gray-500">
                                            ${escapeHtml(page.emptyText)}
                                        </td>
                                    </tr>
                                `}
                            </tbody>
                        </table>
                    </div>

                    <div class="flex items-center justify-between mt-6 pt-4 border-t border-dark-600">
                        <div class="text-sm text-gray-500">
                            显示 ${filteredAccounts.length} 个账号
                        </div>
                        <div class="flex items-center gap-2">
                            <button class="px-3 py-1.5 rounded-lg text-sm text-gray-400 hover:text-white disabled:opacity-50" disabled>
                                ${escapeHtml(pagination.prevLabel)}
                            </button>
                            <button class="px-3 py-1.5 rounded-lg text-sm text-gray-400 hover:text-white disabled:opacity-50" disabled>
                                ${escapeHtml(pagination.nextLabel)}
                            </button>
                        </div>
                    </div>
                </div>

                <div class="mt-6 glass-panel rounded-xl p-4 border-l-4 border-accent-yellow flex items-center justify-between">
                    <div class="flex items-center gap-3">
                        ${renderIcon('alert', 'w-5 h-5 text-accent-yellow')}
                        <div>
                            <div class="text-white font-medium text-sm">${escapeHtml(securityNotice.title)}</div>
                            <div class="text-xs text-gray-500">${securityNotice.items.join(' • ')}</div>
                        </div>
                    </div>
                    <button type="button" data-action="security-check" class="text-sm text-accent-cyan hover:text-accent-cyan/80">
                        ${escapeHtml(securityNotice.actionLabel)}
                    </button>
                </div>
            </main>
        `;
    }

    function renderAccountRow(account) {
        const isSelected = state.selectedAccounts.has(account.id);
        const platform = state.data.platformCatalog.items.find(p => p.id === account.platformId) || {};

        return `
            <tr class="border-b border-dark-600/50 hover:bg-dark-700/30 transition-all" data-account-id="${escapeAttr(account.id)}">
                <td class="py-4">
                    <input
                        type="checkbox"
                        data-role="select-account"
                        data-account-id="${escapeAttr(account.id)}"
                        ${isSelected ? 'checked' : ''}
                        class="rounded bg-dark-600 border-dark-500">
                </td>
                <td class="py-4">
                    <div class="flex items-center gap-3">
                        <div class="w-10 h-10 rounded-lg ${account.avatarClass} flex items-center justify-center text-white font-medium">
                            ${escapeHtml(account.avatarText)}
                        </div>
                        <div>
                            <div class="text-white font-medium">${escapeHtml(account.name)}</div>
                            <div class="text-xs text-gray-500">${escapeHtml(account.handle)}</div>
                        </div>
                    </div>
                </td>
                <td class="py-4">
                    <div class="flex items-center gap-2">
                        <div class="w-8 h-8 rounded-full ${platform.avatarClass || 'bg-dark-600'} flex items-center justify-center text-white text-xs">
                            ${escapeHtml(platform.symbol || platform.shortName?.[0] || '?')}
                        </div>
                        <span class="text-sm text-gray-300">${escapeHtml(platform.shortName || platform.name)}</span>
                    </div>
                </td>
                <td class="py-4">
                    <span class="text-xs ${statusBadgeClasses(account.statusTone)} flex items-center gap-1">
                        <span class="w-1.5 h-1.5 ${statusDotBgClasses(account.statusTone)} rounded-full ${account.statusPulse ? 'animate-pulse' : ''}"></span>
                        ${escapeHtml(account.statusLabel)}
                    </span>
                </td>
                <td class="py-4">
                    <span class="text-xs ${account.priorityClass}">${escapeHtml(account.priorityLabel)}</span>
                </td>
                <td class="py-4">
                    <div class="flex items-center gap-1 flex-wrap">
                        ${(account.tags || []).map(tag => `
                            <span class="text-xs ${tag.className}">${escapeHtml(tag.label)}</span>
                        `).join('')}
                    </div>
                </td>
                <td class="py-4">
                    <div class="w-24">
                        <div class="flex items-center justify-between text-xs mb-1">
                            <span class="text-gray-500">${account.monthlyPublished.text}</span>
                            <span class="text-white">${account.monthlyPublished.percent}%</span>
                        </div>
                        <div class="h-1.5 bg-dark-600 rounded-full overflow-hidden">
                            <div class="h-full ${account.monthlyPublished.barClass}" style="width: ${account.monthlyPublished.percent}%"></div>
                        </div>
                    </div>
                </td>
                <td class="py-4">
                    <div class="w-24">
                        <div class="flex items-center justify-between text-xs mb-1">
                            <span class="text-gray-500">${account.quota.valueText}</span>
                            <span class="text-white">${account.quota.percent}%</span>
                        </div>
                        <div class="h-1.5 bg-dark-600 rounded-full overflow-hidden">
                            <div class="h-full ${account.quota.barClass}" style="width: ${account.quota.percent}%"></div>
                        </div>
                    </div>
                </td>
                <td class="py-4">
                    <span class="text-sm ${account.lastSyncClass}">${escapeHtml(account.lastSyncText)}</span>
                </td>
                <td class="py-4">
                    <div class="flex items-center gap-2">
                        <button
                            type="button"
                            data-action="sync-account"
                            data-account-id="${escapeAttr(account.id)}"
                            class="p-1.5 rounded-lg hover:bg-dark-700 transition-all ${account.secondaryAction?.toneClass || 'text-gray-400'}">
                            ${renderIcon('refresh', 'w-4 h-4')}
                        </button>
                        <div class="relative">
                            <button
                                type="button"
                                data-action="open-menu"
                                data-account-id="${escapeAttr(account.id)}"
                                class="p-1.5 rounded-lg hover:bg-dark-700 transition-all text-gray-400">
                                ${renderIcon('more', 'w-4 h-4')}
                            </button>
                        </div>
                    </div>
                </td>
            </tr>
        `;
    }

    function filterAccounts() {
        let accounts = [...state.data.table.accounts];

        if (state.filters.platform !== 'all') {
            accounts = accounts.filter(a => a.platformId === state.filters.platform);
        }

        if (state.filters.status !== 'all') {
            accounts = accounts.filter(a => a.statusCode === state.filters.status);
        }

        if (state.filters.search) {
            const keyword = state.filters.search.toLowerCase();
            accounts = accounts.filter(a => {
                return a.name.toLowerCase().includes(keyword) ||
                       a.handle.toLowerCase().includes(keyword);
            });
        }

        return accounts;
    }

    function getSummaryCount(statusKey) {
        if (statusKey === 'total') return state.data.table.accounts.length;
        return state.data.table.accounts.filter(a => a.statusCode === statusKey).length;
    }

    function handleClick(event) {
        const target = event.target;
        const retryBtn = target.closest('[data-retry-btn]');
        if (retryBtn) {
            event.preventDefault();
            loadPageData();
            return;
        }

        const actionButton = target.closest('[data-action]');
        if (!actionButton) return;

        const action = actionButton.dataset.action;
        const accountId = actionButton.dataset.accountId;

        switch (action) {
            case 'open-add-modal':
                openAddModal();
                break;
            case 'sync-account':
                syncAccount(accountId);
                break;
            case 'open-menu':
                // Open dropdown menu (not implemented in this version)
                break;
            case 'security-check':
                showToast('安全检查功能即将开放', 'info');
                break;
        }
    }

    function handleInput(event) {
        const target = event.target;
        if (target.matches('[data-role="search-input"]')) {
            state.filters.search = target.value;
            renderPage();
        }
    }

    function handleChange(event) {
        const target = event.target;
        if (target.matches('[data-role="select-all"]')) {
            const filteredAccounts = filterAccounts();
            if (target.checked) {
                filteredAccounts.forEach(a => state.selectedAccounts.add(a.id));
            } else {
                state.selectedAccounts.clear();
            }
            renderPage();
        }
        if (target.matches('[data-role="select-account"]')) {
            const accountId = target.dataset.accountId;
            if (target.checked) {
                state.selectedAccounts.add(accountId);
            } else {
                state.selectedAccounts.delete(accountId);
            }
        }
        if (target.matches('[data-role="platform-filter"]')) {
            state.filters.platform = target.value;
            state.selectedAccounts.clear();
            renderPage();
        }
        if (target.matches('[data-role="status-filter"]')) {
            state.filters.status = target.value;
            state.selectedAccounts.clear();
            renderPage();
        }
    }

    function syncAccount(accountId) {
        showToast('正在同步账号...', 'info');
        setTimeout(() => {
            showToast('账号同步成功', 'success');
        }, 1000);
    }

    function openAddModal() {
        const { addModal } = state.data;
        const slot = document.getElementById('addAccountModalSlot');
        const modal = document.getElementById('addAccountModal');
        const content = document.getElementById('addAccountModalContent');

        slot.innerHTML = `
            <div class="p-6">
                <div class="flex justify-between items-center mb-6">
                    <div>
                        <h3 class="text-xl font-bold text-white">${escapeHtml(addModal.title)}</h3>
                        <p class="text-sm text-gray-500">${escapeHtml(addModal.subtitle)}</p>
                    </div>
                    <button type="button" data-action="close-add-modal" class="text-gray-400 hover:text-white">
                        ${renderIcon('close', 'w-6 h-6')}
                    </button>
                </div>

                <div class="border-b border-dark-600 mb-6">
                    <div class="flex gap-6">
                        ${addModal.tabs.map(tab => `
                            <button
                                type="button"
                                data-action="switch-tab"
                                data-tab="${escapeAttr(tab.id)}"
                                class="pb-3 text-sm font-medium transition-all ${state.addAccountTab === tab.id ? 'text-accent-purple border-b-2 border-accent-purple' : 'text-gray-500 hover:text-gray-300'}">
                                ${escapeHtml(tab.label)}
                            </button>
                        `).join('')}
                    </div>
                </div>

                <div class="space-y-4">
                    <div>
                        <label class="block text-sm text-gray-400 mb-2">${escapeHtml(addModal.platformSearchPlaceholder)}</label>
                        <select class="w-full bg-dark-700 border border-dark-600 rounded-lg px-4 py-3 text-white text-sm focus:outline-none focus:border-accent-purple">
                            ${state.data.platformCatalog.items.map(p => `
                                <option value="${escapeAttr(p.id)}">${escapeHtml(p.name)}</option>
                            `).join('')}
                        </select>
                    </div>

                    <div>
                        <label class="block text-sm text-gray-400 mb-2">${escapeHtml(addModal.accountNameLabel)}</label>
                        <input
                            type="text"
                            placeholder="${escapeHtml(addModal.accountNamePlaceholder)}"
                            class="w-full bg-dark-700 border border-dark-600 rounded-lg px-4 py-3 text-white text-sm focus:outline-none focus:border-accent-purple">
                    </div>

                    <div>
                        <label class="block text-sm text-gray-400 mb-2">${escapeHtml(addModal.accountHandleLabel)}</label>
                        <input
                            type="text"
                            placeholder="${escapeHtml(addModal.accountHandlePlaceholder)}"
                            class="w-full bg-dark-700 border border-dark-600 rounded-lg px-4 py-3 text-white text-sm focus:outline-none focus:border-accent-purple">
                    </div>

                    <div>
                        <label class="block text-sm text-gray-400 mb-2">${escapeHtml(addModal.authorNameLabel)}</label>
                        <input
                            type="text"
                            placeholder="${escapeHtml(addModal.authorNamePlaceholder)}"
                            class="w-full bg-dark-700 border border-dark-600 rounded-lg px-4 py-3 text-white text-sm focus:outline-none focus:border-accent-purple">
                    </div>

                    <div>
                        <label class="block text-sm text-gray-400 mb-2">${escapeHtml(addModal.tagsLabel)}</label>
                        <input
                            type="text"
                            placeholder="${escapeHtml(addModal.tagInputPlaceholder)}"
                            class="w-full bg-dark-700 border border-dark-600 rounded-lg px-4 py-3 text-white text-sm focus:outline-none focus:border-accent-purple">
                    </div>
                </div>

                <div class="flex items-center justify-between mt-8 pt-6 border-t border-dark-600">
                    <label class="flex items-center gap-2 text-sm text-gray-400 cursor-pointer">
                        <input type="checkbox" class="rounded bg-dark-600 border-dark-500 text-accent-purple">
                        ${escapeHtml(addModal.footer.enableAfterCreateLabel)}
                    </label>
                    <div class="flex gap-3">
                        <button
                            type="button"
                            data-action="close-add-modal"
                            class="px-6 py-3 rounded-lg border border-dark-600 text-gray-400 hover:text-white transition-all">
                            ${escapeHtml(addModal.footer.cancelLabel)}
                        </button>
                        <button
                            type="button"
                            data-action="save-account"
                            class="px-6 py-3 rounded-lg bg-accent-purple text-white hover:bg-accent-purple/80 transition-all">
                            ${escapeHtml(addModal.footer.submitLabel)}
                        </button>
                    </div>
                </div>
            </div>
        `;

        modal?.classList.remove('hidden');
        modal?.classList.add('flex');
        setTimeout(() => {
            content?.classList.remove('scale-95', 'opacity-0');
            content?.classList.add('scale-100', 'opacity-100');
        }, 10);
    }

    function closeAddModal() {
        const modal = document.getElementById('addAccountModal');
        const content = document.getElementById('addAccountModalContent');
        content?.classList.remove('scale-100', 'opacity-100');
        content?.classList.add('scale-95', 'opacity-0');
        setTimeout(() => {
            modal?.classList.add('hidden');
            modal?.classList.remove('flex');
        }, 260);
    }

    // Helper functions
    function statusBadgeClasses(tone) {
        return `bg-accent-${tone}/10 text-accent-${tone} px-2 py-1 rounded-full text-xs`;
    }

    function statusDotClasses(tone) {
        return `bg-accent-${tone}/20`;
    }

    function statusDotBgClasses(tone) {
        return `bg-accent-${tone}`;
    }

    function renderIcon(name, className = 'w-5 h-5') {
        const paths = {
            plus: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"></path>',
            search: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>',
            refresh: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>',
            more: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 5v.01M12 12v.01M12 19v.01M12 6a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2z"></path>',
            alert: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path>',
            close: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>',
        };
        return `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24">${paths[name] || paths.search}</svg>`;
    }

    function showToast(message, type = 'success') {
        const bgClass = { success: 'bg-accent-green/90', error: 'bg-accent-red/90', info: 'bg-accent-cyan/90' }[type] || 'bg-accent-green/90';
        const toast = document.createElement('div');
        toast.className = `fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg transform transition-all duration-300 translate-x-full ${bgClass} text-white max-w-sm`;
        toast.innerHTML = `
            <div class="flex items-center gap-2">
                <span class="text-sm font-medium">${escapeHtml(message)}</span>
            </div>
        `;
        document.body.appendChild(toast);
        setTimeout(() => toast.classList.remove('translate-x-full'), 30);
        setTimeout(() => {
            toast.classList.add('translate-x-full');
            setTimeout(() => toast.remove(), 300);
        }, 2600);
    }

    async function fetchJson(url, options = {}) {
        const response = await fetch(url, options);
        if (!response.ok) {
            throw new Error(`请求失败：${response.status}`);
        }
        return response.json();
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
        return escapeHtml(value);
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
