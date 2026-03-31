(() => {
    const state = {
        data: null,
        filters: {
            category: 'all',
            search: '',
            sort: 'comprehensive',
        },
        visibleCount: 6,
        selectedConfigId: null,
        uploadGitUrl: '',
        advancedExpanded: true,
    };

    const root = document.getElementById('plugin-management-page');
    if (!root) {
        console.error('Plugin management page root not found');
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

        // Modal backdrop clicks
        document.getElementById('configModal')?.addEventListener('click', (e) => {
            if (e.target.id === 'configModal') closeConfigModal();
        });
        document.getElementById('uploadModal')?.addEventListener('click', (e) => {
            if (e.target.id === 'uploadModal') closeUploadModal();
        });

        // Escape key to close modals
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                closeConfigModal();
                closeUploadModal();
            }
        });
    }

    async function loadPageData() {
        showLoading();

        try {
            const response = await fetchJson('/api/plugins/page-data');
            if (!response.ok) {
                throw new Error(response.message || 'Failed to load plugin data');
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
        const { page, summary, installedSection, marketplaceSection, developerCallout } = state.data;
        const filteredCards = filterMarketplaceCards();
        const visibleCards = filteredCards.slice(0, state.visibleCount);
        const hasMore = filteredCards.length > state.visibleCount;

        return `
            <main class="ml-64 p-8 max-w-[1400px]">
                <header class="flex justify-between items-center mb-8">
                    <div>
                        <h1 class="text-3xl font-bold text-white mb-1">${escapeHtml(page.title)}</h1>
                        <p class="text-gray-500 text-sm">${escapeHtml(page.subtitle)}</p>
                    </div>
                    <div class="flex items-center gap-4">
                        <div class="glass-panel rounded-lg px-4 py-2 flex items-center gap-3">
                            <div class="w-2 h-2 bg-accent-green rounded-full animate-pulse"></div>
                            <span class="text-sm font-medium text-gray-300">${summary.runningCount} 个插件运行中</span>
                            <span class="text-xs text-gray-600">${summary.pendingUpdateCount} 个待更新</span>
                        </div>
                        <button
                            type="button"
                            data-action="show-upload-modal"
                            class="glass-panel hover:bg-dark-700 text-gray-300 px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2 border border-dark-600">
                            ${renderIcon('upload', 'w-4 h-4')}
                            ${escapeHtml(page.installLocalLabel)}
                        </button>
                    </div>
                </header>

                <div class="glass-panel rounded-2xl p-6 mb-8">
                    <div class="flex justify-between items-center mb-6">
                        <h2 class="text-lg font-semibold text-white flex items-center gap-2">
                            <span class="w-2 h-2 bg-accent-green rounded-full animate-pulse"></span>
                            ${escapeHtml(installedSection.title)}
                        </h2>
                        <button
                            type="button"
                            data-action="refresh-plugins"
                            class="text-xs text-gray-500 hover:text-white transition-colors flex items-center gap-1">
                            ${renderIcon('refresh', 'w-4 h-4')}
                            ${escapeHtml(page.checkUpdateLabel)}
                        </button>
                    </div>

                    <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                        ${installedSection.cards.map(renderInstalledCard).join('')}
                    </div>
                </div>

                <div class="glass-panel rounded-2xl p-6">
                    <div class="flex flex-wrap items-center justify-between gap-4 mb-6">
                        <div class="flex items-center gap-4 flex-1">
                            <div class="relative flex-1 max-w-md">
                                <span class="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">
                                    ${renderIcon('search', 'w-4 h-4')}
                                </span>
                                <input
                                    type="text"
                                    data-role="marketplace-search"
                                    value="${escapeHtml(state.filters.search)}"
                                    placeholder="${escapeHtml(marketplaceSection.searchPlaceholder)}"
                                    class="w-full bg-dark-700 border border-dark-600 rounded-xl pl-10 pr-4 py-2.5 text-sm text-gray-300 focus:outline-none focus:border-accent-purple">
                            </div>
                            <select
                                data-role="marketplace-sort"
                                class="bg-dark-700 border border-dark-600 rounded-xl px-4 py-2.5 text-sm text-gray-300 focus:outline-none">
                                ${marketplaceSection.sortOptions.map((option) => `
                                    <option value="${escapeAttr(option.value)}" ${state.filters.sort === option.value ? 'selected' : ''}>
                                        ${escapeHtml(option.label)}
                                    </option>
                                `).join('')}
                            </select>
                        </div>
                        <div class="flex items-center gap-2 flex-wrap">
                            ${marketplaceSection.categories.map((category) => `
                                <button
                                    type="button"
                                    data-action="set-category"
                                    data-category-value="${escapeAttr(category.value)}"
                                    class="px-4 py-2 rounded-full border text-xs font-medium transition-all ${
                                        state.filters.category === category.value
                                            ? 'border-accent-purple text-accent-purple bg-accent-purple/10'
                                            : 'border-dark-600 text-gray-500 hover:text-gray-300'
                                    }">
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
                            ${renderIcon('developer', 'w-6 h-6')}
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
            </main>
        `;
    }

    function renderInstalledCard(card) {
        return `
            <div
                class="bg-dark-700/50 rounded-xl p-4 border ${card.toggleActive ? 'border-accent-green/30' : 'border-dark-600'} relative group transition-all cursor-pointer"
                data-action="open-config"
                data-plugin-id="${escapeAttr(card.configRef || card.id)}">
                <div class="absolute top-3 right-3 flex items-center gap-2">
                    ${card.topMetaLabel ? `<span class="text-xs text-accent-purple">${escapeHtml(card.topMetaLabel)}</span>` : ''}
                    <div class="w-2 h-2 ${card.toggleActive ? 'bg-accent-green' : 'bg-gray-500'} rounded-full ${card.toggleActive ? 'animate-pulse' : ''}"></div>
                </div>
                <div class="w-12 h-12 rounded-xl ${toneClasses(card.iconTone)} flex items-center justify-center mb-3">
                    ${renderIcon(card.icon, 'w-6 h-6')}
                </div>
                <h3 class="text-white font-medium mb-1">${escapeHtml(card.name)}</h3>
                <p class="text-xs text-gray-500 mb-3">${escapeHtml(card.summary)}</p>
                <div class="flex items-center justify-between">
                    <span class="text-xs ${statusBadgeClasses(card.statusTone)}">${escapeHtml(card.statusLabel)}</span>
                    <button
                        type="button"
                        class="toggle-switch ${card.toggleActive ? 'active' : ''}"
                        data-action="toggle-installed"
                        data-plugin-id="${escapeAttr(card.id)}">
                    </button>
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
                        class="flex-1 py-2 rounded-lg bg-dark-700 text-gray-400 hover:text-white transition-all text-sm"
                        data-action="open-config"
                        data-plugin-id="${escapeAttr(card.configRef || card.id)}">
                        配置
                    </button>
                    <button
                        type="button"
                        class="px-3 py-2 rounded-lg bg-accent-red/20 text-accent-red hover:bg-accent-red/30 transition-all"
                        data-action="uninstall-marketplace"
                        data-plugin-id="${escapeAttr(card.id)}">
                        ${renderIcon('trash', 'w-4 h-4')}
                    </button>
                </div>
            `
            : `
                <button
                    type="button"
                    class="w-full py-2 rounded-lg bg-accent-purple/20 text-accent-purple hover:bg-accent-purple hover:text-white transition-all text-sm border border-accent-purple/30"
                    data-action="install-marketplace"
                    data-plugin-id="${escapeAttr(card.id)}">
                    安装
                </button>
            `;

        return `
            <div class="glass-panel rounded-xl p-5 relative ${card.installed ? 'installed' : ''}">
                <div class="flex items-start gap-4 mb-4">
                    <div class="w-14 h-14 rounded-xl ${toneClasses(card.iconTone)} flex items-center justify-center flex-shrink-0">
                        ${renderIcon(card.icon, 'w-7 h-7')}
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
                    <span class="flex items-center gap-1">${renderIcon('download', 'w-3.5 h-3.5')} ${card.stats.downloadsText}</span>
                    <span class="flex items-center gap-1">${renderIcon('star', 'w-3.5 h-3.5')} ${card.stats.ratingText}</span>
                    <span>${escapeHtml(card.stats.versionText)}</span>
                </div>
                ${actionContent}
            </div>
        `;
    }

    function filterMarketplaceCards() {
        const { search, category, sort } = state.filters;
        const keyword = search.trim().toLowerCase();
        let cards = [...state.data.marketplaceSection.cards];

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
        const pluginId = actionButton.dataset.pluginId;

        switch (action) {
            case 'show-upload-modal':
                openUploadModal();
                break;
            case 'refresh-plugins':
                loadPageData();
                break;
            case 'set-category':
                state.filters.category = actionButton.dataset.categoryValue || 'all';
                state.visibleCount = 6;
                renderPage();
                break;
            case 'load-more-marketplace':
                state.visibleCount += 6;
                renderPage();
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
                showToast('插件开发文档即将上线', 'info');
                break;
            case 'create-plugin':
                showToast('插件创建向导即将开放', 'info');
                break;
            case 'close-config-modal':
                closeConfigModal();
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
        }
    }

    function handleInput(event) {
        const target = event.target;
        if (target.matches('[data-role="marketplace-search"]')) {
            state.filters.search = target.value;
            state.visibleCount = 6;
            renderPage();
            const searchInput = root.querySelector('[data-role="marketplace-search"]');
            if (searchInput) {
                searchInput.focus();
                const cursor = state.filters.search.length;
                searchInput.setSelectionRange(cursor, cursor);
            }
        }
        if (target.matches('[data-role="marketplace-sort"]')) {
            state.filters.sort = target.value;
            state.visibleCount = 6;
            renderPage();
        }
    }

    function handleChange(event) {
        // File upload handler
    }

    function toggleInstalledPlugin(pluginId) {
        const card = state.data.installedSection.cards.find((c) => c.id === pluginId);
        if (!card) return;

        card.toggleActive = !card.toggleActive;
        card.statusLabel = card.toggleActive ? '运行中' : '已停用';
        card.statusTone = card.toggleActive ? 'green' : 'muted';
        state.data.summary.runningCount += card.toggleActive ? 1 : -1;
        renderPage();
        showToast(card.toggleActive ? '插件已启用' : '插件已停用', card.toggleActive ? 'success' : 'info');
    }

    function installMarketplacePlugin(pluginId) {
        const card = state.data.marketplaceSection.cards.find((c) => c.id === pluginId);
        if (!card || card.installed) return;

        card.installed = true;
        state.data.summary.runningCount += 1;
        renderPage();
        showToast('插件安装成功', 'success');
    }

    function uninstallMarketplacePlugin(pluginId) {
        const card = state.data.marketplaceSection.cards.find((c) => c.id === pluginId);
        if (!card || !card.installed) return;

        const confirmText = `确定要卸载「${card.name}」插件吗？`;
        if (!confirm(confirmText)) return;

        card.installed = false;
        state.data.summary.runningCount = Math.max(0, state.data.summary.runningCount - 1);
        renderPage();
        showToast(`插件「${card.name}」已卸载`, 'info');
    }

    function openConfigModal(pluginId) {
        state.selectedConfigId = pluginId;
        renderConfigModal();
        const modal = document.getElementById('configModal');
        const content = document.getElementById('configModalContent');
        modal?.classList.remove('hidden');
        modal?.classList.add('flex');
        setTimeout(() => {
            content?.classList.remove('scale-95', 'opacity-0');
            content?.classList.add('scale-100', 'opacity-100');
        }, 10);
    }

    function closeConfigModal() {
        const modal = document.getElementById('configModal');
        const content = document.getElementById('configModalContent');
        content?.classList.remove('scale-100', 'opacity-100');
        content?.classList.add('scale-95', 'opacity-0');
        setTimeout(() => {
            modal?.classList.add('hidden');
            modal?.classList.remove('flex');
            state.selectedConfigId = null;
        }, 260);
    }

    function renderConfigModal() {
        const slot = document.getElementById('configModalSlot');
        if (!slot || !state.selectedConfigId) {
            slot?.querySelector('innerHTML = ''');
            return;
        }

        const config = state.data.pluginConfigs[state.selectedConfigId];
        if (!config) {
            slot.innerHTML = `<div class="text-center text-gray-400 py-8">暂无可展示的插件配置。</div>`;
            return;
        }

        slot.innerHTML = `
            <div class="flex justify-between items-center mb-6">
                <div class="flex items-center gap-3">
                    <div class="w-10 h-10 rounded-xl ${toneClasses(config.iconTone)} flex items-center justify-center">
                        ${renderIcon(config.icon, 'w-5 h-5')}
                    </div>
                    <div>
                        <h3 class="text-xl font-bold text-white">${escapeHtml(config.title)}</h3>
                        <p class="text-xs text-gray-500">${escapeHtml(config.version)}</p>
                    </div>
                </div>
                <button type="button" data-action="close-config-modal" class="text-gray-400 hover:text-white">
                    ${renderIcon('close', 'w-6 h-6')}
                </button>
            </div>

            <div class="space-y-4">
                ${(config.fields || []).map((field) => `
                    <div>
                        <label class="block text-sm text-gray-400 mb-2">${escapeHtml(field.label)}</label>
                        <input
                            type="${field.type === 'password' ? 'password' : 'text'}"
                            value="${escapeAttr(field.value)}"
                            ${field.readonly ? 'readonly' : ''}
                            class="w-full bg-dark-700 border border-dark-600 rounded-lg px-4 py-3 text-white text-sm focus:outline-none focus:border-accent-purple ${field.readonly ? 'font-mono' : ''}">
                        ${field.hint ? `<p class="text-xs text-gray-500 mt-1">${escapeHtml(field.hint)}</p>` : ''}
                    </div>
                `).join('')}

                ${(config.toggles || []).map((toggle) => `
                    <div class="flex items-center justify-between p-4 bg-dark-700/30 rounded-lg">
                        <div>
                            <div class="text-sm text-gray-300">${escapeHtml(toggle.label)}</div>
                            <div class="text-xs text-gray-500">${escapeHtml(toggle.description)}</div>
                        </div>
                        <button
                            type="button"
                            class="toggle-switch ${toggle.active ? 'active' : ''}"
                            data-action="toggle-config-switch"
                            data-plugin-id="${escapeAttr(state.selectedConfigId)}"
                            data-setting-id="${escapeAttr(toggle.id)}">
                        </button>
                    </div>
                `).join('')}
            </div>

            <div class="flex gap-3 mt-8 pt-6 border-t border-white/10">
                <button
                    type="button"
                    data-action="uninstall-from-config"
                    data-plugin-id="${escapeAttr(state.selectedConfigId)}"
                    class="flex-1 px-5 py-3.5 rounded-xl border border-dark-600 bg-dark-700/50 text-gray-400 hover:text-red-400 hover:border-red-500/30 transition-all">
                    ${renderIcon('trash', 'w-4 h-4')}
                    ${escapeHtml(config.dangerActionLabel)}
                </button>
                <button
                    type="button"
                    data-action="save-plugin-config"
                    data-plugin-id="${escapeAttr(state.selectedConfigId)}"
                    class="flex-1 px-5 py-3.5 rounded-xl bg-accent-purple text-white font-medium hover:bg-accent-purple/80 transition-all">
                    ${renderIcon('check', 'w-4 h-4')}
                    ${escapeHtml(config.saveActionLabel)}
                </button>
            </div>
        `;
    }

    function savePluginConfig() {
        showToast('配置已保存', 'success');
        closeConfigModal();
    }

    function uninstallFromConfig(pluginId) {
        const marketCard = state.data.marketplaceSection.cards.find((c) => c.id === pluginId);
        if (marketCard?.installed) {
            uninstallMarketplacePlugin(pluginId);
            closeConfigModal();
            return;
        }

        const installedCard = state.data.installedSection.cards.find((c) => c.id === pluginId);
        if (!installedCard) {
            closeConfigModal();
            return;
        }

        const confirmText = `确定要卸载「${installedCard.name}」插件吗？`;
        if (!confirm(confirmText)) {
            closeConfigModal();
            return;
        }

        state.data.installedSection.cards = state.data.installedSection.cards.filter((c) => c.id !== pluginId);
        if (installedCard.toggleActive) {
            state.data.summary.runningCount = Math.max(0, state.data.summary.runningCount - 1);
        }
        renderPage();
        showToast(`插件「${installedCard.name}」已卸载`, 'info');
        closeConfigModal();
    }

    function openUploadModal() {
        const modal = document.getElementById('uploadModal');
        const content = document.getElementById('uploadModalContent');
        const slot = document.getElementById('uploadModalSlot');
        const uploadModal = state.data.uploadModal;

        slot.innerHTML = `
            <div class="flex justify-between items-center mb-6">
                <h3 class="text-xl font-bold text-white">${escapeHtml(uploadModal.title)}</h3>
                <button type="button" data-action="close-upload-modal" class="text-gray-400 hover:text-white">
                    ${renderIcon('close', 'w-6 h-6')}
                </button>
            </div>

            <div class="border-2 border-dashed border-dark-600 rounded-xl p-8 text-center hover:border-accent-purple/50 transition-all cursor-pointer">
                <div class="w-16 h-16 rounded-full bg-dark-700 flex items-center justify-center text-gray-500 mx-auto mb-4">
                    ${renderIcon('upload', 'w-8 h-8')}
                </div>
                <p class="text-gray-300 font-medium mb-1">${escapeHtml(uploadModal.dropzoneTitle)}</p>
                <p class="text-xs text-gray-500">${escapeHtml(uploadModal.dropzoneHint)}</p>
            </div>

            <div class="mt-6">
                <label class="block text-sm text-gray-400 mb-2">${escapeHtml(uploadModal.gitInstallLabel)}</label>
                <div class="flex gap-2">
                    <input
                        type="text"
                        value="${escapeHtml(state.uploadGitUrl)}"
                        placeholder="${escapeHtml(uploadModal.gitPlaceholder)}"
                        class="flex-1 bg-dark-700 border border-dark-600 rounded-lg px-4 py-3 text-white text-sm focus:outline-none focus:border-accent-purple">
                    <button
                        type="button"
                        class="px-4 py-3 rounded-lg bg-accent-purple text-white hover:bg-accent-purple/80 transition-all">
                        ${escapeHtml(uploadModal.cloneLabel)}
                    </button>
                </div>
            </div>

            <div class="flex gap-3 mt-6">
                <button
                    type="button"
                    data-action="close-upload-modal"
                    class="flex-1 px-4 py-3 rounded-lg border border-dark-600 text-gray-400 hover:text-white transition-all">
                    ${escapeHtml(uploadModal.cancelLabel)}
                </button>
            </div>
        `;

        modal?.classList.remove('hidden');
        modal?.classList.add('flex');
        setTimeout(() => {
            content?.classList.remove('scale-95', 'opacity-0');
            content?.classList.add('scale-100', 'opacity-100');
        }, 10);
    }

    function closeUploadModal() {
        const modal = document.getElementById('uploadModal');
        const content = document.getElementById('uploadModalContent');
        content?.classList.remove('scale-100', 'opacity-100');
        content?.classList.add('scale-95', 'opacity-0');
        setTimeout(() => {
            modal?.classList.add('hidden');
            modal?.classList.remove('flex');
        }, 260);
    }

    // Helper functions
    function toneClasses(tone) {
        const map = {
            green: 'bg-accent-green/20 text-accent-green',
            blue: 'bg-blue-500/20 text-blue-400',
            purple: 'bg-purple-500/20 text-purple-400',
            cyan: 'bg-accent-cyan/20 text-accent-cyan',
        };
        return map[tone] || 'bg-dark-600 text-gray-400';
    }

    function badgeClasses(tone, style = 'soft') {
        const softMap = {
            cyan: 'text-[10px] px-1.5 py-0.5 rounded bg-accent-cyan/20 text-accent-cyan border border-accent-cyan/20',
            purple: 'text-[10px] px-1.5 py-0.5 rounded bg-accent-purple/20 text-accent-purple border border-accent-purple/20',
            green: 'text-[10px] px-1.5 py-0.5 rounded bg-accent-green/20 text-accent-green border border-accent-green/20',
        };
        const outlinedMap = {
            purple: 'text-[10px] text-accent-purple bg-accent-purple/10 px-1.5 py-0.5 rounded border border-accent-purple/30',
        };
        return style === 'outlined' ? (outlinedMap[tone] || softMap[tone]) : (softMap[tone] || softMap.green);
    }

    function statusBadgeClasses(tone) {
        return `text-xs bg-accent-${tone}/10 text-accent-${tone} px-2 py-1 rounded-full`;
    }

    function renderIcon(name, className = 'w-6 h-6') {
        const paths = {
            upload: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"></path>',
            refresh: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>',
            search: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>',
            download: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4-4m0 0l-4 4m4-4v12"></path>',
            star: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11.049 2.927c.3-.921 1.603-.921 1.902 0l1.519 4.674a1 1 0 00.95.69h4.915c.969 0 1.371 1.24.588 1.81l-3.976 2.888a1 1 0 00-.363 1.118l1.518 4.674c.3.922-.755 1.688-1.538 1.118l-3.976-2.888a1 1 0 00-1.176 0l-3.976 2.888c-.783.57-1.838-.197-1.538-1.118l1.518-4.674a1 1 0 00-.363-1.118l-3.976-2.888c-.784-.57-.38-1.81.588-1.81h4.914a1 1 0 00.951-.69l1.519-4.674z"></path>',
            trash: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>',
            check: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>',
            close: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>',
            developer: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4"></path>',
            wechat: '<path d="M8.691 2.188C3.891 2.188 0 5.476 0 9.53c0 2.212 1.17 4.203 3.002 5.55a.59.59 0 01.213.665l-.39 1.48c-.019.07-.048.141-.048.213 0 .163.13.295.29.295a.326.326 0 00.167-.054l1.903-1.114a.864.864 0 01.717-.098 10.16 10.16 0 002.837.403c.276 0 .543-.027.811-.05-.857-2.578.157-4.972 1.932-6.446 1.703-1.415 3.882-1.98 5.853-1.838-.576-3.583-4.196-6.348-8.596-6.348z"></path>',
        };
        return `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24">${paths[name] || paths.check}</svg>`;
    }

    function showToast(message, type = 'success') {
        const bgClass = { success: 'bg-accent-green/90', error: 'bg-accent-red/90', info: 'bg-accent-cyan/90' }[type] || 'bg-accent-green/90';
        const toast = document.createElement('div');
        toast.className = `fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg transform transition-all duration-300 translate-x-full ${bgClass} text-white max-w-sm`;
        toast.innerHTML = `
            <div class="flex items-center gap-2">
                ${renderIcon(type === 'error' ? 'close' : 'check', 'w-5 h-5')}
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
