(() => {
    const API = {
        pageData: '/api/accounts/page-data',
        create: '/api/accounts',
        getAccount: '/api/accounts/<plugin_id>/<account_id>',
        pluginStyleTemplates: '/api/plugins/<plugin_id>/style-templates',
        testConnection: '/api/accounts/test-connection',
        activate: '/api/accounts/<plugin_id>/<account_id>/activate',
        setDefault: '/api/accounts/<plugin_id>/<account_id>/default',
        delete: '/api/accounts/<plugin_id>/<account_id>',
        refreshSession: '/api/accounts/<plugin_id>/<account_id>/session-refresh',
        listTags: '/api/accounts/tags',
        qrcodeLoginStart: '/api/accounts/qrcode-login/start',
        qrcodeLoginStatus: '/api/accounts/qrcode-login/status/',
        qrcodeLoginCancel: '/api/accounts/qrcode-login/cancel/',
        qrcodeLoginRefresh: '/api/accounts/qrcode-login/refresh/'
    };

    const root = document.getElementById('account-management-page');
    const toastRoot = document.getElementById('account-management-toast-root');

    if (!root || !toastRoot) {
        return;
    }

    const ICONS = {
        plus: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"></path>',
        search: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>',
        edit: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"></path>',
        sync: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>',
        dots: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 5v.01M12 12v.01M12 19v.01"></path>',
        check: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>',
        close: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>',
        warning: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path>',
        info: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>',
        eye: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"></path>',
        bolt: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path>',
        shield: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 11c0 .414-.336.75-.75.75S10.5 11.414 10.5 11s.336-.75.75-.75.75.336.75.75zm0 0v3m6.75-6.75A6.75 6.75 0 1112 2.25a6.75 6.75 0 016.75 6.75z"></path>',
        chevronLeft: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"></path>',
        chevronRight: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path>',
        layers: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"></path>',
        clock: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path>',
        document: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>',
    };

    const TONE_CLASSES = {
        purple: {
            dot: 'bg-accent-purple',
            soft: 'bg-accent-purple/10 text-accent-purple',
            icon: 'bg-accent-purple/20 text-accent-purple',
            border: 'border-accent-purple/30',
        },
        cyan: {
            dot: 'bg-accent-cyan',
            soft: 'bg-accent-cyan/10 text-accent-cyan',
            icon: 'bg-accent-cyan/20 text-accent-cyan',
            border: 'border-accent-cyan/30',
        },
        green: {
            dot: 'bg-accent-green',
            soft: 'bg-accent-green/10 text-accent-green',
            icon: 'bg-accent-green/20 text-accent-green',
            border: 'border-accent-green/30',
        },
        yellow: {
            dot: 'bg-accent-yellow',
            soft: 'bg-accent-yellow/10 text-accent-yellow',
            icon: 'bg-accent-yellow/20 text-accent-yellow',
            border: 'border-accent-yellow/30',
        },
        red: {
            dot: 'bg-accent-red',
            soft: 'bg-accent-red/10 text-accent-red',
            icon: 'bg-accent-red/20 text-accent-red',
            border: 'border-accent-red/30',
        },
        blue: {
            dot: 'bg-blue-500',
            soft: 'bg-blue-500/10 text-blue-400',
            icon: 'bg-blue-500/20 text-blue-400',
            border: 'border-blue-500/30',
        },
        orange: {
            dot: 'bg-orange-500',
            soft: 'bg-orange-500/10 text-orange-400',
            icon: 'bg-orange-500/20 text-orange-400',
            border: 'border-orange-500/30',
        },
        pink: {
            dot: 'bg-pink-500',
            soft: 'bg-pink-500/10 text-pink-400',
            icon: 'bg-pink-500/20 text-pink-400',
            border: 'border-pink-500/30',
        },
        gray: {
            dot: 'bg-gray-500',
            soft: 'bg-gray-500/10 text-gray-400',
            icon: 'bg-gray-500/20 text-gray-400',
            border: 'border-gray-500/30',
        },
    };

    const state = {
        data: null,
        filters: {
            search: '',
            platform: 'all',
            status: 'all',
        },
        pagination: {
            currentPage: 1,
            pageSize: 5,
        },
        selectedIds: new Set(),
        drawerAccountId: null,
        dropdownAccountId: null,
        reauthOpen: false,
        addModal: {
            open: false,
            mode: 'create',
            editingAccountId: null,
            testing: false,
            submitting: false,
            isComposingPlatformSearch: false,
            quotaDropdownOpen: false,
            tagSuggestions: [],
            tagSuggestionsOpen: false,
            tagInputValue: '',
            styleTemplatesByPlugin: {},
            styleTemplatesLoading: false,
            styleTemplatesError: '',
            form: null,
        },
        qrcodeLogin: {
            active: false,
            taskId: null,
            pollInterval: null,
            status: null,
            statusText: '',
            qrImageUrl: null,
            accountId: null,
            displayName: '',
            modalOpen: false,
        },
        toasts: [],
    };

    function svgIcon(name, className = 'w-4 h-4') {
        const paths = ICONS[name] || ICONS.info;
        return `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24">${paths}</svg>`;
    }

    function escapeHtml(value) {
        return String(value ?? '')
            .replaceAll('&', '&amp;')
            .replaceAll('<', '&lt;')
            .replaceAll('>', '&gt;')
            .replaceAll('"', '&quot;')
            .replaceAll("'", '&#39;');
    }

    function toneClasses(tone) {
        return TONE_CLASSES[tone] || TONE_CLASSES.gray;
    }

    function getPlatform(platformId) {
        return state.data?.platformCatalog?.items?.find((item) => item.id === platformId);
    }

    function getAllAccounts() {
        return state.data?.table?.accounts || [];
    }

    function getAttentionCount() {
        return getAllAccounts().filter((account) => ['error', 'offline'].includes(account.statusCode)).length;
    }

    function getStatusCount(statusKey) {
        if (statusKey === 'attention') {
            return getAttentionCount();
        }
        return getAllAccounts().filter((account) => account.statusCode === statusKey).length;
    }

    function getFilteredAccounts() {
        return getAllAccounts().filter((account) => {
            const platform = getPlatform(account.platformId);
            const keyword = state.filters.search.trim().toLowerCase();
            const matchesKeyword = !keyword || [
                account.name,
                account.handle,
                platform?.name,
            ].some((value) => String(value || '').toLowerCase().includes(keyword));

            const matchesPlatform = state.filters.platform === 'all' || account.platformId === state.filters.platform;
            const matchesStatus = state.filters.status === 'all' || account.statusCode === state.filters.status;

            return matchesKeyword && matchesPlatform && matchesStatus;
        });
    }

    function getTotalPages(filteredAccounts = getFilteredAccounts()) {
        return Math.max(1, Math.ceil(filteredAccounts.length / state.pagination.pageSize));
    }

    function clampCurrentPage(filteredAccounts = getFilteredAccounts()) {
        state.pagination.currentPage = Math.min(
            Math.max(1, state.pagination.currentPage),
            getTotalPages(filteredAccounts),
        );
    }

    function getCurrentPageAccounts(filteredAccounts = getFilteredAccounts()) {
        clampCurrentPage(filteredAccounts);
        const start = (state.pagination.currentPage - 1) * state.pagination.pageSize;
        return filteredAccounts.slice(start, start + state.pagination.pageSize);
    }

    function buildDefaultForm() {
        const modalData = state.data?.addModal || {};
        const loginMethods = {};

        // Safely iterate over login methods
        const methods = modalData?.loginTab?.methods || [];
        methods.forEach((method) => {
            if (method && method.id) {
                loginMethods[method.id] = Boolean(method.enabledByDefault);
            }
        });

        const platformItems = state.data?.platformCatalog?.items || [];
        const groupOptions = modalData?.quotaTab?.groupOptions || [];
        const priorityOptions = modalData?.quotaTab?.priorityOptions || [];
        const limitFields = modalData?.quotaTab?.limitFields || [];
        const expiryOptions = modalData?.quotaTab?.expiryOptions || [];
        const templateOptions = modalData?.quotaTab?.templateOptions || [];
        const tabs = modalData?.tabs || [];
        const defaultTags = modalData?.defaultTags || [];

        return {
            platformId: platformItems[0]?.id || '',
            platformSearch: '',
            accountName: '',
            accountDescription: '',
            authorName: '',
            tags: [...defaultTags],
            activeTab: tabs[0]?.id || 'quota',
            quotaGroup: groupOptions[0]?.value || '',
            priority: priorityOptions[0]?.value || 'high',
            daily: String(limitFields[0]?.defaultValue ?? 0),
            weekly: String(limitFields[1]?.defaultValue ?? 0),
            monthly: String(limitFields[2]?.defaultValue ?? 0),
            expiryEnabled: false,
            expiryValue: expiryOptions[0]?.value || 7,
            customExpiry: '',
            templateId: templateOptions[0]?.value || 'default',
            loginMethods,
            passwordAccount: '',
            passwordSecret: '',
            apiKey: '',
            apiSecret: '',
            advancedJson: modalData?.advancedTab?.jsonPlaceholder || '',
            enableAfterCreate: true,
        };
    }

    function parseCompositeAccountId(compositeId) {
        const normalized = String(compositeId || '').trim();
        const separatorIndex = normalized.indexOf('/');
        if (!normalized || separatorIndex <= 0 || separatorIndex >= normalized.length - 1) {
            return null;
        }
        return {
            pluginId: normalized.slice(0, separatorIndex),
            accountId: normalized.slice(separatorIndex + 1),
        };
    }

    function buildLoginMethodState(enabledMethods = []) {
        const loginMethods = {};
        const methods = state.data?.addModal?.loginTab?.methods || [];
        methods.forEach((method) => {
            if (!method?.id) {
                return;
            }
            loginMethods[method.id] = enabledMethods.includes(method.id);
        });
        return loginMethods;
    }

    function resolveEditExpiry(config = {}) {
        const expiresAt = String(config.expires_at || '').trim();
        const expiresAfterDays = config.expires_after_days;
        if (Number.isFinite(Number(expiresAfterDays)) && Number(expiresAfterDays) > 0) {
            return {
                expiryEnabled: true,
                expiryValue: String(expiresAfterDays),
                customExpiry: '',
            };
        }
        if (!expiresAt) {
            return {
                expiryEnabled: false,
                expiryValue: state.data?.addModal?.quotaTab?.expiryOptions?.[0]?.value || 7,
                customExpiry: '',
            };
        }

        const parsedDate = new Date(expiresAt);
        if (Number.isNaN(parsedDate.getTime())) {
            return {
                expiryEnabled: true,
                expiryValue: 'custom',
                customExpiry: '',
            };
        }

        const dateOnly = parsedDate.toISOString().slice(0, 10);
        return {
            expiryEnabled: true,
            expiryValue: 'custom',
            customExpiry: dateOnly,
        };
    }

    function inferLoginMethodsFromAccount(account) {
        const config = account?.config || {};
        const credentials = account?.credentials || {};
        const sessionSummary = account?.session_summary || {};
        const enabled = new Set(Array.isArray(config.login_methods) ? config.login_methods : []);

        if (
            credentials.cookie
            || credentials.browser_state
            || credentials.login_method === 'qrcode'
            || sessionSummary.login_method === 'qrcode'
        ) {
            enabled.add('credential');
        }

        if (credentials.password || credentials.password_secret || credentials.username || credentials.account) {
            enabled.add('password');
        }

        if (
            credentials.api_key
            || credentials.api_secret
            || credentials.access_token
            || credentials.token
        ) {
            enabled.add('apiKey');
        }

        return Array.from(enabled);
    }

    function buildFormFromAccount(account) {
        const form = buildDefaultForm();
        const config = account?.config || {};
        const credentials = account?.credentials || {};
        const expiry = resolveEditExpiry(config);
        const advancedConfig = config.advanced && typeof config.advanced === 'object'
            ? config.advanced
            : {};

        form.platformId = account?.plugin_id || form.platformId;
        form.platformSearch = '';
        form.accountName = account?.display_name || '';
        form.accountDescription = account?.description || '';
        form.authorName = config.author_name || '';
        form.tags = Array.isArray(config.tags)
            ? config.tags.map((tag) => String(typeof tag === 'string' ? tag : (tag?.label || '')).trim()).filter(Boolean)
            : [];
        form.quotaGroup = config.quota_group_id || form.quotaGroup;
        form.priority = config.priority_code || form.priority;
        form.daily = String(config.daily_limit ?? form.daily);
        form.weekly = String(config.weekly_limit ?? form.weekly);
        form.monthly = String(config.monthly_limit ?? form.monthly);
        form.expiryEnabled = expiry.expiryEnabled;
        form.expiryValue = expiry.expiryValue;
        form.customExpiry = expiry.customExpiry;
        form.templateId = String(
            config.template_id
            ?? config.marktrans_style_id
            ?? form.templateId
            ?? ''
        );
        form.loginMethods = buildLoginMethodState(inferLoginMethodsFromAccount(account));
        form.passwordAccount = credentials.username || credentials.account || '';
        form.passwordSecret = credentials.password || credentials.password_secret || '';
        form.apiKey = credentials.api_key || credentials.access_token || credentials.token || '';
        form.apiSecret = credentials.api_secret || '';
        form.advancedJson = Object.keys(advancedConfig).length > 0
            ? JSON.stringify(advancedConfig, null, 2)
            : '{}';
        form.enableAfterCreate = false;
        return form;
    }

    function normalizeStyleTemplatePayload(payload) {
        const items = Array.isArray(payload?.items) ? payload.items : [];
        const normalizedItems = items.map((item) => {
            const rawId = item?.id ?? item?.value ?? item?.template_id ?? item?.style_id ?? '';
            const rawLabel = item?.style_name ?? item?.label ?? item?.name ?? item?.title ?? `模板 ${rawId}`;
            return {
                value: String(rawId),
                label: String(rawLabel || '').trim() || `模板 ${rawId}`,
                description: String(item?.remark || item?.description || '').trim(),
                raw: item,
            };
        }).filter((item) => item.value);

        const activeItem = payload?.active;
        const activeValue = activeItem && (activeItem.id ?? activeItem.value ?? activeItem.template_id ?? activeItem.style_id) != null
            ? String(activeItem.id ?? activeItem.value ?? activeItem.template_id ?? activeItem.style_id)
            : '';
        const defaultValue = payload?.default_style_id != null && payload?.default_style_id !== ''
            ? String(payload.default_style_id)
            : '';

        return {
            items: normalizedItems,
            activeValue,
            defaultValue,
        };
    }

    function getStyleTemplateState(pluginId) {
        const cached = state.addModal.styleTemplatesByPlugin[pluginId];
        if (cached) {
            return cached;
        }

        const fallbackItems = (state.data?.addModal?.quotaTab?.templateOptions || []).map((item) => ({
            value: String(item?.value ?? ''),
            label: String(item?.label ?? ''),
            description: '',
            raw: item,
        })).filter((item) => item.value);

        return {
            items: fallbackItems,
            activeValue: '',
            defaultValue: String(fallbackItems[0]?.value || ''),
        };
    }

    function resolveTemplateSelection(pluginId, preferredValue = '') {
        const templateState = getStyleTemplateState(pluginId);
        const availableValues = new Set(templateState.items.map((item) => item.value));
        const preferred = String(preferredValue || '').trim();
        if (preferred && availableValues.has(preferred)) {
            return preferred;
        }

        if (templateState.defaultValue && availableValues.has(templateState.defaultValue)) {
            return templateState.defaultValue;
        }

        if (templateState.activeValue && availableValues.has(templateState.activeValue)) {
            return templateState.activeValue;
        }

        return templateState.items[0]?.value || '';
    }

    async function loadStyleTemplatesForPlugin(pluginId, options = {}) {
        const normalizedPluginId = String(pluginId || '').trim();
        if (!normalizedPluginId) {
            return;
        }

        const force = Boolean(options.force);
        const preferredTemplateId = options.preferredTemplateId;
        if (!force && state.addModal.styleTemplatesByPlugin[normalizedPluginId]) {
            if (state.addModal.form?.platformId === normalizedPluginId) {
                const resolved = resolveTemplateSelection(normalizedPluginId, preferredTemplateId ?? state.addModal.form.templateId);
                if (resolved) {
                    state.addModal.form.templateId = resolved;
                }
            }
            return;
        }

        state.addModal.styleTemplatesLoading = true;
        state.addModal.styleTemplatesError = '';
        renderAddModal();

        try {
            const url = API.pluginStyleTemplates.replace('<plugin_id>', encodeURIComponent(normalizedPluginId));
            const response = await fetchJson(url);
            const templateState = normalizeStyleTemplatePayload(response.data || response);
            state.addModal.styleTemplatesByPlugin[normalizedPluginId] = templateState;

            if (state.addModal.form?.platformId === normalizedPluginId) {
                state.addModal.form.templateId = resolveTemplateSelection(
                    normalizedPluginId,
                    preferredTemplateId ?? state.addModal.form.templateId,
                );
            }
        } catch (error) {
            state.addModal.styleTemplatesError = error.message || '风格模板加载失败';
        } finally {
            state.addModal.styleTemplatesLoading = false;
            renderAddModal();
        }
    }

    function getPageQuery() {
        return new URLSearchParams(window.location.search);
    }

    function applyInitialFiltersFromQuery() {
        const platformParam = (getPageQuery().get('platform') || '').trim();
        if (!platformParam || !state.data?.platformCatalog?.items?.length) {
            return;
        }

        const normalized = platformParam.toLowerCase();
        const matchedPlatform = state.data.platformCatalog.items.find((item) => {
            return String(item.id || '').toLowerCase() === normalized
                || String(item.name || '').toLowerCase() === normalized
                || String(item.shortName || '').toLowerCase() === normalized;
        });

        if (matchedPlatform) {
            state.filters.platform = matchedPlatform.id;
        }
    }

    async function fetchJson(url, options = {}) {
        const response = await fetch(url, {
            headers: {
                'Content-Type': 'application/json',
                ...(options.headers || {}),
            },
            ...options,
        });

        if (!response.ok) {
            throw new Error(`请求失败: ${response.status}`);
        }

        return response.json();
    }

    function queueToast(message, type = 'success') {
        const toast = {
            id: `${Date.now()}_${Math.random().toString(16).slice(2)}`,
            message,
            type,
        };
        state.toasts.push(toast);
        renderToasts();

        window.setTimeout(() => {
            state.toasts = state.toasts.filter((item) => item.id !== toast.id);
            renderToasts();
        }, 3000);
    }

    function renderLoading() {
        root.innerHTML = `
            <div class="glass-panel rounded-2xl p-6">
                <div class="flex items-center gap-3 text-sm text-gray-400">
                    <div class="w-2 h-2 rounded-full bg-accent-cyan animate-pulse"></div>
                    ${escapeHtml(state.data?.page?.loadingText || '正在加载账号管理数据...')}
                </div>
            </div>
        `;
    }

    function renderError(message) {
        root.innerHTML = `
            <div class="glass-panel rounded-2xl p-8 text-center space-y-4">
                <div class="w-14 h-14 rounded-full bg-accent-red/20 text-accent-red mx-auto flex items-center justify-center">
                    ${svgIcon('warning', 'w-7 h-7')}
                </div>
                <div>
                    <h2 class="text-xl font-semibold text-white mb-2">账号管理数据加载失败</h2>
                    <p class="text-sm text-gray-400">${escapeHtml(message)}</p>
                </div>
                <button data-action="retry-load"
                    class="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-accent-purple text-white hover:bg-accent-purple/80 transition-all">
                    ${svgIcon('sync')}
                    重新加载
                </button>
            </div>
        `;
    }

    function renderShell() {
        const page = state.data.page;
        const filters = state.data.filters;
        const columns = state.data.table.columns;

        root.innerHTML = `
            <div id="account-management-shell" class="space-y-8">
                <header class="flex justify-between items-center gap-6 flex-wrap">
                    <div>
                        <h1 class="text-3xl font-bold text-white mb-1">${escapeHtml(page.title)}</h1>
                        <p class="text-sm text-gray-500">${escapeHtml(page.subtitle)}</p>
                    </div>
                    <div class="flex items-center gap-4 flex-wrap justify-end">
                        <div id="account-header-summary" class="flex items-center gap-3 flex-wrap"></div>
                        <button data-action="open-add-modal"
                            class="bg-accent-purple hover:bg-accent-purple/80 text-white px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2 shadow-lg shadow-accent-purple/20">
                            ${svgIcon('plus')}
                            ${escapeHtml(page.primaryActionLabel)}
                        </button>
                    </div>
                </header>

                <section class="relative mb-2 group" id="platformSection">
                    <div id="scrollLeftHint"
                        class="absolute left-0 top-1/2 -translate-y-1/2 z-20 w-12 h-12 bg-gradient-to-r from-dark-900/90 to-transparent pointer-events-none opacity-0 transition-opacity duration-300 flex items-center justify-start pl-2 text-accent-purple">
                        ${svgIcon('chevronLeft', 'w-6 h-6 animate-pulse')}
                    </div>
                    <div id="scrollRightHint"
                        class="absolute right-0 top-1/2 -translate-y-1/2 z-20 w-12 h-12 bg-gradient-to-l from-dark-900/90 to-transparent pointer-events-none opacity-100 transition-opacity duration-300 flex items-center justify-end pr-2 text-accent-purple">
                        ${svgIcon('chevronRight', 'w-6 h-6 animate-pulse')}
                    </div>
                    <div id="platformScroll" class="overflow-x-auto pb-4 hide-scrollbar cursor-grab active:cursor-grabbing"
                        style="scrollbar-width: none; -ms-overflow-style: none; -webkit-overflow-scrolling: touch;">
                        <div id="platform-cards-track" class="flex gap-6" style="width: max-content;"></div>
                    </div>
                </section>

                <section class="glass-panel rounded-xl p-4 flex flex-wrap items-center justify-between gap-4">
                    <div class="flex items-center gap-4 flex-wrap">
                        <div class="relative">
                            <span class="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">
                                ${svgIcon('search')}
                            </span>
                            <input id="account-search-input" type="text"
                                class="bg-dark-700 border border-dark-600 rounded-lg pl-10 pr-4 py-2 text-sm text-gray-300 placeholder-gray-500 focus:outline-none focus:border-accent-purple w-64 transition-all"
                                placeholder="${escapeHtml(page.searchPlaceholder)}">
                        </div>
                        <select id="account-platform-filter"
                            class="bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-gray-300 focus:outline-none focus:border-accent-purple">
                            <option value="all">${escapeHtml(filters.platformAllLabel)}</option>
                            ${state.data.platformCatalog.items.map((item) => `
                                <option value="${escapeHtml(item.id)}">${escapeHtml(item.name)}</option>
                            `).join('')}
                        </select>
                        <select id="account-status-filter"
                            class="bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-gray-300 focus:outline-none focus:border-accent-purple">
                            <option value="all">${escapeHtml(filters.statusAllLabel)}</option>
                            ${filters.statusOptions.map((item) => `
                                <option value="${escapeHtml(item.value)}">${escapeHtml(item.label)}</option>
                            `).join('')}
                        </select>
                    </div>

                    <div class="flex items-center gap-3 flex-wrap">
                        <label class="text-sm text-gray-400 hover:text-white flex items-center gap-2 transition-all cursor-pointer">
                            <input type="checkbox" class="checkbox-custom" id="selectAllToggle" data-action="toggle-select-all">
                            <span>${escapeHtml(page.selectAllLabel)}</span>
                        </label>
                        <div class="h-4 w-px bg-dark-600"></div>
                        <button id="batch-delete-button" data-action="batch-delete"
                            class="text-sm text-gray-400 hover:text-accent-red flex items-center gap-2 transition-all disabled:opacity-50" disabled>
                            ${svgIcon('close')}
                            ${escapeHtml(page.batchDeleteLabel)}
                        </button>
                        <button id="batch-enable-button" data-action="batch-enable"
                            class="text-sm text-gray-400 hover:text-accent-cyan flex items-center gap-2 transition-all disabled:opacity-50" disabled>
                            ${svgIcon('check')}
                            ${escapeHtml(page.batchEnableLabel)}
                        </button>
                    </div>
                </section>

                <section class="glass-panel rounded-2xl overflow-hidden glow-border flex flex-col max-h-[600px]">
                    <div class="overflow-auto hide-scrollbar" id="accountTableWrapper" style="cursor: grab; height: 433px;">
                        <table class="text-sm text-left min-w-[1400px] w-full">
                            <thead class="bg-dark-700/50 text-gray-400 sticky top-0 z-10 backdrop-blur-sm">
                                <tr>
                                    ${columns.map((column) => {
                                        const className = column.key === 'selection'
                                            ? 'px-4 py-4 font-medium w-12 sticky left-0 bg-dark-700/50 z-20 backdrop-blur-sm'
                                            : column.key === 'actions'
                                                ? 'px-4 py-4 font-medium w-40 text-right sticky right-0 bg-dark-700/50 z-20 backdrop-blur-sm'
                                                : 'px-4 py-4 font-medium';
                                        return `<th class="${className}">${escapeHtml(column.label)}</th>`;
                                    }).join('')}
                                </tr>
                            </thead>
                            <tbody id="account-table-body" class="divide-y divide-dark-600/50"></tbody>
                        </table>
                    </div>
                    <div class="px-6 py-4 border-t border-dark-600/50 flex items-center justify-between gap-4 bg-dark-800/30 backdrop-blur-sm flex-wrap">
                        <div id="account-pagination-summary" class="text-sm text-gray-500"></div>
                        <div id="account-pagination-controls" class="flex items-center gap-2"></div>
                    </div>
                </section>

                <section id="account-security-notice"></section>
            </div>
            <div id="account-drawer-mount"></div>
            <div id="account-add-modal-mount"></div>
            <div id="account-reauth-modal-mount"></div>
            <div id="account-dropdown-mount"></div>
        `;
    }

    function renderHeaderSummary() {
        const container = document.getElementById('account-header-summary');
        if (!container) {
            return;
        }

        container.innerHTML = state.data.headerSummary.items.map((item) => {
            const tone = toneClasses(item.tone);
            const count = getStatusCount(item.statusKey);
            const pulseClass = item.pulse ? 'animate-pulse' : '';
            return `
                <div class="glass-panel rounded-lg px-4 py-2 flex items-center gap-2">
                    <span class="w-2 h-2 rounded-full status-dot ${tone.dot} ${pulseClass}"></span>
                    <span class="text-sm font-medium text-gray-300">${count} ${escapeHtml(item.suffix)}</span>
                </div>
            `;
        }).join('');
    }

    function renderPlatformCards() {
        const track = document.getElementById('platform-cards-track');
        if (!track) {
            return;
        }

        track.innerHTML = state.data.platformCatalog.items.map((platform) => {
            const tone = toneClasses(platform.tone);
            const accounts = getAllAccounts().filter((item) => item.platformId === platform.id);
            const available = accounts.filter((item) => ['online', 'syncing'].includes(item.statusCode)).length;
            const hasError = accounts.some((item) => item.statusCode === 'error');
            const isActive = state.filters.platform === platform.id;

            return `
                <button type="button" data-action="filter-platform-card" data-platform-id="${escapeHtml(platform.id)}"
                    class="glass-panel rounded-2xl p-5 glow-border platform-card cursor-pointer snap-start flex-shrink-0 w-[280px] text-left ${isActive ? 'border border-accent-purple/40 bg-accent-purple/5' : ''}">
                    <div class="flex items-center justify-between mb-4">
                        <div class="flex items-center gap-3">
                            <div class="w-10 h-10 rounded-xl ${platform.avatarClass} flex items-center justify-center font-semibold">
                                ${escapeHtml(platform.symbol)}
                            </div>
                            <div>
                                <div class="text-sm font-medium text-white">${escapeHtml(platform.name)}</div>
                                <div class="text-xs text-gray-500">${accounts.length} 个账号</div>
                            </div>
                        </div>
                        <div class="w-2 h-2 rounded-full status-dot ${hasError ? 'bg-accent-red animate-pulse' : platform.dotClass}"></div>
                    </div>
                    <div class="grid grid-cols-2 gap-4 text-center">
                        <div class="bg-dark-700/30 rounded-lg p-2">
                            <div class="text-lg font-bold text-white font-mono">${accounts.length}</div>
                            <div class="text-xs text-gray-500">总账号数</div>
                        </div>
                        <div class="bg-dark-700/30 rounded-lg p-2">
                            <div class="text-lg font-bold ${toneClasses(hasError ? 'red' : platform.tone).soft.split(' ')[1]} font-mono">${available}</div>
                            <div class="text-xs text-gray-500">可用账号数</div>
                        </div>
                    </div>
                </button>
            `;
        }).join('');
    }

    function renderAccountTable() {
        const body = document.getElementById('account-table-body');
        const summary = document.getElementById('account-pagination-summary');
        const controls = document.getElementById('account-pagination-controls');
        const selectAll = document.getElementById('selectAllToggle');
        const batchDelete = document.getElementById('batch-delete-button');
        const batchEnable = document.getElementById('batch-enable-button');

        if (!body || !summary || !controls || !selectAll || !batchDelete || !batchEnable) {
            return;
        }

        const filteredAccounts = getFilteredAccounts();
        const pagedAccounts = getCurrentPageAccounts(filteredAccounts);
        const totalPages = getTotalPages(filteredAccounts);
        const hasSelection = state.selectedIds.size > 0;

        if (filteredAccounts.length === 0) {
            body.innerHTML = `
                <tr>
                    <td colspan="10" class="px-6 py-12 text-center">
                        <div class="space-y-3">
                            <div class="w-12 h-12 rounded-full bg-dark-700 text-gray-500 mx-auto flex items-center justify-center">
                                ${svgIcon('search', 'w-6 h-6')}
                            </div>
                            <div class="text-white font-medium">${escapeHtml(state.data.page.emptyText)}</div>
                            <div class="text-sm text-gray-500">调整筛选条件后重试。</div>
                        </div>
                    </td>
                </tr>
            `;
        } else {
            body.innerHTML = pagedAccounts.map((account) => {
                const platform = getPlatform(account.platformId);
                const statusTone = toneClasses(account.statusTone);
                const statusPulse = account.statusPulse ? 'animate-pulse' : '';
                const isDropdownOpen = state.dropdownAccountId === account.id;
                const isChecked = state.selectedIds.has(account.id);

                return `
                    <tr class="account-row group" data-account-id="${escapeHtml(account.id)}" data-priority="${escapeHtml(account.priorityCode)}">
                        <td class="px-4 py-4 sticky left-0 bg-dark-800/50 z-10">
                            <input type="checkbox" class="checkbox-custom account-checkbox" data-account-id="${escapeHtml(account.id)}" ${isChecked ? 'checked' : ''}>
                        </td>
                        <td class="px-4 py-4">
                            <div class="flex items-center gap-3">
                                <div class="w-10 h-10 rounded-full ${account.avatarClass} flex items-center justify-center text-white font-bold text-sm flex-shrink-0">${escapeHtml(account.avatarText)}</div>
                                <div class="min-w-0">
                                    <button type="button" data-action="open-drawer" data-account-id="${escapeHtml(account.id)}" class="text-left text-white font-medium truncate hover:text-accent-cyan transition-colors">
                                        ${escapeHtml(account.name)}
                                    </button>
                                    <div class="text-xs text-gray-500 font-mono truncate">${escapeHtml(account.handle)}</div>
                                </div>
                            </div>
                        </td>
                        <td class="px-4 py-4">
                            <div class="flex items-center gap-2">
                                <div class="w-2 h-2 rounded-full ${platform?.dotClass || 'bg-gray-500'} flex-shrink-0"></div>
                                <span class="text-gray-300 text-sm truncate">${escapeHtml(platform?.name || account.platformId)}</span>
                            </div>
                        </td>
                        <td class="px-4 py-4">
                            <div class="flex items-center gap-2">
                                <span class="w-2 h-2 rounded-full status-dot ${statusTone.dot} ${statusPulse} flex-shrink-0"></span>
                                <span class="text-xs px-2 py-1 rounded-full whitespace-nowrap ${statusTone.soft}">${escapeHtml(account.statusLabel)}</span>
                            </div>
                        </td>
                        <td class="px-4 py-4">
                            <span class="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium whitespace-nowrap ${account.priorityClass}">${escapeHtml(account.priorityLabel)}</span>
                        </td>
                        <td class="px-4 py-4">
                            <div class="flex flex-wrap gap-1.5">
                                ${account.tags.map((tag) => `<span class="px-2 py-0.5 rounded text-xs ${tag.className}">${escapeHtml(tag.label)}</span>`).join('')}
                            </div>
                        </td>
                        <td class="px-4 py-4">
                            <div class="text-white font-mono text-sm">${escapeHtml(account.monthlyPublished.text)}</div>
                            <div class="w-24 bg-dark-700 rounded-full h-1.5 mt-1.5">
                                <div class="${account.monthlyPublished.barClass} h-1.5 rounded-full" style="width: ${Number(account.monthlyPublished.percent) || 0}%"></div>
                            </div>
                        </td>
                        <td class="px-4 py-4">
                            <div class="flex items-center gap-2 mb-1.5">
                                <span class="text-xs px-2 py-0.5 rounded whitespace-nowrap ${toneClasses(account.quota.typeTone).soft}">${escapeHtml(account.quota.typeLabel)}</span>
                                <span class="text-white font-mono text-sm">${escapeHtml(account.quota.valueText)}</span>
                            </div>
                            <div class="w-24 bg-dark-700 rounded-full h-1.5">
                                <div class="${account.quota.barClass} h-1.5 rounded-full" style="width: ${Number(account.quota.percent) || 0}%"></div>
                            </div>
                        </td>
                        <td class="px-4 py-4 text-xs whitespace-nowrap ${account.lastSyncClass}">${escapeHtml(account.lastSyncText)}</td>
                        <td class="px-4 py-4 text-right sticky right-0 bg-dark-800/50 z-10">
                            <div class="flex items-center justify-end gap-1 action-buttons">
                                <button data-action="open-drawer" data-account-id="${escapeHtml(account.id)}" class="p-2 rounded-lg hover:bg-dark-600 text-gray-400 hover:text-white transition-all" title="编辑">
                                    ${svgIcon('edit')}
                                </button>
                                <button data-action="account-action" data-account-id="${escapeHtml(account.id)}" data-account-command="${escapeHtml(account.secondaryAction.type)}" class="p-2 rounded-lg hover:bg-dark-600 text-gray-400 ${account.secondaryAction.toneClass} transition-all" title="${escapeHtml(account.secondaryAction.label)}">
                                    ${svgIcon(account.secondaryAction.icon)}
                                </button>
                                <div class="relative" data-dropdown-container>
                                    <button data-action="toggle-dropdown" data-account-id="${escapeHtml(account.id)}" class="p-2 rounded-lg hover:bg-dark-600 text-gray-400 hover:text-white transition-all" title="更多">
                                        ${svgIcon('dots')}
                                    </button>
                                </div>
                            </div>
                        </td>
                    </tr>
                `;
            }).join('');

            const fillerCount = Math.max(0, state.pagination.pageSize - pagedAccounts.length);
            if (fillerCount > 0) {
                body.innerHTML += Array.from({ length: fillerCount }, () => `
                    <tr class="account-row opacity-0 pointer-events-none">
                        <td class="px-4 py-4 sticky left-0 bg-dark-800/50 z-10">&nbsp;</td>
                        <td class="px-4 py-4">&nbsp;</td>
                        <td class="px-4 py-4">&nbsp;</td>
                        <td class="px-4 py-4">&nbsp;</td>
                        <td class="px-4 py-4">&nbsp;</td>
                        <td class="px-4 py-4">&nbsp;</td>
                        <td class="px-4 py-4">&nbsp;</td>
                        <td class="px-4 py-4">&nbsp;</td>
                        <td class="px-4 py-4">&nbsp;</td>
                        <td class="px-4 py-4 sticky right-0 bg-dark-800/50 z-10">&nbsp;</td>
                    </tr>
                `).join('');
            }
        }

        const rangeStart = filteredAccounts.length > 0
            ? (state.pagination.currentPage - 1) * state.pagination.pageSize + 1
            : 0;
        const rangeEnd = filteredAccounts.length > 0
            ? rangeStart + pagedAccounts.length - 1
            : 0;
        summary.innerHTML = `显示 <span class="text-white">${rangeStart}-${rangeEnd}</span> 条，共 <span class="text-white">${filteredAccounts.length}</span> 条`;
        controls.innerHTML = `
            <button data-action="go-page" data-page="${state.pagination.currentPage - 1}" class="px-3 py-1.5 rounded-lg border border-dark-600 text-gray-400 disabled:opacity-50 transition-all" ${state.pagination.currentPage <= 1 ? 'disabled' : ''}>
                ${escapeHtml(state.data.pagination.prevLabel)}
            </button>
            ${Array.from({ length: totalPages }, (_, index) => {
                const page = index + 1;
                return `
                    <button data-action="go-page" data-page="${page}" class="px-3 py-1.5 rounded-lg ${page === state.pagination.currentPage ? 'bg-accent-purple text-white' : 'border border-dark-600 text-gray-400 hover:text-white hover:border-accent-purple'} transition-all">
                        ${page}
                    </button>
                `;
            }).join('')}
            <button data-action="go-page" data-page="${state.pagination.currentPage + 1}" class="px-3 py-1.5 rounded-lg border border-dark-600 text-gray-400 disabled:opacity-50 transition-all" ${state.pagination.currentPage >= totalPages ? 'disabled' : ''}>
                ${escapeHtml(state.data.pagination.nextLabel)}
            </button>
        `;

        const visibleIds = pagedAccounts.map((account) => account.id);
        const allVisibleChecked = visibleIds.length > 0 && visibleIds.every((id) => state.selectedIds.has(id));
        selectAll.checked = allVisibleChecked;
        batchDelete.disabled = !hasSelection;
        batchEnable.disabled = !hasSelection;
    }

    function renderSecurityNotice() {
        const notice = state.data.securityNotice;
        const container = document.getElementById('account-security-notice');
        if (!container) {
            return;
        }

        container.innerHTML = `
            <div class="glass-panel rounded-xl p-4 border-l-4 border-accent-cyan flex items-start gap-4">
                <div class="w-10 h-10 rounded-full bg-accent-cyan/20 flex items-center justify-center text-accent-cyan flex-shrink-0">
                    ${svgIcon('info', 'w-5 h-5')}
                </div>
                <div class="flex-1">
                    <div class="text-white font-medium mb-1">${escapeHtml(notice.title)}</div>
                    <div class="text-sm text-gray-400 space-y-1">
                        ${notice.items.map((item) => `<p>• ${escapeHtml(item)}</p>`).join('')}
                    </div>
                </div>
                <button data-action="security-check"
                    class="px-4 py-2 rounded-lg bg-dark-700 hover:bg-dark-600 text-gray-300 text-sm transition-all whitespace-nowrap">
                    ${escapeHtml(notice.actionLabel)}
                </button>
            </div>
        `;
    }

    function renderDrawer() {
        const mount = document.getElementById('account-drawer-mount');
        if (!mount) {
            return;
        }

        const account = getAllAccounts().find((item) => item.id === state.drawerAccountId);
        const isOpen = Boolean(account);
        if (!account) {
            mount.innerHTML = `
                <div id="accountDrawer"
                    class="fixed inset-y-0 right-0 w-96 bg-dark-800 border-l border-dark-600 transform translate-x-full transition-transform duration-300 z-50 overflow-y-auto"></div>
            `;
            return;
        }

        const platform = getPlatform(account.platformId);
        const statusTone = toneClasses(account.drawer.statusTone);

        mount.innerHTML = `
            <div id="accountDrawer"
                class="fixed inset-y-0 right-0 w-96 bg-dark-800 border-l border-dark-600 transform ${isOpen ? 'translate-x-0' : 'translate-x-full'} transition-transform duration-300 z-50 overflow-y-auto">
                <div class="p-6">
                    <div class="flex justify-between items-center mb-6">
                        <h3 class="text-xl font-bold text-white">账号详情</h3>
                        <button data-action="close-drawer" class="text-gray-400 hover:text-white">
                            ${svgIcon('close', 'w-6 h-6')}
                        </button>
                    </div>

                    <div class="text-center mb-6">
                        <div class="w-20 h-20 rounded-full ${account.avatarClass} flex items-center justify-center text-white font-bold text-2xl mx-auto mb-3">${escapeHtml(account.avatarText)}</div>
                        <div class="text-white font-medium text-lg">${escapeHtml(account.name)}</div>
                        <div class="text-xs text-gray-500 font-mono mt-1">${escapeHtml(account.handle)}</div>
                        <div class="mt-3 inline-flex items-center gap-2 px-3 py-1 rounded-full text-xs ${statusTone.soft}">
                            <span class="w-2 h-2 rounded-full ${statusTone.dot} ${account.statusPulse ? 'animate-pulse' : ''}"></span>
                            ${escapeHtml(account.drawer.statusText)}
                        </div>
                        <div class="text-xs text-gray-500 mt-3">${escapeHtml(platform?.name || account.platformId)}</div>
                    </div>

                    <div class="space-y-4">
                        ${account.drawer.stats.map((stat) => `
                            <div class="bg-dark-700/30 rounded-lg p-4">
                                <div class="text-xs text-gray-500 mb-2">${escapeHtml(stat.label)}</div>
                                <div class="text-2xl font-bold text-white font-mono">${escapeHtml(stat.value)}</div>
                                <div class="text-xs text-gray-500 mt-1">${escapeHtml(stat.hint)}</div>
                            </div>
                        `).join('')}
                    </div>

                    <div class="mt-6 space-y-2">
                        <button data-action="account-action" data-account-id="${escapeHtml(account.id)}" data-account-command="detail"
                            class="w-full py-2.5 rounded-lg bg-accent-purple text-white hover:bg-accent-purple/80 transition-all text-sm">
                            编辑配置
                        </button>
                        <button data-action="account-action" data-account-id="${escapeHtml(account.id)}" data-account-command="test"
                            class="w-full py-2.5 rounded-lg border border-dark-600 text-gray-400 hover:text-white hover:border-gray-500 transition-all text-sm">
                            测试连接
                        </button>
                        <button data-action="account-action" data-account-id="${escapeHtml(account.id)}" data-account-command="delete"
                            class="w-full py-2.5 rounded-lg border border-accent-red/30 text-accent-red hover:bg-accent-red/10 transition-all text-sm">
                            删除账号
                        </button>
                    </div>
                </div>
            </div>
        `;
    }

    function renderToasts() {
        toastRoot.innerHTML = state.toasts.map((toast) => {
            const tone = toast.type === 'error'
                ? 'bg-accent-red/90'
                : toast.type === 'warning'
                    ? 'bg-accent-yellow/90'
                    : 'bg-accent-green/90';
            const iconName = toast.type === 'error' ? 'warning' : 'check';
            return `
                <div class="pointer-events-auto px-4 py-3 rounded-lg shadow-lg ${tone} text-white max-w-sm">
                    <div class="flex items-center gap-2">
                        ${svgIcon(iconName, 'w-5 h-5')}
                        <span class="text-sm font-medium">${escapeHtml(toast.message)}</span>
                    </div>
                </div>
            `;
        }).join('');
    }

    function renderDropdown() {
        const mount = document.getElementById('account-dropdown-mount');
        if (!mount) {
            return;
        }

        const account = getAllAccounts().find((item) => item.id === state.dropdownAccountId);
        const isOpen = Boolean(account);

        if (!isOpen) {
            mount.innerHTML = '';
            return;
        }

        // Calculate position from the trigger button
        const triggerBtn = document.querySelector(`[data-action="toggle-dropdown"][data-account-id="${account.id}"]`);
        let positionStyle = '';

        if (triggerBtn) {
            const rect = triggerBtn.getBoundingClientRect();
            const viewportHeight = window.innerHeight;
            const menuHeight = 160; // Approximate menu height

            // Check if menu would go below viewport
            const wouldOverflowBottom = rect.bottom + menuHeight > viewportHeight;

            if (wouldOverflowBottom) {
                // Show above the button
                positionStyle = `position: fixed; top: ${rect.top - menuHeight - 8}px; left: ${rect.left - 192 + rect.width}px; z-index: 100;`;
            } else {
                // Show below the button
                positionStyle = `position: fixed; top: ${rect.bottom + 8}px; left: ${rect.left - 192 + rect.width}px; z-index: 100;`;
            }
        } else {
            positionStyle = 'position: fixed; top: 50%; left: 50%; z-index: 100;';
        }

        mount.innerHTML = `
            <div class="bg-dark-700 border border-dark-600 rounded-lg shadow-xl w-48" style="${positionStyle}">
                ${account.menuActions.map((action, index) => {
                    const colorClass = action.tone === 'danger'
                        ? 'text-accent-red hover:text-accent-red'
                        : action.tone === 'warning'
                            ? 'text-accent-yellow hover:text-accent-yellow'
                            : action.tone === 'success'
                                ? 'text-accent-green hover:text-accent-green'
                                : 'text-gray-300 hover:text-white';
                    const roundedClass = [
                        index === 0 ? 'first:rounded-t-lg' : '',
                        index === account.menuActions.length - 1 ? 'last:rounded-b-lg' : '',
                    ].join(' ');
                    return `
                        <button data-action="account-action" data-account-id="${escapeHtml(account.id)}" data-account-command="${escapeHtml(action.type)}"
                            class="block w-full text-left px-4 py-2 text-sm hover:bg-dark-600 ${colorClass} ${roundedClass}">
                            ${escapeHtml(action.label)}
                        </button>
                    `;
                }).join('')}
            </div>
        `;
    }

    function renderAddModal() {
        const mount = document.getElementById('account-add-modal-mount');
        if (!mount || !state.data) {
            return;
        }

        const modal = state.data.addModal;
        const form = state.addModal.form;
        if (!modal || !form) {
            return;
        }
        const isOpen = state.addModal.open;
        const isEditMode = state.addModal.mode === 'edit';
        const modalTitle = isEditMode ? '编辑账号' : modal.title;
        const modalSubtitle = isEditMode ? '修改当前账号的配额、登录方式与高级配置' : modal.subtitle;
        const modalSubmitLabel = isEditMode ? '保存账号' : modal.footer.submitLabel;
        const modalSubmittingLabel = isEditMode ? '保存中...' : '创建中...';
        const quotaGroup = modal.quotaTab?.groupOptions?.find((item) => item.value === form.quotaGroup) || modal.quotaTab?.groupOptions?.[0];
        const enabledLoginMethods = (modal.loginTab?.methods || []).filter((method) => form.loginMethods?.[method.id]);
        const filteredPlatforms = (state.data.platformCatalog?.items || []).filter((item) => {
            const keyword = form.platformSearch.trim().toLowerCase();
            if (!keyword) {
                return true;
            }

            const haystacks = [
                item.name,
                item.shortName,
                item.id,
                item.symbol,
                ...(item.aliases || []),
            ].map((value) => String(value || '').toLowerCase());

            return haystacks.some((value) => value.includes(keyword));
        });
        const templateState = getStyleTemplateState(form.platformId);
        const templateOptions = templateState.items;
        const selectedTemplate = templateOptions.find((item) => item.value === String(form.templateId || '')) || null;

        mount.innerHTML = `
            <div id="addModal" class="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 ${isOpen ? 'flex' : 'hidden'} items-center justify-center overflow-y-auto">
                <div class="glass-panel rounded-2xl w-full max-w-5xl m-4 transform transition-all duration-300 flex flex-col max-h-[90vh] ${isOpen ? 'scale-100 opacity-100' : 'scale-95 opacity-0'}">
                    <div class="flex justify-between items-center p-6 border-b border-dark-600/50">
                        <div>
                            <h3 class="text-xl font-bold text-white">${escapeHtml(modalTitle)}</h3>
                            <p class="text-sm text-gray-500 mt-1">${escapeHtml(modalSubtitle)}</p>
                        </div>
                        <button data-action="close-add-modal" class="text-gray-400 hover:text-white transition-colors">
                            ${svgIcon('close', 'w-6 h-6')}
                        </button>
                    </div>

                    <div class="flex-1 overflow-y-auto p-6">
                        <div class="grid grid-cols-12 gap-6">
                            <div class="col-span-5 space-y-5">
                                <div class="space-y-2">
                                    <label class="block text-sm font-medium text-gray-300">选择平台 <span class="text-accent-red">*</span></label>
                                    <input id="modal-platform-search" type="text"
                                        class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-purple"
                                        placeholder="${escapeHtml(modal.platformSearchPlaceholder)}"
                                        value="${escapeHtml(form.platformSearch)}" ${isEditMode ? 'disabled' : ''}>
                                    <div class="grid grid-cols-2 gap-2 max-h-56 overflow-y-auto hide-scrollbar p-1">
                                        ${filteredPlatforms.length > 0 ? filteredPlatforms.map((platform) => `
                                            <button type="button" data-action="select-modal-platform" data-platform-id="${escapeHtml(platform.id)}"
                                                class="platform-card p-3 rounded-xl border transition-all flex items-center gap-2 group ${form.platformId === platform.id ? 'border-accent-purple bg-accent-purple/10' : 'border-dark-600 bg-dark-700/30 hover:border-accent-purple'} ${isEditMode ? 'opacity-70 cursor-not-allowed' : ''}" ${isEditMode ? 'disabled' : ''}>
                                                <div class="w-8 h-8 rounded-lg ${platform.avatarClass} flex items-center justify-center font-semibold">${escapeHtml(platform.symbol)}</div>
                                                <div class="min-w-0">
                                                    <div class="text-xs text-gray-300 group-hover:text-white truncate">${escapeHtml(platform.name)}</div>
                                                </div>
                                            </button>
                                        `).join('') : `
                                            <div class="col-span-2 rounded-xl border border-dark-600 bg-dark-700/30 px-3 py-4 text-center text-xs text-gray-500">
                                                未找到匹配的平台，请尝试输入平台全称、简称或英文缩写。
                                            </div>
                                        `}
                                    </div>
                                </div>

                                <div class="space-y-2">
                                    <label class="block text-sm font-medium text-gray-300">${escapeHtml(modal.accountNameLabel)} <span class="text-accent-red">*</span></label>
                                    <input id="modal-account-name" type="text"
                                        class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2.5 text-white focus:outline-none focus:border-accent-purple transition-all"
                                        placeholder="${escapeHtml(modal.accountNamePlaceholder)}" value="${escapeHtml(form.accountName)}">
                                </div>

                                <div class="space-y-2">
                                    <label class="block text-sm font-medium text-gray-300">账号描述</label>
                                    <textarea id="modal-account-description"
                                        class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2.5 text-white focus:outline-none focus:border-accent-purple transition-all resize-none"
                                        placeholder="添加账号备注信息..." rows="2">${escapeHtml(form.accountDescription)}</textarea>
                                </div>

                                <div class="space-y-2">
                                    <label class="block text-sm font-medium text-gray-300">${escapeHtml(modal?.authorNameLabel || '作者名称')}</label>
                                    <input id="modal-author-name" type="text"
                                        class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2.5 text-white focus:outline-none focus:border-accent-purple transition-all"
                                        placeholder="${escapeHtml(modal?.authorNamePlaceholder || '例如：张三')}" value="${escapeHtml(form?.authorName || '')}">
                                </div>

                                <div class="space-y-2">
                                    <label class="block text-sm font-medium text-gray-300">${escapeHtml(modal?.tagsLabel || '标签')}</label>
                                    <div class="flex flex-wrap gap-2">
                                        ${(form?.tags || []).map((tag) => `
                                            <span class="inline-flex items-center gap-1 px-2 py-1 rounded-md bg-accent-purple/20 text-accent-purple text-xs">
                                                ${escapeHtml(tag)}
                                                <button data-action="remove-tag" data-tag="${escapeHtml(tag)}" class="hover:text-white">&times;</button>
                                            </span>
                                        `).join('')}
                                    </div>
                                    <div class="relative" id="tag-input-container">
                                        <div class="flex gap-2">
                                            <input id="modal-tag-input" type="text"
                                                class="flex-1 bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-purple"
                                                placeholder="${escapeHtml(modal?.tagInputPlaceholder || '输入标签后按回车添加')}"
                                                value="${escapeHtml(state.addModal.tagInputValue || '')}"
                                                autocomplete="off">
                                            <button data-action="add-tag"
                                                class="px-3 py-2 bg-dark-600 hover:bg-dark-500 rounded-lg text-gray-300 transition-all">
                                                ${svgIcon('plus')}
                                            </button>
                                        </div>
                                        ${state.addModal.tagSuggestionsOpen && state.addModal.tagSuggestions.length > 0 ? `
                                            <div id="tag-suggestions-dropdown" class="absolute z-50 w-full mt-1 bg-dark-700 border border-dark-600 rounded-lg shadow-xl max-h-48 overflow-y-auto">
                                                ${state.addModal.tagSuggestions.map((item) => `
                                                    <button type="button" data-action="select-tag-suggestion" data-tag="${escapeHtml(item.tag)}"
                                                        class="w-full px-3 py-2 text-left text-sm text-gray-300 hover:bg-dark-600 hover:text-white transition-all flex items-center justify-between">
                                                        <span>${escapeHtml(item.tag)}</span>
                                                        <span class="text-xs text-gray-500">${item.count} 次使用</span>
                                                    </button>
                                                `).join('')}
                                            </div>
                                        ` : ''}
                                    </div>
                                    <p class="text-xs text-gray-500">${escapeHtml(modal.tagsHelperText)}</p>
                                </div>
                            </div>

                            <div class="col-span-7 space-y-5">
                                <div class="glass-panel rounded-2xl p-5 space-y-5">
                                    <div class="flex flex-wrap gap-2">
                                        ${(modal.tabs || []).map((tab) => `
                                            <button type="button" data-action="switch-add-tab" data-tab-id="${escapeHtml(tab.id)}"
                                                class="px-4 py-2 rounded-lg text-sm transition-all ${form.activeTab === tab.id ? 'bg-accent-purple text-white' : 'bg-dark-700 text-gray-400 hover:text-white'}">
                                                ${escapeHtml(tab.label)}
                                            </button>
                                        `).join('')}
                                    </div>

                                    ${form.activeTab === 'quota' ? `
                                        <div class="space-y-5">
                                            <div class="space-y-2">
                                                <label class="block text-sm font-medium text-gray-300">${escapeHtml(modal.quotaTab?.groupLabel || '配额分组')}</label>
                                                <div class="relative" id="quota-group-dropdown-container">
                                                    <button type="button" id="quota-group-trigger" data-action="toggle-quota-dropdown"
                                                        class="w-full glass-panel rounded-xl px-4 py-3 text-left flex items-center justify-between gap-3 hover:border-accent-purple/30 transition-all group">
                                                        <div class="flex items-center gap-3 min-w-0">
                                                            <div class="w-8 h-8 rounded-lg bg-accent-cyan/20 text-accent-cyan flex items-center justify-center flex-shrink-0">
                                                                ${svgIcon('layers', 'w-4 h-4')}
                                                            </div>
                                                            <div class="min-w-0">
                                                                <div class="text-white font-medium truncate">${escapeHtml(quotaGroup?.label || '默认分组')}</div>
                                                                <div class="text-xs text-gray-500 truncate">${escapeHtml(quotaGroup?.noticeText || '')}</div>
                                                            </div>
                                                        </div>
                                                        <svg class="w-5 h-5 text-gray-400 group-hover:text-accent-purple transition-all flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path>
                                                        </svg>
                                                    </button>
                                                    <div id="quota-group-dropdown" class="absolute z-50 w-full mt-2 glass-panel rounded-xl overflow-hidden shadow-2xl shadow-black/50 ${state.addModal.quotaDropdownOpen ? '' : 'hidden'}">
                                                        <div class="max-h-80 overflow-y-auto p-2 space-y-2">
                                                            ${(modal.quotaTab?.groupOptions || []).map((item) => {
                                                                const isSelected = form.quotaGroup === item.value;
                                                                const quotaType = item.quotaType || 'time';
                                                                const isTimeCard = quotaType === 'time';
                                                                const tone = isTimeCard ? 'cyan' : 'green';
                                                                const tc = toneClasses(tone);
                                                                const remainingValue = item.remainingValue || '0';
                                                                const usedPercent = item.usedPercent || 0;
                                                                const dailyUsed = item.dailyUsed || 0;
                                                                const dailyLimit = item.dailyLimit || 0;
                                                                const totalUsed = item.totalUsed || 0;
                                                                const totalLimit = item.totalLimit || 0;
                                                                return `
                                                                <button type="button" data-action="select-quota-group" data-value="${escapeHtml(item.value)}"
                                                                    class="w-full text-left rounded-xl p-3 transition-all ${isSelected ? 'bg-accent-purple/10 ring-1 ring-accent-purple/50' : 'hover:bg-white/5'}">
                                                                    <div class="flex items-start justify-between mb-2">
                                                                        <div class="flex items-center gap-2">
                                                                            <div class="w-8 h-8 rounded-lg ${tc.icon} flex items-center justify-center flex-shrink-0">
                                                                                ${isTimeCard ? svgIcon('clock', 'w-4 h-4') : svgIcon('document', 'w-4 h-4')}
                                                                            </div>
                                                                            <div>
                                                                                <div class="text-white font-medium text-sm truncate">${escapeHtml(item.label)}</div>
                                                                                <div class="text-xs ${tc.soft.split(' ')[1]}">${isTimeCard ? '时长卡' : '余额卡'}</div>
                                                                            </div>
                                                                        </div>
                                                                        <span class="px-2 py-0.5 rounded-full ${isSelected ? 'bg-accent-purple/20 text-accent-purple' : 'bg-accent-green/10 text-accent-green'} text-xs font-medium flex items-center gap-1">
                                                                            ${isSelected ? svgIcon('check', 'w-3 h-3') + '已选' : '可选'}
                                                                        </span>
                                                                    </div>
                                                                    ${isTimeCard ? `
                                                                    <div class="flex items-end justify-between">
                                                                        <div class="flex-1">
                                                                            <div class="text-xs text-gray-500 mb-0.5">剩余天数</div>
                                                                            <div class="text-lg font-bold text-white font-mono">${escapeHtml(remainingValue)}</div>
                                                                        </div>
                                                                        <div class="text-right">
                                                                            <div class="text-xs text-gray-500 mb-0.5">今日已用</div>
                                                                            <div class="text-sm font-medium ${tc.soft.split(' ')[1]}">${dailyUsed} / ${dailyLimit}</div>
                                                                        </div>
                                                                    </div>
                                                                    ` : `
                                                                    <div class="flex items-end justify-between">
                                                                        <div>
                                                                            <div class="text-xs text-gray-500 mb-0.5">剩余篇数</div>
                                                                            <div class="text-lg font-bold text-white font-mono">${escapeHtml(remainingValue)}</div>
                                                                        </div>
                                                                        <div class="w-28">
                                                                            <div class="flex justify-between text-xs text-gray-500 mb-1">
                                                                                <span>${usedPercent}% 已用</span>
                                                                                <span>${totalUsed}/${totalLimit}</span>
                                                                            </div>
                                                                            <div class="w-full bg-dark-700 rounded-full h-1.5">
                                                                                <div class="${isSelected ? 'bg-accent-purple' : 'bg-gradient-to-r from-accent-green to-accent-cyan'} h-1.5 rounded-full transition-all" style="width: ${usedPercent}%"></div>
                                                                            </div>
                                                                        </div>
                                                                    </div>
                                                                    `}
                                                                </button>
                                                            `;}).join('')}
                                                        </div>
                                                    </div>
                                                </div>
                                            </div>
                                            <div class="space-y-3">
                                                <label class="block text-sm font-medium text-gray-300">${escapeHtml(modal.quotaTab?.limitLabel || '发布限制')}</label>
                                                <div class="grid grid-cols-3 gap-3">
                                                    ${(modal.quotaTab?.limitFields || []).map((field) => `
                                                        <div class="space-y-2">
                                                            <label class="text-xs text-gray-500">${escapeHtml(field.label)}</label>
                                                            <input data-form-field="${escapeHtml(field.id)}" type="number" min="0"
                                                                class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2.5 text-white focus:outline-none focus:border-accent-purple transition-all font-mono"
                                                                value="${escapeHtml(form[field.id])}">
                                                        </div>
                                                    `).join('')}
                                                </div>
                                                <p class="text-xs text-gray-500">${escapeHtml(modal.quotaTab?.limitHelperText || '设置为 0 表示不限制')}</p>
                                            </div>
                                            <div class="space-y-2">
                                                <label class="block text-sm font-medium text-gray-300">${escapeHtml(modal.quotaTab?.priorityLabel || '优先级')}</label>
                                                <div class="grid grid-cols-3 gap-2">
                                                    ${(modal.quotaTab?.priorityOptions || []).map((option) => `
                                                        <label class="cursor-pointer">
                                                            <input type="radio" name="modal-priority" value="${escapeHtml(option.value)}" class="peer hidden" ${form.priority === option.value ? 'checked' : ''}>
                                                            <div class="px-3 py-2 rounded-lg border border-dark-600 bg-dark-700/50 text-center transition-all peer-checked:border-accent-purple peer-checked:bg-accent-purple/20 peer-checked:text-accent-purple">
                                                                <div class="text-sm font-medium">${escapeHtml(option.label)}</div>
                                                            </div>
                                                        </label>
                                                    `).join('')}
                                                </div>
                                            </div>
                                            <div class="space-y-3">
                                                <div class="flex items-center justify-between">
                                                    <label class="block text-sm font-medium text-gray-300">${escapeHtml(modal.quotaTab?.expiryToggleLabel || '到期设置')}</label>
                                                    <button type="button" data-action="toggle-expiry" class="toggle-switch ${form.expiryEnabled ? 'active' : ''}"></button>
                                                </div>
                                                ${form.expiryEnabled ? `
                                                    <div class="space-y-3 pl-4 border-l-2 border-dark-600">
                                                        <div class="grid grid-cols-4 gap-2">
                                                            ${(modal.quotaTab?.expiryOptions || []).map((option) => `
                                                                <button type="button" data-action="pick-expiry" data-expiry-value="${escapeHtml(option.value)}"
                                                                    class="px-3 py-2 rounded-lg border text-xs transition-all ${String(form.expiryValue) === String(option.value) ? 'border-accent-purple bg-accent-purple/20 text-accent-purple' : 'border-dark-600 bg-dark-700/30 text-gray-300 hover:border-accent-purple'}">
                                                                    ${escapeHtml(option.label)}
                                                                </button>
                                                            `).join('')}
                                                        </div>
                                                        ${String(form.expiryValue) === 'custom' ? `
                                                            <input id="modal-custom-expiry" type="date" class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-white text-sm" value="${escapeHtml(form.customExpiry)}">
                                                        ` : ''}
                                                        <p class="text-xs text-gray-500">${escapeHtml(modal.quotaTab?.expiryHelperText || '到期后账号将自动停用')}</p>
                                                    </div>
                                                ` : ''}
                                            </div>
                                            <div class="space-y-2">
                                                <label class="block text-sm font-medium text-gray-300">${escapeHtml(modal.quotaTab?.templateLabel || '风格模板')}</label>
                                                <div class="flex gap-2">
                                                    <select id="modal-template-select" class="flex-1 bg-dark-700 border border-dark-600 rounded-lg px-3 py-2.5 text-white focus:outline-none focus:border-accent-purple transition-all">
                                                        ${templateOptions.length > 0 ? templateOptions.map((item) => `
                                                            <option value="${escapeHtml(item.value)}" ${form.templateId === item.value ? 'selected' : ''}>${escapeHtml(item.label)}</option>
                                                        `).join('') : `
                                                            <option value="">${state.addModal.styleTemplatesLoading ? '正在加载风格模板...' : '当前插件未提供风格模板'}</option>
                                                        `}
                                                    </select>
                                                    <button data-action="preview-template" ${selectedTemplate ? '' : 'disabled'} class="px-4 py-2 bg-dark-600 hover:bg-dark-500 rounded-lg text-gray-300 text-sm transition-all flex items-center gap-2 disabled:opacity-50 disabled:cursor-not-allowed">
                                                        ${svgIcon('eye')}
                                                        ${escapeHtml(modal.quotaTab?.templatePreviewLabel || '预览')}
                                                    </button>
                                                </div>
                                                ${selectedTemplate ? `
                                                    <div class="text-xs text-gray-500">
                                                        当前已选择：<span class="text-gray-300">${escapeHtml(selectedTemplate.label)}</span>${selectedTemplate.description ? ` · ${escapeHtml(selectedTemplate.description)}` : ''}
                                                    </div>
                                                ` : ''}
                                                ${state.addModal.styleTemplatesError ? `
                                                    <div class="text-xs text-accent-red">${escapeHtml(state.addModal.styleTemplatesError)}</div>
                                                ` : ''}
                                            </div>
                                        </div>
                                    ` : ''}

                                    ${form.activeTab === 'login' ? `
                                        <div class="space-y-4">
                                            <p class="text-xs text-gray-500">${escapeHtml(modal.loginTab?.description || '选择至少一种登录方式进行配置')}</p>
                                            ${(modal.loginTab?.methods || []).map((method) => `
                                                <div class="bg-dark-700/30 rounded-xl p-4 border border-dark-600 space-y-3">
                                                    <div class="flex items-center justify-between gap-3">
                                                        <div class="flex items-center gap-3">
                                                            <button type="button" data-action="toggle-login-method" data-login-method="${escapeHtml(method.id)}"
                                                                class="toggle-switch ${form.loginMethods?.[method.id] ? 'active' : ''}"></button>
                                                            <div>
                                                                <div class="text-sm font-medium text-white">${escapeHtml(method.label)}</div>
                                                                <div class="text-xs text-gray-500">${escapeHtml(method.description)}</div>
                                                            </div>
                                                        </div>
                                                        ${method.badgeLabel ? `<span class="text-xs ${toneClasses('cyan').soft} px-2 py-1 rounded">${escapeHtml(method.badgeLabel)}</span>` : ''}
                                                    </div>
                                                    ${form.loginMethods?.[method.id] ? `
                                                        ${method.buttonLabel ? `
                                                            <button type="button" data-action="start-qrcode-login" data-method-id="${escapeHtml(method.id)}"
                                                                class="w-full py-2 bg-accent-purple/20 hover:bg-accent-purple/30 text-accent-purple rounded-lg text-sm transition-all flex items-center justify-center gap-2">
                                                                ${svgIcon('bolt')}
                                                                ${escapeHtml(method.buttonLabel)}
                                                            </button>
                                                        ` : ''}
                                                        ${(method.fields || []).map((field) => `
                                                            <div class="space-y-2">
                                                                <label class="block text-xs text-gray-500">${escapeHtml(field.label)}</label>
                                                                <input data-form-field="${escapeHtml(field.id)}" type="${escapeHtml(field.type)}"
                                                                    class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-purple"
                                                                    placeholder="${escapeHtml(field.placeholder)}"
                                                                    value="${escapeHtml(form[field.id] || '')}">
                                                            </div>
                                                        `).join('')}
                                                    ` : ''}
                                                </div>
                                            `).join('')}
                                            <button data-action="test-connection" ${enabledLoginMethods.length === 0 || state.addModal.testing ? 'disabled' : ''}
                                                class="w-full py-3 rounded-lg transition-all flex items-center justify-center gap-2 ${enabledLoginMethods.length === 0 ? 'bg-dark-600 text-gray-500 cursor-not-allowed' : 'bg-accent-purple text-white hover:bg-accent-purple/80'} ${state.addModal.testing ? 'opacity-80' : ''}">
                                                ${svgIcon(state.addModal.testing ? 'sync' : 'bolt')}
                                                ${escapeHtml(state.addModal.testing ? '连接测试中...' : modal.loginTab.testButtonLabel)}
                                            </button>
                                        </div>
                                    ` : ''}

                                    ${form.activeTab === 'advanced' ? `
                                        <div class="space-y-3">
                                            <div>
                                                <label class="block text-sm font-medium text-gray-300 mb-2">${escapeHtml(modal.advancedTab.jsonLabel)}</label>
                                                <p class="text-xs text-gray-500 mb-3">${escapeHtml(modal.advancedTab.jsonDescription)}</p>
                                            </div>
                                            <textarea id="modal-advanced-json"
                                                class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-3 text-sm text-white focus:outline-none focus:border-accent-purple transition-all h-64 font-mono resize-none">${escapeHtml(form.advancedJson)}</textarea>
                                            <div class="flex gap-3 text-xs">
                                                ${modal.advancedTab.helperLinks.map((item) => `<button type="button" class="text-accent-cyan hover:text-accent-cyan/80 transition-colors">${escapeHtml(item)}</button>`).join('')}
                                            </div>
                                        </div>
                                    ` : ''}
                                </div>
                            </div>
                        </div>
                    </div>

                    <div class="flex justify-between items-center p-6 border-t border-dark-600/50 bg-dark-800/50 rounded-b-2xl">
                        ${isEditMode ? '<div class="text-sm text-gray-500">编辑模式下仅保存当前账号配置</div>' : `
                        <label class="flex items-center gap-2 text-sm text-gray-400 cursor-pointer">
                            <input id="modal-enable-after-create" type="checkbox" class="checkbox-custom" ${form.enableAfterCreate ? 'checked' : ''}>
                            <span>${escapeHtml(modal.footer.enableAfterCreateLabel)}</span>
                        </label>
                        `}
                        <div class="flex gap-3">
                            <button data-action="close-add-modal"
                                class="px-5 py-2.5 rounded-lg border border-dark-600 text-gray-400 hover:text-white hover:border-gray-500 transition-all">
                                ${escapeHtml(modal.footer.cancelLabel)}
                            </button>
                            <button data-action="submit-account" ${state.addModal.submitting ? 'disabled' : ''}
                                class="px-5 py-2.5 rounded-lg bg-accent-purple text-white hover:bg-accent-purple/80 transition-all shadow-lg shadow-accent-purple/20 flex items-center gap-2 ${state.addModal.submitting ? 'opacity-80' : ''}">
                                ${svgIcon('check')}
                                ${escapeHtml(state.addModal.submitting ? '创建中...' : modal.footer.submitLabel)}
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    function rerenderAddModalPreservingPlatformSearch(selectionStart = null, selectionEnd = null) {
        renderAddModal();

        const input = document.getElementById('modal-platform-search');
        if (!input) {
            return;
        }

        input.focus();

        if (selectionStart !== null && selectionEnd !== null) {
            const safeStart = Math.min(selectionStart, input.value.length);
            const safeEnd = Math.min(selectionEnd, input.value.length);
            input.setSelectionRange(safeStart, safeEnd);
        }
    }

    function rerenderAddModalPreservingTagInput() {
        renderAddModal();

        const input = document.getElementById('modal-tag-input');
        if (input) {
            input.focus();
            input.setSelectionRange(input.value.length, input.value.length);
        }
    }

    function renderReauthModal() {
        const mount = document.getElementById('account-reauth-modal-mount');
        if (!mount) {
            return;
        }

        const modal = state.data.reauthModal;

        mount.innerHTML = `
            <div class="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 ${state.reauthOpen ? 'flex' : 'hidden'} items-center justify-center">
                <div class="glass-panel rounded-2xl w-full max-w-md p-6 text-center">
                    <div class="w-16 h-16 rounded-full bg-accent-red/20 flex items-center justify-center text-accent-red mx-auto mb-4">
                        ${svgIcon('warning', 'w-8 h-8')}
                    </div>
                    <h3 class="text-xl font-bold text-white mb-2">${escapeHtml(modal.title)}</h3>
                    <p class="text-gray-400 mb-6">${escapeHtml(modal.description)}</p>
                    <div class="flex gap-3">
                        <button data-action="close-reauth-modal"
                            class="flex-1 px-4 py-3 rounded-lg border border-dark-600 text-gray-400 hover:text-white transition-all">
                            ${escapeHtml(modal.cancelLabel)}
                        </button>
                        <button data-action="confirm-reauth"
                            class="flex-1 px-4 py-3 rounded-lg bg-accent-purple text-white hover:bg-accent-purple/80 transition-all">
                            ${escapeHtml(modal.confirmLabel)}
                        </button>
                    </div>
                </div>
            </div>
        `;
    }

    // ===== QR Code Login Modal =====

    function renderQrcodeModal() {
        const mount = document.getElementById('qrcode-login-modal-mount');
        if (!mount) {
            return;
        }

        const qr = state.qrcodeLogin;
        const statusConfig = getQrcodeStatusConfig(qr.status);

        mount.innerHTML = `
            <div class="fixed inset-0 bg-black/80 backdrop-blur-sm z-[60] ${qr.modalOpen ? 'flex' : 'hidden'} items-center justify-center p-4">
                <div class="glass-panel rounded-2xl w-full max-w-lg p-6">
                    <div class="flex items-center justify-between mb-6">
                        <h3 class="text-xl font-bold text-white">扫码登录</h3>
                        <button data-action="close-qrcode-modal" class="text-gray-400 hover:text-white transition-colors">
                            ${svgIcon('close', 'w-6 h-6')}
                        </button>
                    </div>

                    <div class="text-center">
                        ${renderQrcodeContent(qr, statusConfig)}
                    </div>

                    <div class="mt-6 flex gap-3">
                        ${qr.status === 'logged_in' ? `
                            <button data-action="confirm-qrcode-login" class="flex-1 px-4 py-3 rounded-lg bg-accent-purple text-white hover:bg-accent-purple/80 transition-all">
                                完成
                            </button>
                        ` : `
                            <button data-action="cancel-qrcode-login" class="flex-1 px-4 py-3 rounded-lg border border-dark-600 text-gray-400 hover:text-white hover:border-gray-500 transition-all">
                                取消
                            </button>
                            ${(qr.status === 'waiting_scan' || qr.status === 'scanned') ? `
                                <button data-action="refresh-qrcode" class="px-4 py-3 rounded-lg bg-dark-600 text-gray-300 hover:bg-dark-500 transition-all">
                                    ${svgIcon('sync', 'w-4 h-4')}
                                    刷新
                                </button>
                            ` : ''}
                        `}
                    </div>
                </div>
            </div>
        `;
    }

    function renderQrcodeContent(qr, statusConfig) {
        if (qr.status === 'logged_in') {
            return `
                <div class="mb-6">
                    <div class="w-24 h-24 mx-auto mb-4 rounded-xl bg-accent-green/20 flex items-center justify-center">
                        ${svgIcon('check', 'w-12 h-12 text-accent-green')}
                    </div>
                    <h4 class="text-lg font-semibold text-white mb-2">登录成功</h4>
                    <p class="text-gray-400">账号「${escapeHtml(qr.displayName || '新账号')}」已保存</p>
                </div>
            `;
        }

        return `
            <div class="mb-6">
                <div class="w-20 h-20 mx-auto mb-4 rounded-xl ${statusConfig.bgClass} flex items-center justify-center">
                    <div class="${statusConfig.iconClass}">${svgIcon(statusConfig.icon, 'w-10 h-10')}</div>
                </div>
                <p class="text-gray-300 mb-2">${statusConfig.text}</p>
                ${qr.statusText && qr.statusText !== statusConfig.text ? `<p class="text-sm text-gray-500">${escapeHtml(qr.statusText)}</p>` : ''}
            </div>

            ${qr.qrImageUrl ? `
                <div class="relative inline-block">
                    <img src="${qr.qrImageUrl}" alt="登录二维码" class="w-64 h-64 rounded-xl border border-dark-600 object-contain bg-white" />
                </div>
                <p class="text-xs text-gray-500 mt-3">请使用微信扫描二维码登录</p>
            ` : `
                <div class="w-64 h-64 mx-auto bg-dark-700 rounded-xl flex items-center justify-center">
                    <div class="w-8 h-8 border-2 border-accent-purple border-t-transparent rounded-full animate-spin"></div>
                </div>
            `}
        `;
    }

    function getQrcodeStatusConfig(status) {
        const configs = {
            'browser_opening': { icon: 'bolt', text: '正在打开浏览器...', bgClass: 'bg-accent-purple/20', iconClass: 'text-accent-purple' },
            'waiting_scan': { icon: 'clock', text: '等待扫码', bgClass: 'bg-accent-yellow/20', iconClass: 'text-accent-yellow' },
            'scanned': { icon: 'bolt', text: '已扫码，请在微信中确认', bgClass: 'bg-accent-cyan/20', iconClass: 'text-accent-cyan animate-pulse' },
            'logged_in': { icon: 'check', text: '登录成功', bgClass: 'bg-accent-green/20', iconClass: 'text-accent-green' },
            'expired': { icon: 'warning', text: '二维码已过期', bgClass: 'bg-accent-red/20', iconClass: 'text-accent-red' },
            'error': { icon: 'close', text: '发生错误', bgClass: 'bg-accent-red/20', iconClass: 'text-accent-red' },
            'cancelled': { icon: 'close', text: '已取消', bgClass: 'bg-gray-500/20', iconClass: 'text-gray-400' },
        };
        return configs[status] || configs['browser_opening'];
    }

    async function startQrcodeLogin(pluginId, displayName) {
        const editingAccount = parseCompositeAccountId(state.addModal.editingAccountId);
        // Open QR code modal
        state.qrcodeLogin.modalOpen = true;
        state.qrcodeLogin.active = true;
        state.qrcodeLogin.status = 'browser_opening';
        state.qrcodeLogin.statusText = '正在初始化...';
        state.qrcodeLogin.qrImageUrl = null;
        state.qrcodeLogin.accountId = editingAccount?.accountId || null;
        state.qrcodeLogin.displayName = displayName || '';
        renderQrcodeModal();

        try {
            // Start QR code login task
            const response = await fetchJson(API.qrcodeLoginStart, {
                method: 'POST',
                body: JSON.stringify({
                    plugin_id: pluginId,
                    account_id: editingAccount?.accountId || null,
                    display_name: displayName || '',
                }),
            });

            const data = response.data || response;
            state.qrcodeLogin.taskId = data.task_id;

            // Start polling status
            startQrcodePoll();

        } catch (error) {
            state.qrcodeLogin.status = 'error';
            state.qrcodeLogin.statusText = error.message || '启动失败';
            renderQrcodeModal();
        }
    }

    function startQrcodePoll() {
        // Clear existing timer
        if (state.qrcodeLogin.pollInterval) {
            clearInterval(state.qrcodeLogin.pollInterval);
        }

        // Poll status every 2 seconds
        state.qrcodeLogin.pollInterval = setInterval(async () => {
            await pollQrcodeStatus();
        }, 2000);
    }

    async function pollQrcodeStatus() {
        if (!state.qrcodeLogin.taskId) {
            stopQrcodePoll();
            return;
        }

        try {
            const response = await fetchJson(API.qrcodeLoginStatus + state.qrcodeLogin.taskId);
            const data = response.data || response;

            // Update state
            state.qrcodeLogin.status = data.status;
            state.qrcodeLogin.statusText = data.status_text || '';
            state.qrcodeLogin.qrImageUrl = data.qr_image_url || null;

            if (data.account) {
                state.qrcodeLogin.accountId = data.account.account_id;
                state.qrcodeLogin.displayName = data.account.display_name || '';
            }

            // Re-render UI
            renderQrcodeModal();

            // Check if should stop polling
            if (['logged_in', 'error', 'cancelled', 'expired'].includes(data.status)) {
                stopQrcodePoll();

                if (data.status === 'logged_in') {
                    // Login successful, refresh account list
                    await loadPageData();
                }
            }

        } catch (error) {
            console.error('Polling status failed:', error);
        }
    }

    function stopQrcodePoll() {
        if (state.qrcodeLogin.pollInterval) {
            clearInterval(state.qrcodeLogin.pollInterval);
            state.qrcodeLogin.pollInterval = null;
        }
    }

    async function cancelQrcodeLogin() {
        if (!state.qrcodeLogin.taskId) {
            closeQrcodeModal();
            return;
        }

        try {
            await fetchJson(API.qrcodeLoginCancel + state.qrcodeLogin.taskId, {
                method: 'POST',
            });
        } catch (error) {
            console.error('Cancel failed:', error);
        }

        closeQrcodeModal();
    }

    function closeQrcodeModal() {
        stopQrcodePoll();
        state.qrcodeLogin.modalOpen = false;
        state.qrcodeLogin.active = false;
        state.qrcodeLogin.taskId = null;
        state.qrcodeLogin.status = null;
        state.qrcodeLogin.qrImageUrl = null;
        renderQrcodeModal();
    }

    async function refreshQrcode() {
        if (!state.qrcodeLogin.taskId) {
            return;
        }

        state.qrcodeLogin.status = 'waiting_scan';
        state.qrcodeLogin.statusText = '正在刷新二维码...';
        state.qrcodeLogin.qrImageUrl = null;
        renderQrcodeModal();

        try {
            await fetchJson(API.qrcodeLoginRefresh + state.qrcodeLogin.taskId, {
                method: 'POST',
            });
        } catch (error) {
            console.error('Refresh failed:', error);
        }
    }

    function renderPage() {
        renderShell();
        renderHeaderSummary();
        renderPlatformCards();
        renderAccountTable();
        renderSecurityNotice();
        renderDrawer();
        renderAddModal();
        renderReauthModal();
        renderQrcodeModal();
        renderDropdown();
        renderToasts();
        syncControlValues();
        setupPlatformScroller();
        setupTableScroller();
    }

    function syncControlValues() {
        const searchInput = document.getElementById('account-search-input');
        const platformFilter = document.getElementById('account-platform-filter');
        const statusFilter = document.getElementById('account-status-filter');

        if (searchInput) {
            searchInput.value = state.filters.search;
        }
        if (platformFilter) {
            platformFilter.value = state.filters.platform;
        }
        if (statusFilter) {
            statusFilter.value = state.filters.status;
        }
    }

    function resetAddModalState(mode = 'create') {
        state.addModal.open = false;
        state.addModal.mode = mode;
        state.addModal.editingAccountId = null;
        state.addModal.testing = false;
        state.addModal.submitting = false;
        state.addModal.isComposingPlatformSearch = false;
        state.addModal.quotaDropdownOpen = false;
        state.addModal.tagSuggestions = [];
        state.addModal.tagSuggestionsOpen = false;
        state.addModal.tagInputValue = '';
        state.addModal.styleTemplatesLoading = false;
        state.addModal.styleTemplatesError = '';
        state.addModal.form = buildDefaultForm();
    }

    async function openEditModal(compositeAccountId) {
        const parsed = parseCompositeAccountId(compositeAccountId);
        if (!parsed) {
            queueToast('无法识别账号标识', 'error');
            return;
        }

        try {
            const detailUrl = API.getAccount
                .replace('<plugin_id>', encodeURIComponent(parsed.pluginId))
                .replace('<account_id>', encodeURIComponent(parsed.accountId));
            const response = await fetchJson(detailUrl);
            const account = response.data || response;

            resetAddModalState('edit');
            state.addModal.open = true;
            state.addModal.editingAccountId = compositeAccountId;
            state.addModal.form = buildFormFromAccount(account);
            renderAddModal();
            await loadStyleTemplatesForPlugin(state.addModal.form.platformId, {
                preferredTemplateId: state.addModal.form.templateId,
            });
        } catch (error) {
            queueToast(error.message || '账号配置加载失败', 'error');
        }
    }

    function buildCredentialsPayload(form, selectedMethods) {
        const credentials = {};

        if (
            selectedMethods.includes('password')
            && (form.passwordAccount?.trim() || form.passwordSecret?.trim())
        ) {
            credentials.username = form.passwordAccount?.trim() || '';
            credentials.password = form.passwordSecret?.trim() || '';
        }

        if (
            selectedMethods.includes('apiKey')
            && (form.apiKey?.trim() || form.apiSecret?.trim())
        ) {
            credentials.api_key = form.apiKey?.trim() || '';
            credentials.api_secret = form.apiSecret?.trim() || '';
        }

        return credentials;
    }

    async function deleteAccount(account) {
        // Show confirmation dialog
        const confirmMessage = state.data?.messages?.deleteConfirm || `确定要删除账号「${account.name}」吗？此操作不可恢复。`;
        if (!window.confirm(confirmMessage)) {
            return false;
        }

        try {
            // Parse account id: "plugin_id/account_id"
            const idParts = account.id.split('/');
            if (idParts.length !== 2) {
                throw new Error('无效的账号ID格式');
            }
            const [pluginId, accountId] = idParts;

            // Call backend API
            const url = API.delete
                .replace('<plugin_id>', encodeURIComponent(pluginId))
                .replace('<account_id>', encodeURIComponent(accountId));

            const response = await fetchJson(url, { method: 'DELETE' });
            const data = response.data || response;

            // Update frontend state
            state.data.table.accounts = state.data.table.accounts.filter((item) => item.id !== account.id);
            state.selectedIds.delete(account.id);
            if (state.drawerAccountId === account.id) {
                state.drawerAccountId = null;
            }

            // Re-render UI
            renderHeaderSummary();
            renderPlatformCards();
            renderAccountTable();
            renderDrawer();

            queueToast(data.message || `已删除账号「${account.name}」`, 'warning');
            return true;
        } catch (error) {
            queueToast(error.message || '删除账号失败', 'error');
            return false;
        }
    }

    async function testAccountConnection(account) {
        // Parse account id: "plugin_id/account_id"
        const idParts = account.id.split('/');
        if (idParts.length !== 2) {
            queueToast('无效的账号ID格式', 'error');
            return;
        }
        const [pluginId, accountId] = idParts;

        queueToast(`正在测试「${account.name}」的连接...`, 'info');

        try {
            // Start test connection task
            const startUrl = `/api/accounts/${encodeURIComponent(pluginId)}/${encodeURIComponent(accountId)}/test-connection`;
            const startResponse = await fetchJson(startUrl, { method: 'POST' });
            const taskId = startResponse.data?.task_id || startResponse.task_id;

            if (!taskId) {
                throw new Error('未能获取测试任务ID');
            }

            // Poll for status
            const statusUrl = `/api/accounts/test-connection/${taskId}`;
            let status = 'pending';
            let attempts = 0;
            const maxAttempts = 30; // 30 * 2s = 60s timeout

            while (status === 'pending' || status === 'running') {
                if (attempts >= maxAttempts) {
                    queueToast('测试连接超时', 'error');
                    return;
                }

                await new Promise((resolve) => setTimeout(resolve, 2000));

                const statusResponse = await fetchJson(statusUrl);
                const taskData = statusResponse.data || statusResponse;
                status = taskData.status;

                if (taskData.status_text) {
                    // Update toast with current status
                    queueToast(taskData.status_text, 'info');
                }

                attempts++;
            }

            // Handle final status
            if (status === 'success') {
                queueToast(`连接测试成功：「${account.name}」登录状态有效`, 'success');
            } else if (status === 'failed') {
                const errorMsg = startResponse.data?.error_message || '登录状态已失效，请重新登录';
                queueToast(`连接测试失败：「${account.name}」${errorMsg}`, 'error');
            }

        } catch (error) {
            queueToast(error.message || '测试连接失败', 'error');
        }
    }

    function handleAccountAction(command, accountId) {
        const account = getAllAccounts().find((item) => item.id === accountId);
        state.dropdownAccountId = null;
        renderDropdown();

        if (!account) {
            return;
        }

        if (command === 'detail' || command === 'edit') {
            openEditModal(account.id);
            return;
        }

        if (command === 'reauth') {
            state.reauthOpen = true;
            renderReauthModal();
            return;
        }

        if (command === 'delete') {
            renderDropdown(); // Close dropdown menu before async operation
            deleteAccount(account);
            return;
        }

        if (command === 'enable') {
            account.statusCode = 'online';
            account.statusLabel = '在线';
            account.statusTone = 'green';
            account.statusPulse = true;
            account.lastSyncText = '刚刚启用';
            account.lastSyncClass = 'text-accent-cyan';
            queueToast(`已启用账号「${account.name}」`);
            renderHeaderSummary();
            renderPlatformCards();
            renderAccountTable();
            renderDrawer();
            return;
        }

        const actionLabels = {
            sync: '已触发同步',
            'cancel-sync': '已取消同步',
            copy: '已复制配置',
        };

        if (command === 'test') {
            // Start connection test
            testAccountConnection(account);
            return;
        }

        queueToast(`${actionLabels[command] || '已执行操作'}：${account.name}`);
        renderDropdown(); // Close dropdown menu after action
    }

    let tagSuggestionTimeout = null;

    async function fetchTagSuggestions(query) {
        // Debounce: clear previous timeout
        if (tagSuggestionTimeout) {
            clearTimeout(tagSuggestionTimeout);
        }

        // Set new timeout
        tagSuggestionTimeout = setTimeout(async () => {
            try {
                const response = await fetchJson(`${API.listTags}?q=${encodeURIComponent(query)}`);
                const tags = response.data?.tags || response.tags || [];
                state.addModal.tagSuggestions = tags.slice(0, 8); // Limit to 8 suggestions
                state.addModal.tagSuggestionsOpen = tags.length > 0;
                rerenderAddModalPreservingTagInput();
            } catch (error) {
                // Silently fail for tag suggestions
                state.addModal.tagSuggestions = [];
                state.addModal.tagSuggestionsOpen = false;
            }
        }, 200); // 200ms debounce
    }

    async function testConnection() {
        if (state.addModal.testing) {
            return;
        }

        const form = state.addModal.form;
        const selectedMethods = Object.keys(form.loginMethods).filter((key) => form.loginMethods[key]);
        if (selectedMethods.length === 0) {
            queueToast('请至少启用一种登录方式后再测试连接。', 'warning');
            return;
        }

        state.addModal.testing = true;
        renderAddModal();

        try {
            const response = await fetchJson(API.testConnection, {
                method: 'POST',
                body: JSON.stringify({
                    platformId: form.platformId,
                    accountName: form.accountName,
                    loginMethods: selectedMethods,
                }),
            });
            queueToast(response.message);
        } catch (error) {
            queueToast(error.message || '连接测试失败', 'error');
        } finally {
            state.addModal.testing = false;
            renderAddModal();
        }
    }

    function formatAccountForTable(account, platformCatalog) {
        // Format raw account record to frontend table format.
        const platformId = account.plugin_id || '';
        const platformInfo = platformCatalog?.items?.find(p => p.id === platformId) || {};
        const config = account.config || {};
        const statusCode = config.status || 'offline';
        const priorityCode = config.priority_code || config.priority || 'normal';

        const statusLabels = { online: '在线', offline: '离线', error: '异常', syncing: '同步中' };
        const statusTones = { online: 'green', offline: 'gray', error: 'red', syncing: 'yellow' };
        const priorityLabels = { high: '高', normal: '中', low: '低' };
        const priorityClasses = {
            high: 'text-accent-red bg-accent-red/10',
            normal: 'text-accent-cyan bg-accent-cyan/10',
            low: 'text-gray-400 bg-gray-500/10'
        };

        const tagsData = config.tags || [];
        const tagsList = tagsData.map(tag => {
            if (typeof tag === 'string') {
                return { label: tag, className: 'bg-accent-purple/20 text-accent-purple' };
            }
            return tag;
        });

        return {
            id: `${platformId}/${account.account_id}`,
            name: account.display_name || '未命名账号',
            handle: account.account_id || '',
            avatarClass: platformInfo.avatarClass || 'bg-accent-purple text-white',
            avatarText: (account.display_name || '未')[0],
            platformId: platformId,
            statusCode: statusCode,
            statusLabel: statusLabels[statusCode] || '未知',
            statusTone: statusTones[statusCode] || 'gray',
            statusPulse: statusCode === 'online',
            priorityCode: priorityCode,
            priorityLabel: priorityLabels[priorityCode] || '中',
            priorityClass: priorityClasses[priorityCode] || priorityClasses.normal,
            tags: tagsList,
            monthlyPublished: { text: '0', percent: 0, barClass: 'bg-accent-purple' },
            quota: { typeLabel: '包月', typeTone: 'purple', valueText: '0/150', percent: 0, barClass: 'bg-accent-cyan' },
            lastSyncText: '从未同步',
            lastSyncClass: 'text-gray-400',
            secondaryAction: { type: 'sync', label: '同步', icon: 'sync', toneClass: 'text-accent-cyan' },
            menuActions: [
                { type: 'detail', label: '查看详情', tone: 'default' },
                { type: 'test', label: '测试连接', tone: 'default' },
                { type: 'delete', label: '删除账号', tone: 'danger' }
            ],
            drawer: {
                statusTone: statusTones[statusCode] || 'gray',
                statusText: statusLabels[statusCode] || '未知',
                stats: [
                    { label: '累计发布', value: '0', hint: '篇文章' },
                    { label: '成功率', value: '100%', hint: '最近30天' }
                ]
            }
        };
    }

    async function submitAccount() {
        if (state.addModal.submitting) {
            return;
        }

        const form = state.addModal.form;
        if (!form) {
            queueToast('表单未初始化，请刷新页面重试。', 'error');
            return;
        }

        if (!form.platformId || !form.accountName?.trim()) {
            queueToast('请先填写平台和账号名称。', 'warning');
            return;
        }

        state.addModal.submitting = true;
        renderAddModal();

        try {
            const isEditMode = state.addModal.mode === 'edit';
            const editingAccount = parseCompositeAccountId(state.addModal.editingAccountId);
            const loginMethodsValue = form.loginMethods
                ? Object.keys(form.loginMethods).filter((key) => form.loginMethods[key])
                : [];
            let advancedConfig = {};

            if (form.advancedJson?.trim()) {
                try {
                    advancedConfig = JSON.parse(form.advancedJson);
                } catch (error) {
                    throw new Error('高级配置必须是合法 JSON');
                }
                if (advancedConfig === null || Array.isArray(advancedConfig) || typeof advancedConfig !== 'object') {
                    throw new Error('高级配置必须是 JSON 对象');
                }
            }

            const configPayload = {
                author_name: form.authorName?.trim() || '',
                tags: form.tags || [],
                quota_group_id: form.quotaGroup || '',
                priority_code: form.priority || 'high',
                template_id: form.templateId || 'default',
                marktrans_style_id: Number(form.templateId || 0),
                daily_limit: Number(form.daily || 0),
                weekly_limit: Number(form.weekly || 0),
                monthly_limit: Number(form.monthly || 0),
                advanced: advancedConfig,
                login_methods: loginMethodsValue,
            };

            if (form.expiryEnabled) {
                configPayload.expires_at = form.customExpiry || null;
                configPayload.expires_after_days = form.customExpiry ? null : Number(form.expiryValue || 0);
            } else {
                configPayload.expires_at = null;
                configPayload.expires_after_days = null;
            }

            const credentialsPayload = buildCredentialsPayload(form, loginMethodsValue);

            const response = await fetchJson(API.create, {
                method: 'POST',
                body: JSON.stringify({
                    accountId: isEditMode ? editingAccount?.accountId || '' : '',
                    platformId: form.platformId,
                    accountName: form.accountName.trim(),
                    accountDescription: form.accountDescription?.trim() || '',
                    authorName: form.authorName?.trim() || '',
                    tags: form.tags || [],
                    quotaGroup: form.quotaGroup || '',
                    priority: form.priority || 'high',
                    templateId: form.templateId || 'default',
                    loginMethods: loginMethodsValue,
                    enableAfterCreate: form.enableAfterCreate ?? true,
                    daily: Number(form.daily || 0),
                    weekly: Number(form.weekly || 0),
                    monthly: Number(form.monthly || 0),
                    expiryEnabled: form.expiryEnabled,
                    expiryValue: form.expiryValue,
                    customExpiry: form.customExpiry || '',
                    advancedJson: advancedConfig,
                    config: configPayload,
                    credentials: Object.keys(credentialsPayload).length > 0 ? credentialsPayload : undefined,
                }),
            });

            // Handle API response format: { ok: true, data: { message, account } }
            const data = response.data || response;
            const account = data.account;
            const message = data.message || '账号添加成功';

            if (!account) {
                throw new Error('服务器返回数据格式错误');
            }

            // Format account for frontend table display
            resetAddModalState();
            await loadPageData();
            queueToast(isEditMode ? '账号保存成功' : message);
        } catch (error) {
            state.addModal.submitting = false;
            renderAddModal();
            queueToast(error.message || '创建账号失败', 'error');
        }
    }

    function setupPlatformScroller() {
        const platformScroll = document.getElementById('platformScroll');
        const scrollLeftHint = document.getElementById('scrollLeftHint');
        const scrollRightHint = document.getElementById('scrollRightHint');

        if (!platformScroll || !scrollLeftHint || !scrollRightHint || platformScroll.dataset.bound === 'true') {
            return;
        }

        const updateHints = () => {
            const maxScroll = platformScroll.scrollWidth - platformScroll.clientWidth;
            const currentScroll = platformScroll.scrollLeft;
            scrollLeftHint.classList.toggle('opacity-0', currentScroll <= 10);
            scrollLeftHint.classList.toggle('opacity-100', currentScroll > 10);
            scrollRightHint.classList.toggle('opacity-0', currentScroll >= maxScroll - 10);
            scrollRightHint.classList.toggle('opacity-100', currentScroll < maxScroll - 10);
        };

        platformScroll.addEventListener('wheel', (event) => {
            if (Math.abs(event.deltaY) > Math.abs(event.deltaX)) {
                event.preventDefault();
                platformScroll.scrollLeft += event.deltaY * 1.2;
                updateHints();
            }
        }, { passive: false });

        platformScroll.addEventListener('scroll', updateHints, { passive: true });
        window.addEventListener('resize', updateHints, { passive: true });
        platformScroll.dataset.bound = 'true';
        updateHints();
    }

    function setupTableScroller() {
        const tableWrapper = document.getElementById('accountTableWrapper');
        if (!tableWrapper || tableWrapper.dataset.bound === 'true') {
            return;
        }

        let dragging = false;
        let startY = 0;
        let startScrollTop = 0;

        tableWrapper.addEventListener('mousedown', (event) => {
            dragging = true;
            startY = event.pageY;
            startScrollTop = tableWrapper.scrollTop;
            tableWrapper.style.cursor = 'grabbing';
        });

        document.addEventListener('mousemove', (event) => {
            if (!dragging) {
                return;
            }
            tableWrapper.scrollTop = startScrollTop - (event.pageY - startY);
            // Close dropdown when scrolling via drag
            if (state.dropdownAccountId) {
                state.dropdownAccountId = null;
                renderDropdown();
            }
        });

        document.addEventListener('mouseup', () => {
            dragging = false;
            tableWrapper.style.cursor = 'grab';
        });

        // Close dropdown when scrolling via wheel
        tableWrapper.addEventListener('scroll', () => {
            if (state.dropdownAccountId) {
                state.dropdownAccountId = null;
                renderDropdown();
            }
        }, { passive: true });

        tableWrapper.dataset.bound = 'true';
    }

    // Close dropdown on window scroll
    window.addEventListener('scroll', () => {
        if (state.dropdownAccountId) {
            state.dropdownAccountId = null;
            renderDropdown();
        }
    }, { passive: true });

    async function loadPageData() {
        renderLoading();

        try {
            const response = await fetchJson(API.pageData);
            // Handle both wrapped and direct response formats
            state.data = response.data || response;
            resetAddModalState();
            applyInitialFiltersFromQuery();
            renderPage();
        } catch (error) {
            renderError(error.message || '账号管理数据加载失败');
        }
    }

    root.addEventListener('click', (event) => {
        if (event.target.id === 'addModal') {
            resetAddModalState();
            renderAddModal();
            return;
        }

        const actionTarget = event.target.closest('[data-action]');
        if (!actionTarget) {
            return;
        }

        const action = actionTarget.dataset.action;
        const accountId = actionTarget.dataset.accountId;

        if (action === 'retry-load') {
            loadPageData();
            return;
        }

        if (!state.data) {
            return;
        }

        if (action === 'open-add-modal') {
            resetAddModalState('create');
            state.addModal.open = true;
            renderAddModal();
            loadStyleTemplatesForPlugin(state.addModal.form?.platformId, {
                preferredTemplateId: state.addModal.form?.templateId,
            });
            return;
        }

        if (action === 'close-add-modal') {
            resetAddModalState();
            renderAddModal();
            return;
        }

        if (action === 'filter-platform-card') {
            state.filters.platform = actionTarget.dataset.platformId || 'all';
            state.pagination.currentPage = 1;
            renderPlatformCards();
            renderAccountTable();
            syncControlValues();
            return;
        }

        if (action === 'go-page') {
            state.pagination.currentPage = Number(actionTarget.dataset.page || state.pagination.currentPage);
            renderAccountTable();
            return;
        }

        if (action === 'toggle-select-all') {
            const visibleIds = getCurrentPageAccounts(getFilteredAccounts()).map((account) => account.id);
            const shouldSelectAll = visibleIds.some((id) => !state.selectedIds.has(id));
            visibleIds.forEach((id) => {
                if (shouldSelectAll) {
                    state.selectedIds.add(id);
                } else {
                    state.selectedIds.delete(id);
                }
            });
            renderAccountTable();
            return;
        }

        if (action === 'open-edit-modal') {
            openEditModal(accountId);
            return;
        }

        if (action === 'open-drawer') {
            if (actionTarget.tagName === 'BUTTON' && actionTarget.classList.contains('p-2')) {
                openEditModal(accountId);
                return;
            }
            state.drawerAccountId = accountId || null;
            renderDrawer();
            return;
        }

        if (action === 'close-drawer') {
            state.drawerAccountId = null;
            renderDrawer();
            return;
        }

        if (action === 'toggle-dropdown') {
            state.dropdownAccountId = state.dropdownAccountId === accountId ? null : accountId;
            renderDropdown();
            return;
        }

        if (action === 'account-action') {
            handleAccountAction(actionTarget.dataset.accountCommand, accountId);
            return;
        }

        if (action === 'security-check') {
            queueToast('伪后端场景下已完成一次账号安全扫描。');
            return;
        }

        if (action === 'select-modal-platform') {
            state.addModal.form.platformId = actionTarget.dataset.platformId || state.addModal.form.platformId;
            state.addModal.form.templateId = '';
            renderAddModal();
            loadStyleTemplatesForPlugin(state.addModal.form.platformId);
            return;
        }

        if (action === 'add-tag') {
            const input = document.getElementById('modal-tag-input');
            const value = input?.value.trim();
            if (value) {
                if (state.addModal.form.tags.includes(value)) {
                    queueToast(`标签「${value}」已存在，请勿重复添加`, 'warning');
                } else {
                    state.addModal.form.tags.push(value);
                    state.addModal.tagInputValue = '';
                    state.addModal.tagSuggestionsOpen = false;
                    renderAddModal();
                }
            }
            return;
        }

        if (action === 'select-tag-suggestion') {
            const tag = actionTarget.dataset.tag;
            if (tag) {
                if (state.addModal.form.tags.includes(tag)) {
                    queueToast(`标签「${tag}」已存在，请勿重复添加`, 'warning');
                } else {
                    state.addModal.form.tags.push(tag);
                }
                state.addModal.tagInputValue = '';
                state.addModal.tagSuggestionsOpen = false;
                renderAddModal();
            }
            return;
        }

        if (action === 'remove-tag') {
            state.addModal.form.tags = state.addModal.form.tags.filter((tag) => tag !== actionTarget.dataset.tag);
            renderAddModal();
            return;
        }

        if (action === 'switch-add-tab') {
            state.addModal.form.activeTab = actionTarget.dataset.tabId || state.addModal.form.activeTab;
            renderAddModal();
            return;
        }

        if (action === 'toggle-quota-dropdown') {
            state.addModal.quotaDropdownOpen = !state.addModal.quotaDropdownOpen;
            renderAddModal();
            return;
        }

        if (action === 'select-quota-group') {
            const value = actionTarget.dataset.value;
            state.addModal.form.quotaGroup = value;
            state.addModal.quotaDropdownOpen = false;
            renderAddModal();
            return;
        }

        if (action === 'toggle-expiry') {
            state.addModal.form.expiryEnabled = !state.addModal.form.expiryEnabled;
            renderAddModal();
            return;
        }

        if (action === 'pick-expiry') {
            const value = actionTarget.dataset.expiryValue;
            state.addModal.form.expiryValue = value;
            if (value !== 'custom') {
                state.addModal.form.customExpiry = '';
            }
            renderAddModal();
            return;
        }

        if (action === 'toggle-login-method') {
            const method = actionTarget.dataset.loginMethod;
            state.addModal.form.loginMethods[method] = !state.addModal.form.loginMethods[method];
            renderAddModal();
            return;
        }

        if (action === 'preview-template' && state.addModal.form?.platformId) {
            const selectedTemplate = getStyleTemplateState(state.addModal.form.platformId)
                .items
                .find((item) => item.value === String(state.addModal.form?.templateId || ''));
            if (!selectedTemplate) {
                queueToast('请先选择一个风格模板', 'warning');
                return;
            }
            queueToast(`当前风格模板：${selectedTemplate.label}`, 'info');
            return;
        }

        if (action === 'preview-template') {
            queueToast('当前为伪后端场景，模板预览入口已预留。');
            return;
        }

        if (action === 'test-connection') {
            testConnection();
            return;
        }

        if (action === 'submit-account') {
            submitAccount();
            return;
        }

        if (action === 'start-qrcode-login') {
            const form = state.addModal.form;
            if (!form) {
                queueToast('请先选择平台', 'warning');
                return;
            }
            const methodId = actionTarget.dataset.methodId;
            startQrcodeLogin(form.platformId, form.accountName);
            return;
        }

        if (action === 'close-reauth-modal') {
            state.reauthOpen = false;
            renderReauthModal();
            return;
        }

        if (action === 'confirm-reauth') {
            state.reauthOpen = false;
            renderReauthModal();
            queueToast('已触发重新授权流程，请在真实环境接入扫码或登录逻辑。');
            return;
        }

        if (action === 'batch-delete') {
            queueToast(`已选择 ${state.selectedIds.size} 个账号，批量删除为演示操作。`, 'warning');
            return;
        }

        if (action === 'batch-enable') {
            queueToast(`已选择 ${state.selectedIds.size} 个账号，批量启用为演示操作。`);
        }
    });

    root.addEventListener('change', (event) => {
        const target = event.target;
        if (!(target instanceof HTMLInputElement || target instanceof HTMLSelectElement || target instanceof HTMLTextAreaElement)) {
            return;
        }

        if (target.id === 'account-platform-filter') {
            state.filters.platform = target.value;
            state.pagination.currentPage = 1;
            renderPlatformCards();
            renderAccountTable();
            return;
        }

        if (target.id === 'account-status-filter') {
            state.filters.status = target.value;
            state.pagination.currentPage = 1;
            renderAccountTable();
            return;
        }

        if (target.classList.contains('account-checkbox')) {
            const accountId = target.dataset.accountId;
            if (!accountId) {
                return;
            }
            if (target.checked) {
                state.selectedIds.add(accountId);
            } else {
                state.selectedIds.delete(accountId);
            }
            renderAccountTable();
            return;
        }

        if (target.name === 'modal-priority') {
            state.addModal.form.priority = target.value;
            return;
        }

        if (target.id === 'modal-quota-group') {
            state.addModal.form.quotaGroup = target.value;
            renderAddModal();
            return;
        }

        if (target.id === 'modal-template-select') {
            state.addModal.form.templateId = target.value;
            return;
        }

        if (target.id === 'modal-custom-expiry') {
            state.addModal.form.customExpiry = target.value;
            return;
        }

        if (target.id === 'modal-enable-after-create') {
            state.addModal.form.enableAfterCreate = target.checked;
        }
    });

    root.addEventListener('input', (event) => {
        const target = event.target;
        if (!(target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement)) {
            return;
        }

        if (target.id === 'account-search-input') {
            state.filters.search = target.value;
            state.pagination.currentPage = 1;
            renderAccountTable();
            return;
        }

        if (target.id === 'modal-platform-search') {
            const selectionStart = target.selectionStart ?? target.value.length;
            const selectionEnd = target.selectionEnd ?? target.value.length;
            state.addModal.form.platformSearch = target.value;
            if (!state.addModal.isComposingPlatformSearch) {
                rerenderAddModalPreservingPlatformSearch(selectionStart, selectionEnd);
            }
            return;
        }

        if (target.id === 'modal-account-name') {
            state.addModal.form.accountName = target.value;
            return;
        }

        if (target.id === 'modal-author-name') {
            state.addModal.form.authorName = target.value;
            return;
        }

        if (target.id === 'modal-account-description') {
            state.addModal.form.accountDescription = target.value;
            return;
        }

        if (target.id === 'modal-advanced-json') {
            state.addModal.form.advancedJson = target.value;
            return;
        }

        if (target.id === 'modal-tag-input') {
            state.addModal.tagInputValue = target.value;
            // Fetch tag suggestions with debounce
            const value = target.value.trim();
            if (value.length > 0) {
                fetchTagSuggestions(value);
            } else {
                state.addModal.tagSuggestions = [];
                state.addModal.tagSuggestionsOpen = false;
                rerenderAddModalPreservingTagInput();
            }
            return;
        }

        if (target.dataset.formField) {
            state.addModal.form[target.dataset.formField] = target.value;
        }
    });

    root.addEventListener('compositionstart', (event) => {
        const target = event.target;
        if (target instanceof HTMLInputElement && target.id === 'modal-platform-search') {
            state.addModal.isComposingPlatformSearch = true;
        }
    });

    root.addEventListener('compositionend', (event) => {
        const target = event.target;
        if (target instanceof HTMLInputElement && target.id === 'modal-platform-search') {
            state.addModal.isComposingPlatformSearch = false;
            state.addModal.form.platformSearch = target.value;
            const selectionStart = target.selectionStart ?? target.value.length;
            const selectionEnd = target.selectionEnd ?? target.value.length;
            rerenderAddModalPreservingPlatformSearch(selectionStart, selectionEnd);
        }
    });

    root.addEventListener('keydown', (event) => {
        const target = event.target;
        if (!(target instanceof HTMLInputElement)) {
            return;
        }

        if (target.id === 'modal-platform-search' && event.key === 'Enter') {
            event.preventDefault();
            const selectionStart = target.selectionStart ?? target.value.length;
            const selectionEnd = target.selectionEnd ?? target.value.length;
            rerenderAddModalPreservingPlatformSearch(selectionStart, selectionEnd);
            return;
        }

        if (target.id === 'modal-tag-input' && event.key === 'Enter') {
            event.preventDefault();
            const value = target.value.trim();
            if (value && !state.addModal.form.tags.includes(value)) {
                state.addModal.form.tags.push(value);
                renderAddModal();
            }
        }
    });

    root.addEventListener('dblclick', (event) => {
        const row = event.target.closest('[data-account-id]');
        if (!row || !row.dataset.accountId) {
            return;
        }
        state.drawerAccountId = row.dataset.accountId;
        renderDrawer();
    });

    document.addEventListener('click', (event) => {
        // Close dropdown when clicking outside (but not on the dropdown menu itself)
        const isClickOnDropdown = event.target.closest('#account-dropdown-mount');
        const isClickOnTrigger = event.target.closest('[data-dropdown-container]');
        if (!isClickOnTrigger && !isClickOnDropdown && state.dropdownAccountId) {
            state.dropdownAccountId = null;
            renderDropdown();
        }
        // Close quota group dropdown when clicking outside
        if (!event.target.closest('#quota-group-dropdown-container') && state.addModal.quotaDropdownOpen) {
            state.addModal.quotaDropdownOpen = false;
            renderAddModal();
        }
        // Close tag suggestions dropdown when clicking outside
        if (!event.target.closest('#tag-input-container') && state.addModal.tagSuggestionsOpen) {
            state.addModal.tagSuggestionsOpen = false;
            renderAddModal();
        }
    });

    // QR code modal click handler (separate from root because it's outside the main container)
    const qrcodeModalMount = document.getElementById('qrcode-login-modal-mount');
    if (qrcodeModalMount) {
        qrcodeModalMount.addEventListener('click', (event) => {
            const actionTarget = event.target.closest('[data-action]');
            if (!actionTarget) {
                return;
            }

            const action = actionTarget.dataset.action;

            if (action === 'close-qrcode-modal') {
                closeQrcodeModal();
                return;
            }

            if (action === 'cancel-qrcode-login') {
                cancelQrcodeLogin();
                return;
            }

            if (action === 'confirm-qrcode-login') {
                closeQrcodeModal();
                queueToast('账号添加成功');
                return;
            }

            if (action === 'refresh-qrcode') {
                refreshQrcode();
                return;
            }
        });
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', loadPageData);
    } else {
        loadPageData();
    }
})();
