(() => {
    const PAGE_DATA_ENDPOINT = '/api/settings/page-data';
    const state = {
        data: null,
        confirmAction: null,
        autoSaveTimer: null,
        performanceTimer: null,
    };

    const root = document.getElementById('system-settings-page');
    if (!root) {
        console.error('Settings page root not found');
        return;
    }

    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init, { once: true });
    } else {
        init();
    }

    function init() {
        bindRootEvents();
        bindGlobalEvents();
        loadPage();
    }

    function bindRootEvents() {
        root.addEventListener('click', handleClick);
        root.addEventListener('input', handleInput);
        root.addEventListener('change', handleChange);
    }

    function bindGlobalEvents() {
        window.addEventListener('scroll', updateActiveNavigation, { passive: true });
        document.addEventListener('keydown', handleKeydown);
    }

    async function loadPage() {
        showLoading();

        try {
            const response = await fetchJson(PAGE_DATA_ENDPOINT);
            if (!response.ok) {
                throw new Error(response.message || 'Failed to load settings');
            }
            state.data = response.data;
            renderPage();
            syncPerformanceMonitor();
            updateActiveNavigation();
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
        if (!state.data) {
            return;
        }

        const contentEl = root.querySelector('[data-page-content]');
        if (!contentEl) {
            console.error('Page content element not found');
            return;
        }

        const loadingEl = root.querySelector('[data-page-loading]');
        const errorEl = root.querySelector('[data-page-error]');

        if (loadingEl) loadingEl.classList.add('hidden');
        if (errorEl) errorEl.classList.add('hidden');

        contentEl.innerHTML = buildPageMarkup(state.data);
        contentEl.innerHTML += buildConfirmModal(state.data.modals?.confirm || {});

        syncAllRanges();
        syncDeveloperPanelVisibility();
    }

    function handleClick(event) {
        const target = event.target;

        const retryBtn = target.closest('[data-retry-btn]');
        if (retryBtn) {
            event.preventDefault();
            loadPage();
            return;
        }

        if (target.id === 'confirmModal') {
            hideConfirmModal();
            return;
        }

        const navItem = target.closest('[data-nav-target]');
        if (navItem) {
            event.preventDefault();
            scrollToSection(navItem.dataset.navTarget);
            return;
        }

        const actionButton = target.closest('[data-action]');
        if (actionButton) {
            event.preventDefault();
            handleAction(actionButton);
            return;
        }

        const toggle = target.closest('[data-role="toggle"]');
        if (toggle) {
            event.preventDefault();
            toggleSwitch(toggle);
            return;
        }

        const themeOption = target.closest('[data-theme-value]');
        if (themeOption) {
            event.preventDefault();
            selectTheme(themeOption.dataset.settingId, themeOption.dataset.themeValue);
            return;
        }

        const restoreButton = target.closest('[data-restore-default]');
        if (restoreButton) {
            event.preventDefault();
            restoreDefaultValue(restoreButton.dataset.settingId);
            return;
        }
    }

    function handleInput(event) {
        const target = event.target;

        if (target.matches('[data-marker-input]')) {
            const preview = root.querySelector(`[data-marker-preview="${target.dataset.settingId}"]`);
            if (preview) {
                preview.textContent = target.value;
            }
        }

        if (target.matches('input[type="range"][data-range-output]')) {
            updateRangeDisplay(target);
        }

        if (isFormElement(target)) {
            scheduleAutoSave();
        }
    }

    function handleChange(event) {
        if (isFormElement(event.target)) {
            scheduleAutoSave();
        }
    }

    function handleKeydown(event) {
        if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 's') {
            event.preventDefault();
            triggerSave();
            return;
        }

        if (event.key === 'Escape') {
            hideConfirmModal();
        }
    }

    async function handleAction(button) {
        const action = button.dataset.action;

        switch (action) {
            case 'check-update':
                await handleCheckUpdate(button);
                break;
            case 'save-settings':
                await triggerSave(button);
                break;
            case 'clear-cache':
                confirmRemoteAction('clearCache', async () => {
                    const response = await postJson(state.data.api.clearCache);
                    if (response.usedSpace) {
                        updateStatValue('runtimeStoragePath', 'usedSpace', response.usedSpace);
                    }
                    showToast(response.message, 'success');
                });
                break;
            case 'reset-settings':
                confirmRemoteAction('resetSettings', async () => {
                    const response = await postJson(state.data.api.resetSettings);
                    if (response.pageData) {
                        state.data = response.pageData;
                        renderPage();
                        syncPerformanceMonitor();
                        updateActiveNavigation();
                    }
                    showToast(response.message, 'success');
                });
                break;
            case 'clear-all-data':
                confirmRemoteAction('clearAllData', async () => {
                    const response = await postJson(state.data.api.clearAllData);
                    if (response.pageData) {
                        state.data = response.pageData;
                        renderPage();
                        syncPerformanceMonitor();
                        updateActiveNavigation();
                    }
                    showToast(response.message, 'success');
                });
                break;
            case 'export-config':
                await exportConfig();
                break;
            case 'passive-message':
                showToast(button.dataset.message || state.data.ui.defaultPassiveMessage, 'info');
                break;
            case 'modal-close':
                hideConfirmModal();
                break;
            case 'modal-confirm':
                await executeConfirm();
                break;
            default:
                break;
        }
    }

    async function handleCheckUpdate(button) {
        const labels = state.data.header.actions.checkUpdate;
        const original = button.innerHTML;

        try {
            setButtonBusy(button, labels.loadingLabel);
            const response = await postJson(state.data.api.checkUpdate);
            setButtonSuccess(button, labels.successLabel);
            showToast(response.message, 'success');
            restoreButton(button, original, 1800);
        } catch (error) {
            restoreButton(button, original, 0);
            showToast(error.message || '检查更新失败', 'error');
        }
    }

    async function triggerSave(button) {
        const saveButton = button || root.querySelector('[data-action="save-settings"]');
        if (!saveButton || !state.data) {
            return;
        }

        const labels = state.data.header.actions.saveSettings;
        const original = saveButton.innerHTML;

        try {
            setButtonBusy(saveButton, '保存中...');
            const response = await postJson(state.data.api.saveSettings, {
                settings: collectSettings(),
            });
            setButtonSuccess(saveButton, '已保存');
            showToast(response.message, 'success');
            restoreButton(saveButton, original, 1800);
        } catch (error) {
            restoreButton(saveButton, original, 0);
            showToast(error.message || '保存失败', 'error');
        }
    }

    function confirmRemoteAction(actionKey, callback) {
        const config = state.data.actions[actionKey] || {};
        showConfirmModal(
            config.confirmTitle || state.data.modals.confirm.title,
            config.confirmMessage || state.data.modals.confirm.message,
            callback,
        );
    }

    function showConfirmModal(title, message, callback) {
        const modal = root.querySelector('#confirmModal');
        const titleNode = root.querySelector('#confirmTitle');
        const messageNode = root.querySelector('#confirmMessage');

        if (!modal || !titleNode || !messageNode) {
            return;
        }

        titleNode.textContent = title;
        messageNode.textContent = message;
        state.confirmAction = callback;
        modal.classList.remove('hidden');
        modal.classList.add('flex');

        const content = root.querySelector('#confirmModalContent');
        requestAnimationFrame(() => {
            if (content) {
                content.classList.remove('scale-95', 'opacity-0');
                content.classList.add('scale-100', 'opacity-100');
            }
        });
    }

    function hideConfirmModal() {
        const modal = root.querySelector('#confirmModal');
        const content = root.querySelector('#confirmModalContent');
        if (!modal || !content) {
            return;
        }

        content.classList.remove('scale-100', 'opacity-100');
        content.classList.add('scale-95', 'opacity-0');

        setTimeout(() => {
            modal.classList.add('hidden');
            modal.classList.remove('flex');
            state.confirmAction = null;
        }, 200);
    }

    async function executeConfirm() {
        const action = state.confirmAction;
        hideConfirmModal();

        if (!action) {
            return;
        }

        try {
            await action();
        } catch (error) {
            showToast(error.message || '操作失败', 'error');
        }
    }

    function toggleSwitch(toggle) {
        toggle.classList.toggle('active');
        syncLinkedPanel(toggle);
        syncDeveloperPanelVisibility();
        syncPerformanceMonitor();
        scheduleAutoSave();
    }

    function syncLinkedPanel(toggle) {
        const panelFor = toggle.dataset.togglePanel;
        if (!panelFor) {
            return;
        }

        const panel = root.querySelector(`[data-panel-for="${panelFor}"]`);
        if (!panel) {
            return;
        }

        const active = toggle.classList.contains('active');
        const mode = toggle.dataset.panelMode || 'disabled';

        if (mode === 'hidden') {
            panel.classList.toggle('hidden', !active);
            return;
        }

        panel.classList.toggle('opacity-50', !active);
        panel.classList.toggle('pointer-events-none', !active);
    }

    function syncDeveloperPanelVisibility() {
        const toggle = root.querySelector('[data-setting-id="developerMode"][data-role="toggle"]');
        if (!toggle) {
            return;
        }

        const panel = root.querySelector('[data-panel-for="developerMode"]');
        if (panel) {
            panel.classList.toggle('hidden', !toggle.classList.contains('active'));
        }
    }

    function selectTheme(settingId, value) {
        const hidden = root.querySelector(`input[type="hidden"][data-setting-id="${settingId}"][data-field="value"]`);
        if (hidden) {
            hidden.value = value;
        }

        root.querySelectorAll(`[data-setting-id="${settingId}"][data-theme-value]`).forEach((button) => {
            const selected = button.dataset.themeValue === value;
            const label = button.querySelector('[data-theme-label]');
            const caption = button.querySelector('[data-theme-caption]');

            button.classList.toggle('border-accent-purple', selected);
            button.classList.toggle('bg-accent-purple/10', selected);
            button.classList.toggle('opacity-100', selected);
            button.classList.toggle('border-dark-600', !selected);
            button.classList.toggle('opacity-60', !selected);

            if (label) {
                label.classList.toggle('text-white', selected);
                label.classList.toggle('text-gray-400', !selected);
            }
            if (caption) {
                caption.textContent = selected ? (button.dataset.selectedCaption || '当前使用') : '';
            }
        });

        scheduleAutoSave();
    }

    function restoreDefaultValue(settingId) {
        const input = root.querySelector(`[data-setting-id="${settingId}"][data-field="value"]`);
        if (!input) {
            return;
        }

        const item = findItem(settingId);
        if (item && typeof item.defaultValue === 'string') {
            input.value = item.defaultValue;
            scheduleAutoSave();
            showToast('已恢复默认值', 'success');
        }
    }

    function updateActiveNavigation() {
        const sections = [...root.querySelectorAll('section[id]')];
        if (!sections.length) {
            return;
        }

        let current = sections[0].id;
        sections.forEach((section) => {
            if (section.getBoundingClientRect().top <= 220) {
                current = section.id;
            }
        });

        root.querySelectorAll('[data-nav-target]').forEach((item) => {
            const active = item.dataset.navTarget === current;
            item.classList.toggle('active', active);
            item.classList.toggle('text-gray-500', !active);
            item.classList.toggle('text-gray-300', active);
        });
    }

    function scrollToSection(sectionId) {
        const section = root.querySelector(`#${sectionId}`);
        if (section) {
            section.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
    }

    function syncAllRanges() {
        root.querySelectorAll('input[type="range"][data-range-output]').forEach((input) => {
            updateRangeDisplay(input);
        });
    }

    function updateRangeDisplay(input) {
        const output = root.querySelector(`[data-range-output-for="${input.dataset.rangeOutput}"]`);
        if (output) {
            output.textContent = `${input.value}${input.dataset.rangeUnit || ''}`;
        }

        const min = Number(input.min || 0);
        const max = Number(input.max || 100);
        const value = Number(input.value || min);
        const percent = max === min ? 0 : ((value - min) / (max - min)) * 100;
        input.style.setProperty('--value', `${percent}%`);
    }

    function syncPerformanceMonitor() {
        if (state.performanceTimer) {
            clearInterval(state.performanceTimer);
            state.performanceTimer = null;
        }

        const toggle = root.querySelector('[data-setting-id="performanceMonitor"][data-role="toggle"]');
        if (!toggle || !toggle.classList.contains('active')) {
            return;
        }

        state.performanceTimer = setInterval(() => {
            const memory = performance.memory
                ? (performance.memory.usedJSHeapSize / 1048576).toFixed(1)
                : 'N/A';
            const template = state.data?.ui?.performanceLogTemplate || '内存使用: {memory} MB';
            console.log(template.replace('{memory}', memory));
        }, 30000);
    }

    function scheduleAutoSave() {
        clearTimeout(state.autoSaveTimer);
        state.autoSaveTimer = setTimeout(() => {
            console.log(state.data?.ui?.autoSaveDraftMessage || '设置已自动保存到草稿');
        }, 3000);
    }

    async function exportConfig() {
        try {
            const response = await fetchJson(state.data.api.exportConfig);
            const prefix = state.data.actions.exportConfig?.fileNamePrefix || 'obsidian-publisher-config';
            const today = new Date().toISOString().split('T')[0];
            downloadJson(`${prefix}-${today}.json`, response);
            showToast('配置文件已导出', 'success');
        } catch (error) {
            showToast(error.message || '导出失败', 'error');
        }
    }

    function buildPageMarkup(data) {
        return `
            <main class="ml-64 p-8 max-w-[1400px] transition-all duration-300">
                <header class="flex justify-between items-center mb-8">
                    <div>
                        <h1 class="text-3xl font-bold text-white mb-1">${escapeHtml(data.header.title)}</h1>
                        <p class="text-gray-500 text-sm">${escapeHtml(data.header.subtitle)}</p>
                    </div>
                    <div class="flex items-center gap-4">
                        <div class="glass-panel rounded-lg px-4 py-2 flex items-center gap-3">
                            <span class="text-xs text-gray-500">${escapeHtml(data.header.versionLabel)}</span>
                            <span class="text-sm font-mono text-accent-cyan">${escapeHtml(data.header.versionValue)}</span>
                        </div>
                        <button
                            type="button"
                            data-action="check-update"
                            class="glass-panel hover:bg-dark-700 text-gray-300 px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2"
                        >
                            ${renderIcon('refresh', 'w-4 h-4')}
                            ${escapeHtml(data.header.actions.checkUpdate.label)}
                        </button>
                        <button
                            type="button"
                            data-action="save-settings"
                            class="bg-accent-purple hover:bg-accent-purple/80 text-white px-6 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2 shadow-lg shadow-accent-purple/20"
                        >
                            ${renderIcon('check', 'w-4 h-4')}
                            ${escapeHtml(data.header.actions.saveSettings.label)}
                        </button>
                    </div>
                </header>

                <div class="grid grid-cols-1 lg:grid-cols-4 gap-8">
                    <div class="lg:col-span-1">
                        <div class="glass-panel rounded-2xl p-2 sticky top-8">
                            <nav class="space-y-1">
                                ${data.navigation.map(buildNavigationItem).join('')}
                            </nav>
                        </div>
                    </div>

                    <div class="lg:col-span-3 space-y-6">
                        ${data.sections.map(buildSectionMarkup).join('')}
                    </div>
                </div>
            </main>
        `;
    }

    function buildNavigationItem(item) {
        return `
            <a
                href="#${escapeAttr(item.id)}"
                data-nav-target="${escapeAttr(item.id)}"
                class="settings-nav-item flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium text-gray-500 hover:text-gray-300 hover:bg-dark-700/50 transition-all"
            >
                ${renderIcon(item.icon, 'w-5 h-5')}
                ${escapeHtml(item.label)}
            </a>
        `;
    }

    function buildSectionMarkup(section) {
        return `
            <section id="${escapeAttr(section.id)}" class="glass-panel rounded-2xl p-6 glow-border">
                <h2 class="text-xl font-semibold text-white mb-6 flex items-center gap-2">
                    ${renderIcon(section.icon, `w-5 h-5 ${toneTextClass(section.iconTone)}`)}
                    ${escapeHtml(section.title)}
                </h2>
                <div class="space-y-6">
                    ${section.items.map((item) => renderSectionItem(item)).join('')}
                </div>
            </section>
        `;
    }

    function renderSectionItem(item) {
        switch (item.type) {
            case 'selectRow':
                return renderSelectRow(item);
            case 'toggleRow':
                return renderToggleRow(item);
            case 'themeMode':
                return renderThemeMode(item);
            case 'backupRestore':
                return renderBackupRestore(item);
            case 'dangerZone':
                return renderDangerZone(item);
            default:
                return `<div class="text-gray-500 text-sm">Unknown item type: ${escapeHtml(item.type)}</div>`;
        }
    }

    function renderSelectRow(item) {
        return `
            <div class="setting-item flex items-center justify-between p-4 rounded-xl bg-dark-700/30">
                <div>
                    <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                    <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                </div>
                <select
                    data-setting-id="${escapeAttr(item.id)}"
                    data-field="value"
                    class="bg-dark-800 border border-dark-600 rounded-lg px-4 py-2 text-sm text-gray-300 focus:outline-none focus:border-accent-purple w-40"
                >
                    ${item.options.map((option) => `
                        <option value="${escapeAttr(option.value)}" ${option.value === item.value ? 'selected' : ''}>
                            ${escapeHtml(option.label)}
                        </option>
                    `).join('')}
                </select>
            </div>
        `;
    }

    function renderToggleRow(item) {
        return `
            <div class="setting-item flex items-center justify-between p-4 rounded-xl bg-dark-700/30">
                <div>
                    <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                    <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                </div>
                ${renderToggleControl(item.id, item.enabled)}
            </div>
        `;
    }

    function renderThemeMode(item) {
        const selectedOption = item.options.find((opt) => {
            // Check if value matches, or if none match, default to first option
            return opt.value === item.value || (!item.value && item.options.indexOf(opt) === 0);
        }) || item.options[0];
        const selectedValue = selectedOption?.value || item.options[0]?.value || '';

        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="text-white font-medium mb-4">${escapeHtml(item.title)}</div>
                <input type="hidden" data-setting-id="${escapeAttr(item.id)}" data-field="value" value="${escapeAttr(selectedValue)}">
                <div class="grid grid-cols-3 gap-4">
                    ${item.options.map((option) => renderThemeOption(item, option, selectedValue)).join('')}
                </div>
            </div>
        `;
    }

    function renderThemeOption(item, option, selectedValue) {
        const selected = option.value === selectedValue;
        const preview = renderThemePreview(option.value);

        return `
            <button
                type="button"
                data-setting-id="${escapeAttr(item.id)}"
                data-theme-value="${escapeAttr(option.value)}"
                data-selected-caption="${escapeAttr(option.caption)}"
                class="theme-mode-btn p-4 rounded-xl border-2 text-center transition-all ${selected ? 'border-accent-purple bg-accent-purple/10 opacity-100' : 'border-dark-600 hover:border-gray-500 opacity-60'}"
            >
                ${preview}
                <div data-theme-label class="text-sm font-medium ${selected ? 'text-white' : 'text-gray-400'}">${escapeHtml(option.label)}</div>
                <div data-theme-caption class="text-xs text-gray-500 mt-1">${escapeHtml(selected ? option.caption : '')}</div>
            </button>
        `;
    }

    function renderThemePreview(value) {
        if (value === 'light') {
            return `
                <div class="w-12 h-12 rounded-full bg-gray-200 mx-auto mb-2 flex items-center justify-center">
                    ${renderIcon('sun', 'w-6 h-6 text-gray-600')}
                </div>
            `;
        }

        if (value === 'system') {
            return `
                <div class="w-12 h-12 rounded-full bg-gradient-to-br from-gray-800 to-gray-200 mx-auto mb-2 flex items-center justify-center">
                    ${renderIcon('clock', 'w-6 h-6 text-gray-400')}
                </div>
            `;
        }

        return `
            <div class="w-12 h-12 rounded-full bg-dark-800 mx-auto mb-2 flex items-center justify-center">
                ${renderIcon('moon', 'w-6 h-6 text-accent-purple')}
            </div>
        `;
    }

    function renderBackupRestore(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="text-white font-medium mb-4">${escapeHtml(item.title)}</div>
                <div class="flex gap-3">
                    ${item.buttons.map((button) => `
                        <button
                            type="button"
                            data-action="${escapeAttr(button.action === 'exportConfig' ? 'export-config' : 'import-config')}"
                            class="flex-1 py-2.5 rounded-lg bg-dark-800 border border-dark-600 hover:border-accent-purple text-gray-300 hover:text-white transition-all text-sm flex items-center justify-center gap-2"
                        >
                            ${renderIcon(button.action === 'exportConfig' ? 'download' : 'upload', 'w-4 h-4')}
                            ${escapeHtml(button.label)}
                        </button>
                    `).join('')}
                </div>
                <div class="mt-3 text-xs text-gray-500">
                    ${item.meta.map((meta, index) => `
                        ${index > 0 ? '<span class="mx-1">•</span>' : ''}
                        ${escapeHtml(meta.label)}: <span class="text-white">${escapeHtml(meta.value)}</span>
                    `).join('')}
                </div>
            </div>
        `;
    }

    function renderDangerZone(item) {
        return `
            <div class="p-4 rounded-xl bg-accent-red/5 border border-accent-red/20">
                <div class="text-accent-red font-medium mb-2 flex items-center gap-2">
                    ${renderIcon('alert', 'w-5 h-5')}
                    ${escapeHtml(item.title)}
                </div>
                <div class="space-y-3">
                    ${item.items.map((action) => `
                        <div class="flex items-center justify-between">
                            <div class="text-sm text-gray-400">${escapeHtml(action.label)}</div>
                            <button
                                type="button"
                                data-action="${escapeAttr(action.action === 'clearAllData' ? 'clear-all-data' : 'reset-settings')}"
                                class="${dangerButtonClass(action.tone)} px-3 py-1.5 rounded-lg text-sm transition-all"
                            >
                                ${escapeHtml(action.buttonLabel)}
                            </button>
                        </div>
                    `).join('')}
                </div>
            </div>
        `;
    }

    function buildConfirmModal(config) {
        return `
            <div id="confirmModal" class="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 hidden items-center justify-center">
                <div class="glass-panel rounded-2xl p-6 w-full max-w-md transform scale-95 opacity-0 transition-all duration-300" id="confirmModalContent">
                    <div class="text-center mb-6">
                        <div class="w-16 h-16 rounded-full bg-accent-red/20 flex items-center justify-center text-accent-red mx-auto mb-4">
                            ${renderIcon('alert', 'w-8 h-8')}
                        </div>
                        <h3 class="text-xl font-bold text-white mb-2" id="confirmTitle">${escapeHtml(config.title || '确认操作')}</h3>
                        <p class="text-gray-400 text-sm" id="confirmMessage">${escapeHtml(config.message || '此操作不可撤销，是否继续？')}</p>
                    </div>
                    <div class="flex gap-3">
                        <button
                            type="button"
                            data-action="modal-close"
                            class="flex-1 py-3 rounded-lg border border-dark-600 text-gray-400 hover:text-white hover:border-gray-500 transition-all"
                        >
                            ${escapeHtml(config.cancelLabel || '取消')}
                        </button>
                        <button
                            type="button"
                            data-action="modal-confirm"
                            class="flex-1 py-3 rounded-lg bg-accent-red text-white hover:bg-accent-red/80 transition-all"
                        >
                            ${escapeHtml(config.confirmLabel || '确认')}
                        </button>
                    </div>
                </div>
            </div>
        `;
    }

    function renderToggleControl(settingId, enabled, panelFor = '', panelMode = 'disabled', field = 'enabled') {
        return `
            <button
                type="button"
                data-role="toggle"
                data-setting-id="${escapeAttr(settingId)}"
                data-field="${escapeAttr(field)}"
                ${panelFor ? `data-toggle-panel="${escapeAttr(panelFor)}"` : ''}
                ${panelMode ? `data-panel-mode="${escapeAttr(panelMode)}"` : ''}
                class="toggle-switch ${enabled ? 'active' : ''}"
            ></button>
        `;
    }

    function collectSettings() {
        const settings = {};

        root.querySelectorAll('[data-setting-id][data-field]').forEach((element) => {
            const settingId = element.dataset.settingId;
            const field = element.dataset.field;
            if (!settingId || !field) {
                return;
            }

            if (!settings[settingId]) {
                settings[settingId] = {};
            }

            if (element.dataset.role === 'toggle') {
                settings[settingId][field] = element.classList.contains('active');
                return;
            }

            if (element.type === 'checkbox') {
                settings[settingId][field] = element.checked;
                return;
            }

            settings[settingId][field] = element.value;
        });

        return settings;
    }

    function updateStatValue(settingId, statKey, value) {
        const target = root.querySelector(`[data-stat-setting="${settingId}"][data-stat-key="${statKey}"]`);
        if (target) {
            target.textContent = value;
        }

        const item = findItem(settingId);
        if (!item || !Array.isArray(item.stats)) {
            return;
        }

        const stat = item.stats.find((entry) => entry.key === statKey);
        if (stat) {
            stat.value = value;
        }
    }

    function findItem(settingId) {
        if (!state.data || !Array.isArray(state.data.sections)) {
            return null;
        }

        for (const section of state.data.sections) {
            const found = (section.items || []).find((item) => item.id === settingId);
            if (found) {
                return found;
            }
        }

        return null;
    }

    function isFormElement(target) {
        return Boolean(target && target.matches('input, select, textarea'));
    }

    async function fetchJson(url, options = {}) {
        const response = await fetch(url, options);
        if (!response.ok) {
            throw new Error(`请求失败：${response.status}`);
        }
        return response.json();
    }

    async function postJson(url, body = {}) {
        return fetchJson(url, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(body),
        });
    }

    function setButtonBusy(button, label) {
        button.disabled = true;
        button.innerHTML = `${renderSpinnerIcon('w-4 h-4')} ${escapeHtml(label)}`;
    }

    function setButtonSuccess(button, label) {
        button.innerHTML = `${renderIcon('check', 'w-4 h-4')} ${escapeHtml(label)}`;
        button.disabled = true;
    }

    function restoreButton(button, html, delay) {
        const apply = () => {
            button.innerHTML = html;
            button.disabled = false;
        };

        if (!delay) {
            apply();
            return;
        }

        setTimeout(apply, delay);
    }

    function showToast(message, type = 'success') {
        const bgClass = {
            success: 'bg-accent-green/90',
            error: 'bg-accent-red/90',
            info: 'bg-accent-cyan/90',
        }[type] || 'bg-accent-green/90';

        const toast = document.createElement('div');
        toast.className = `fixed top-4 right-4 z-50 px-4 py-3 rounded-lg shadow-lg transform transition-all duration-300 translate-x-full ${bgClass} text-white max-w-sm`;
        toast.innerHTML = `
            <div class="flex items-center gap-2">
                ${renderIcon(type === 'error' ? 'alert' : 'check', 'w-5 h-5')}
                <span class="text-sm font-medium">${escapeHtml(message)}</span>
            </div>
        `;

        document.body.appendChild(toast);

        requestAnimationFrame(() => {
            toast.classList.remove('translate-x-full');
        });

        setTimeout(() => {
            toast.classList.add('translate-x-full');
            setTimeout(() => toast.remove(), 300);
        }, state.data?.ui?.toastDurationMs || 3000);
    }

    function downloadJson(fileName, data) {
        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const anchor = document.createElement('a');
        anchor.href = url;
        anchor.download = fileName;
        document.body.appendChild(anchor);
        anchor.click();
        document.body.removeChild(anchor);
        URL.revokeObjectURL(url);
    }

    function toneTextClass(tone) {
        return {
            purple: 'text-accent-purple',
            cyan: 'text-accent-cyan',
            yellow: 'text-accent-yellow',
            green: 'text-accent-green',
            orange: 'text-accent-orange',
            gray: 'text-gray-400',
        }[tone] || 'text-white';
    }

    function dangerButtonClass(tone) {
        return tone === 'red'
            ? 'bg-accent-red/20 text-accent-red hover:bg-accent-red/30'
            : 'bg-dark-700 text-gray-400 hover:text-white';
    }

    function renderSpinnerIcon(className = 'w-4 h-4') {
        return `
            <svg class="${className} animate-spin" fill="none" viewBox="0 0 24 24">
                <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path>
            </svg>
        `;
    }

    function renderIcon(name, className = 'w-5 h-5') {
        const paths = {
            settings: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path>',
            palette: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 21a4 4 0 01-4-4V5a2 2 0 012-2h4a2 2 0 012 2v12a4 4 0 01-4 4zm0 0h12a2 2 0 002-2v-4a2 2 0 00-2-2h-2.343M11 7.343l1.657-1.657a2 2 0 012.828 0l2.829 2.829a2 2 0 010 2.828l-8.486 8.485M7 17h.01"></path>',
            bell: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"></path>',
            refresh: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>',
            check: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>',
            lock: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"></path>',
            alert: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path>',
            moon: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M20.354 15.354A9 9 0 018.646 3.646 9.003 9.003 0 0012 21a9.003 9.003 0 008.354-5.646z"></path>',
            sun: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 3v1m0 16v1m9-9h-1M4 12H3m15.364 6.364l-.707-.707M6.343 6.343l-.707-.707m12.728 0l-.707.707M6.343 17.657l-.707.707M16 12a4 4 0 11-8 0 4 4 0 018 0z"></path>',
            clock: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path>',
            upload: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0l-4 4m4-4v12"></path>',
            download: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"></path>',
        };

        return `<svg class="${className}" fill="none" stroke="currentColor" viewBox="0 0 24 24">${paths[name] || paths.info}</svg>`;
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
})();
