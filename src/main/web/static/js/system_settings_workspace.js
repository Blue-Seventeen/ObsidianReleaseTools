(() => {
    const PAGE_DATA_ENDPOINT = '/api/mock/settings/page-data';
    const state = {
        data: null,
        confirmAction: null,
        autoSaveTimer: null,
        performanceTimer: null,
    };

    // Check if running in Electron environment
    const isElectron = window.electronAPI && window.electronAPI.isElectron;

    const root = document.getElementById('system-settings-root');
    if (!root) {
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
        renderLoading();

        try {
            const response = await fetchJson(PAGE_DATA_ENDPOINT);
            // Handle both wrapped and direct response formats
            state.data = response.data || response;
            renderPage();
            syncPerformanceMonitor();
            updateActiveNavigation();
        } catch (error) {
            renderError(error);
        }
    }

    function renderLoading() {
        root.innerHTML = `
            <main class="ml-64 p-8 max-w-[1400px] transition-all duration-300">
                <div class="glass-panel rounded-2xl p-8 text-center">
                    <div class="inline-flex items-center gap-3 text-accent-cyan">
                        ${renderSpinnerIcon('w-5 h-5')}
                        <span class="text-sm">${escapeHtml('正在加载系统设置...')}</span>
                    </div>
                </div>
            </main>
        `;
    }

    function renderError(error) {
        const message = error instanceof Error ? error.message : '未知错误';
        root.innerHTML = `
            <main class="ml-64 p-8 max-w-[1400px] transition-all duration-300">
                <div class="glass-panel rounded-2xl p-8 text-center">
                    <div class="text-accent-red mb-3">${renderIcon('alert', 'w-10 h-10 mx-auto')}</div>
                    <h2 class="text-xl font-semibold text-white mb-2">系统设置加载失败</h2>
                    <p class="text-sm text-gray-400 mb-6">${escapeHtml(message)}</p>
                    <button
                        type="button"
                        data-action="retry-load"
                        class="bg-accent-purple hover:bg-accent-purple/80 text-white px-5 py-2.5 rounded-lg text-sm font-medium transition-all"
                    >
                        重新加载
                    </button>
                </div>
            </main>
        `;
    }

    function renderPage() {
        if (!state.data) {
            return;
        }

        root.innerHTML = `
            ${buildPageMarkup(state.data)}
            ${buildConfirmModal(state.data.modals?.confirm || {})}
            <input
                type="file"
                class="hidden"
                id="system-settings-import-input"
                data-import-input="true"
                accept="${escapeAttr(getBackupImportAccept())}"
            >
        `;

        syncAllRanges();
        syncDeveloperPanelVisibility();
    }

    function handleClick(event) {
        const target = event.target;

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

        const colorOption = target.closest('[data-color-value]');
        if (colorOption) {
            event.preventDefault();
            selectColor(colorOption.dataset.settingId, colorOption.dataset.colorValue);
            return;
        }

        const restoreButton = target.closest('[data-restore-default]');
        if (restoreButton) {
            event.preventDefault();
            restoreDefaultValue(restoreButton.dataset.settingId);
            return;
        }

        const changePathButton = target.closest('[data-change-path]');
        if (changePathButton) {
            event.preventDefault();
            handleSelectPath(changePathButton.dataset.settingId, changePathButton.dataset.pathType || 'folder');
            return;
        }

        const saveSettingButton = target.closest('[data-save-setting]');
        if (saveSettingButton) {
            event.preventDefault();
            const settingId = saveSettingButton.dataset.saveSetting;
            const inputField = root.querySelector(`[data-setting-id="${settingId}"][data-field="value"]`);
            if (inputField) {
                saveSettingImmediate(settingId, inputField.value);
            }
            return;
        }

        const linkButton = target.closest('[data-link-message]');
        if (linkButton) {
            event.preventDefault();
            showToast(linkButton.dataset.linkMessage, 'info');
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
        const target = event.target;

        if (target.matches('[data-import-input]')) {
            handleImportSelection(target.files && target.files[0]);
            target.value = '';
            return;
        }

        if (isFormElement(target)) {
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
            case 'retry-load':
                await loadPage();
                break;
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
            case 'import-config':
                openImportDialog();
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
            showToast(error.message, 'error');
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
            setButtonBusy(saveButton, labels.loadingLabel);
            const response = await postJson(state.data.api.saveSettings, {
                settings: collectSettings(),
            });
            setButtonSuccess(saveButton, labels.successLabel);
            showToast(response.message, 'success');
            restoreButton(saveButton, original, 1800);
        } catch (error) {
            restoreButton(saveButton, original, 0);
            showToast(error.message, 'error');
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
            showToast(error.message, 'error');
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

    function selectColor(settingId, value) {
        const hidden = root.querySelector(`input[type="hidden"][data-setting-id="${settingId}"][data-field="value"]`);
        if (hidden) {
            hidden.value = value;
        }

        root.querySelectorAll(`[data-setting-id="${settingId}"][data-color-value]`).forEach((button) => {
            button.classList.toggle('selected', button.dataset.colorValue === value);
        });

        scheduleAutoSave();
    }

    function restoreDefaultValue(settingId) {
        const item = findItem(settingId);
        if (!item) {
            return;
        }

        // Check if restoreAction is specified (API-based restore)
        if (item.restoreButton && item.restoreButton.restoreAction) {
            handleRestoreAction(settingId, item.restoreButton.restoreAction);
            return;
        }

        // Get default value from restoreButton.defaultValue or item.defaultValue
        let defaultValue = null;
        if (item.restoreButton && item.restoreButton.defaultValue) {
            defaultValue = item.restoreButton.defaultValue;
        } else if (item.defaultValue) {
            defaultValue = item.defaultValue;
        }

        if (!defaultValue) {
            showToast('无默认值', 'error');
            return;
        }

        // Handle different types based on item structure
        if (item.type === 'markerConfig') {
            // Handle markerConfig (has enabled toggle and value input)
            if (typeof defaultValue === 'object') {
                const toggle = root.querySelector(`[data-setting-id="${settingId}"][data-role="toggle"]`);
                const input = root.querySelector(`[data-setting-id="${settingId}"][data-field="value"][data-marker-input]`);

                if (toggle && defaultValue.enabled !== undefined) {
                    if (defaultValue.enabled) {
                        toggle.classList.add('active');
                    } else {
                        toggle.classList.remove('active');
                    }
                    syncLinkedPanel(toggle);
                }

                if (input && defaultValue.value !== undefined) {
                    input.value = defaultValue.value;
                    const preview = root.querySelector(`[data-marker-preview="${settingId}"]`);
                    if (preview) {
                        preview.textContent = defaultValue.value;
                    }
                }
            }
        } else if (item.type === 'toggleRow') {
            // Handle toggleRow (single toggle switch)
            const toggle = root.querySelector(`[data-setting-id="${settingId}"][data-role="toggle"]`);
            if (toggle) {
                if (defaultValue) {
                    toggle.classList.add('active');
                } else {
                    toggle.classList.remove('active');
                }
            }
        } else if (item.type === 'toggleRange') {
            // Handle toggleRange (has enabled toggle and range slider)
            if (typeof defaultValue === 'object') {
                const toggle = root.querySelector(`[data-setting-id="${settingId}"][data-role="toggle"]`);
                const range = root.querySelector(`[data-setting-id="${settingId}"][data-field="value"]`);

                if (toggle && defaultValue.enabled !== undefined) {
                    if (defaultValue.enabled) {
                        toggle.classList.add('active');
                    } else {
                        toggle.classList.remove('active');
                    }
                    syncLinkedPanel(toggle);
                }

                if (range && defaultValue.value !== undefined) {
                    range.value = defaultValue.value;
                    updateRangeDisplay(range);
                }
            }
        } else if (item.type === 'toggleSelect') {
            // Handle toggleSelect (has enabled toggle and select dropdown)
            if (typeof defaultValue === 'object') {
                const toggle = root.querySelector(`[data-setting-id="${settingId}"][data-role="toggle"]`);
                const select = root.querySelector(`[data-setting-id="${settingId}"][data-field="value"]`);

                if (toggle && defaultValue.enabled !== undefined) {
                    if (defaultValue.enabled) {
                        toggle.classList.add('active');
                    } else {
                        toggle.classList.remove('active');
                    }
                    syncLinkedPanel(toggle);
                }

                if (select && defaultValue.value !== undefined) {
                    select.value = defaultValue.value;
                }
            }
        } else if (item.type === 'prefixedInput') {
            // Handle prefixedInput - value should not include prefix
            const input = root.querySelector(`[data-setting-id="${settingId}"][data-field="value"]`);
            if (input && typeof defaultValue === 'string') {
                input.value = defaultValue;
            }
        } else {
            // Handle pathCard and securePathCard
            const displayElement = root.querySelector(`code[data-setting-id="${settingId}"][data-field-display="value"]`);
            const inputElement = root.querySelector(`input[type="hidden"][data-setting-id="${settingId}"][data-field="value"]`);
            if (displayElement && typeof defaultValue === 'string') {
                displayElement.textContent = defaultValue;
            }
            if (inputElement && typeof defaultValue === 'string') {
                inputElement.value = defaultValue;
            }
        }

        // Save to backend
        saveSettingImmediate(settingId, typeof defaultValue === 'object' ? defaultValue.value : defaultValue);
        showToast('已恢复默认值', 'success');
    }

    async function handleRestoreAction(settingId, restoreAction) {
        // Get API endpoint from state.data.api
        const apiEndpoint = state.data?.api?.[restoreAction];
        if (!apiEndpoint) {
            showToast('恢复操作未配置', 'error');
            return;
        }

        try {
            const response = await postJson(apiEndpoint, {});

            // Handle different response formats
            const data = response.data || response;

            // Update display based on response
            if (data.driverPath) {
                // Special handling for restoreDefaultBrowser
                const displayElement = root.querySelector(`code[data-setting-id="${settingId}"][data-field-display="value"]`);
                const inputElement = root.querySelector(`input[type="hidden"][data-setting-id="${settingId}"][data-field="value"]`);

                if (displayElement) {
                    displayElement.textContent = data.driverPath;
                }
                if (inputElement) {
                    inputElement.value = data.driverPath;
                }
            }

            showToast(data.message || '已恢复默认值', 'success');
        } catch (error) {
            console.error('恢复默认值失败:', error);
            showToast('恢复默认值失败: ' + error.message, 'error');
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
        state.autoSaveTimer = setTimeout(async () => {
            try {
                if (state.data && state.data.api && state.data.api.saveSettings) {
                    const response = await postJson(state.data.api.saveSettings, {
                        settings: collectSettings(),
                    });
                    console.log(state.data?.ui?.autoSaveDraftMessage || '设置已自动保存', response);
                }
            } catch (error) {
                console.error('自动保存失败:', error);
                showToast('自动保存失败: ' + error.message, 'error');
            }
        }, 1000);
    }

    function openImportDialog() {
        const input = root.querySelector('[data-import-input]');
        if (input) {
            input.click();
        }
    }

    async function saveSettingImmediate(settingId, value) {
        try {
            if (state.data && state.data.api && state.data.api.saveSettings) {
                const item = findItem(settingId);
                let settingsToSend = {};

                // Handle complex default values (for markerConfig, toggleRange, etc.)
                if (typeof value === 'object' && value !== null && value.enabled !== undefined) {
                    // For items with both enabled and value
                    const configKey = getConfigKey(settingId);
                    const enabledKeyMap = {
                        'articleMarker': 'article_marker_enabled',
                        'autoStart': 'auto_start',
                        'autoSaveDraft': 'auto_save_draft_enabled',
                        'autoLock': 'auto_lock_enabled',
                        'animationEnabled': 'animation_enabled',
                        'performanceMonitor': 'performance_monitor_enabled',
                        'developerMode': 'developer_mode_enabled',
                    };
                    const enabledKey = enabledKeyMap[settingId] || (configKey + '_enabled');

                    // Special case: autoLock value should be auto_lock_timeout
                    if (settingId === 'autoLock') {
                        settingsToSend['auto_lock_timeout'] = value.value;
                    } else {
                        settingsToSend[configKey] = value.value;
                    }
                    settingsToSend[enabledKey] = value.enabled;
                } else {
                    // Simple value
                    const configKey = getConfigKey(settingId);
                    settingsToSend[configKey] = value;
                }

                const response = await postJson(state.data.api.saveSettings, {
                    settings: settingsToSend,
                });
                showToast('设置已保存', 'success');
                console.log('设置已保存:', response);
            }
        } catch (error) {
            console.error('保存失败:', error);
            showToast('保存失败: ' + error.message, 'error');
        }
    }

    function handleImportSelection(file) {
        if (!file) {
            return;
        }

        const item = findItem('backupRestore');
        const config = state.data.actions.importConfig || {};
        const maxSizeMB = item?.importMaxSizeMB || 10;

        if (file.size > maxSizeMB * 1024 * 1024) {
            showToast(
                (config.tooLargeMessage || '文件大小超过 {maxSizeMB}MB 限制').replace('{maxSizeMB}', String(maxSizeMB)),
                'error',
            );
            return;
        }

        showToast(
            (config.startMessage || '正在导入配置: {fileName}').replace('{fileName}', file.name),
            'success',
        );
    }

    async function handleSelectPath(settingId, pathType) {
        // If running in Electron, use native dialog
        if (isElectron) {
            try {
                // Get current value to determine default path
                const displayElement = root.querySelector(`code[data-setting-id="${settingId}"][data-field-display="value"]`);
                const currentValue = displayElement ? displayElement.textContent : '';

                let defaultPath = '';

                // Helper function to get parent directory (handles both slash types)
                const getParentDirectory = (filePath) => {
                    // Normalize to backslashes for Windows
                    const normalizedPath = filePath.replace(/\//g, '\\');
                    const parts = normalizedPath.split('\\');
                    parts.pop();
                    return parts.join('\\') || filePath;
                };

                // Helper to normalize path to Windows format (backslashes)
                const normalizePath = (path) => {
                    return path.replace(/\//g, '\\');
                };

                // Resolve placeholder paths
                if (currentValue.includes('{系统根路径}')) {
                    // Fetch system root path from backend
                    try {
                        const response = await fetchJson('/api/settings/resolve-path');
                        console.log('resolve-path response:', response);
                        // API returns { ok: true, data: { systemRoot: ..., repoRoot: ... } }
                        const data = response.data || response;
                        if (data && data.systemRoot) {
                            // Extract the suffix after {系统根路径}
                            const parts = currentValue.split('{系统根路径}');
                            const suffix = parts[1] || ''; // Everything after the placeholder

                            // Build the full actual path (normalize slashes)
                            let fullPath = normalizePath(data.systemRoot);
                            if (suffix) {
                                // Suffix may start with /, normalize it
                                fullPath += '\\' + normalizePath(suffix).replace(/^\\+/, '');
                            }

                            // For file selection, use parent directory of the file
                            // For folder selection, use the folder path directly
                            if (pathType === 'file') {
                                defaultPath = getParentDirectory(fullPath);
                            } else {
                                defaultPath = fullPath;
                            }
                        } else {
                            // Fallback if systemRoot is missing
                            console.warn('systemRoot is empty, using C:\\');
                            defaultPath = 'C:\\';
                        }
                    } catch (error) {
                        console.error('Failed to resolve system root:', error);
                        defaultPath = 'C:\\';
                    }
                } else if (currentValue.includes('{仓库根路径}')) {
                    // Fetch repository root path from backend
                    try {
                        const response = await fetchJson('/api/settings/resolve-path');
                        const data = response.data || response;
                        if (data && data.repoRoot) {
                            const parts = currentValue.split('{仓库根路径}');
                            const suffix = parts[1] || '';
                            let fullPath = normalizePath(data.repoRoot);
                            if (suffix) {
                                fullPath += '\\' + normalizePath(suffix).replace(/^\\+/, '');
                            }

                            if (pathType === 'file') {
                                defaultPath = getParentDirectory(fullPath);
                            } else {
                                defaultPath = fullPath;
                            }
                        } else {
                            // No repo configured, default to system root
                            try {
                                const response2 = await fetchJson('/api/settings/resolve-path');
                                const data2 = response2.data || response2;
                                if (data2 && data2.systemRoot) {
                                    defaultPath = normalizePath(data2.systemRoot);
                                } else {
                                    defaultPath = 'C:\\';
                                }
                            } catch (e) {
                                defaultPath = 'C:\\';
                            }
                        }
                    } catch (error) {
                        console.error('Failed to resolve repo root:', error);
                        defaultPath = 'C:\\';
                    }
                } else if (currentValue.includes('{被配置目录}')) {
                    // For {被配置目录}, default to system root
                    try {
                        const response = await fetchJson('/api/settings/resolve-path');
                        const data = response.data || response;
                        console.log('resolve-path response for {被配置目录}:', data);
                        if (data && data.systemRoot) {
                            defaultPath = normalizePath(data.systemRoot);
                        } else {
                            console.warn('systemRoot is empty for {被配置目录}, using C:\\');
                            defaultPath = 'C:\\';
                        }
                    } catch (error) {
                        console.error('Failed to resolve system root:', error);
                        defaultPath = 'C:\\';
                    }
                } else {
                    // No placeholder, use current path's parent
                    if (currentValue) {
                        defaultPath = getParentDirectory(currentValue);
                    } else {
                        // Last resort: try to get system root
                        try {
                            const response = await fetchJson('/api/settings/resolve-path');
                            const data = response.data || response;
                            if (data && data.systemRoot) {
                                defaultPath = normalizePath(data.systemRoot);
                            } else {
                                defaultPath = 'C:\\';
                            }
                        } catch (e) {
                            defaultPath = 'C:\\';
                        }
                    }
                }

                let selectedPath = null;

                if (pathType === 'file') {
                    // For file selection
                    selectedPath = await window.electronAPI.selectFile({
                        title: '选择文件',
                        defaultPath: defaultPath,
                        filters: [
                            { name: '可执行文件', extensions: ['exe'] }
                        ]
                    });
                } else {
                    // For folder selection
                    selectedPath = await window.electronAPI.selectFolder({
                        title: '选择文件夹',
                        defaultPath: defaultPath,
                    });
                }

                if (selectedPath) {
                    // Convert backslashes to forward slashes for consistency in display
                    selectedPath = selectedPath.replace(/\\/g, '/');

                    // Update the display code element
                    if (displayElement) {
                        displayElement.textContent = selectedPath;
                    }

                    // Also update any hidden input field for form submission
                    const inputField = root.querySelector(`input[type="hidden"][data-setting-id="${settingId}"][data-field="value"]`);
                    if (inputField) {
                        inputField.value = selectedPath;
                    }

                    // Immediately save to backend
                    saveSettingImmediate(settingId, selectedPath);
                }
            } catch (error) {
                console.error('Electron dialog error:', error);
                showToast('文件选择失败: ' + error.message, 'error');
            }
            return;
        }

        // Fallback for browser environment (limited functionality)
        const input = document.createElement('input');
        input.type = 'file';
        input.style.display = 'none';

        if (pathType === 'file') {
            // For selecting a file (like browser executable)
            // Set accept to show all files first, then filter by extensions
            input.accept = '*/*';
        } else {
            // For selecting a folder/directory
            input.setAttribute('webkitdirectory', '');
            input.setAttribute('directory', '');
        }

        input.addEventListener('change', (event) => {
            const files = event.target.files;
            if (files && files.length > 0) {
                let selectedPath = '';

                if (pathType === 'file') {
                    // Single file selected
                    const file = files[0];
                    // Try different properties to get the path
                    if (file.path) {
                        // Full path available (Electron or some browsers)
                        selectedPath = file.path;
                    } else if (file.webkitRelativePath) {
                        // Webkit relative path
                        selectedPath = file.webkitRelativePath;
                    } else {
                        // Fallback to just the file name
                        selectedPath = file.name;
                    }

                    // If we only got a file name, try to preserve the existing prefix
                    if (selectedPath === file.name) {
                        const inputField = root.querySelector(`[data-setting-id="${settingId}"][data-field="value"]`);
                        if (inputField) {
                            const currentValue = inputField.value;
                            // Check if current value has a prefix we should preserve
                            const prefixPatterns = ['{系统根路径}', '{仓库根路径}', '{被配置目录}'];
                            for (const prefix of prefixPatterns) {
                                if (currentValue.includes(prefix)) {
                                    const parts = currentValue.split(prefix);
                                    if (parts.length > 1) {
                                        const suffix = parts[1];
                                        // Replace the file name part after the last slash
                                        const suffixParts = suffix.split(/[/\\]/);
                                        suffixParts.pop();
                                        const newSuffix = suffixParts.length > 0 ? suffixParts.join('/') + '/' : '';
                                        selectedPath = prefix + newSuffix + file.name;
                                    }
                                    break;
                                }
                            }
                            // If no prefix found, just use the filename
                            if (selectedPath === file.name) {
                                selectedPath = file.name;
                            }
                        }
                    }
                } else {
                    // Directory selected - use the first file's path to get the directory
                    const firstFile = files[0];
                    if (firstFile.webkitRelativePath) {
                        // Get directory path from the first file
                        const pathParts = firstFile.webkitRelativePath.split('/');
                        pathParts.pop(); // Remove the file name
                        selectedPath = pathParts.join('/');
                    } else if (firstFile.path) {
                        // Full path available (Electron or some browsers)
                        const pathParts = firstFile.path.split(/[/\\]/);
                        pathParts.pop(); // Remove the file name
                        selectedPath = pathParts.join('/');
                    }
                }

                if (selectedPath) {
                    // Update the input field with the selected path
                    const inputField = root.querySelector(`[data-setting-id="${settingId}"][data-field="value"]`);
                    if (inputField) {
                        inputField.value = selectedPath;

                        // Immediately save to backend (not just schedule auto-save)
                        saveSettingImmediate(settingId, selectedPath);
                    }
                }
            }

            // Clean up
            input.remove();
        });

        input.addEventListener('cancel', () => {
            input.remove();
        });

        document.body.appendChild(input);
        input.click();
    }

    async function exportConfig() {
        try {
            const data = await fetchJson(state.data.api.exportConfig);
            const prefix = state.data.actions.exportConfig?.fileNamePrefix || 'obsidian-publisher-config';
            const today = new Date().toISOString().split('T')[0];
            downloadJson(`${prefix}-${today}.json`, data);
            showToast('配置文件已导出', 'success');
        } catch (error) {
            showToast(error.message, 'error');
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
                class="settings-nav-item flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium text-gray-500"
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
            case 'markerConfig':
                return renderMarkerConfig(item);
            case 'prefixedInput':
                return renderPrefixedInput(item);
            case 'selectRow':
                return renderSelectRow(item);
            case 'toggleRow':
                return renderToggleRow(item);
            case 'codeActionRow':
                return renderCodeActionRow(item);
            case 'toggleRange':
                return renderToggleRange(item);
            case 'pathCard':
                return renderPathCard(item);
            case 'securePathCard':
                return renderSecurePathCard(item);
            case 'themeMode':
                return renderThemeMode(item);
            case 'colorPalette':
                return renderColorPalette(item);
            case 'scaleSlider':
                return renderScaleSlider(item);
            case 'emailConfig':
                return renderEmailConfig(item);
            case 'webhookConfig':
                return renderWebhookConfig(item);
            case 'timeRange':
                return renderTimeRange(item);
            case 'passwordConfig':
                return renderPasswordConfig(item);
            case 'toggleStatusRow':
                return renderToggleStatusRow(item);
            case 'toggleSelect':
                return renderToggleSelect(item);
            case 'actionInfo':
                return renderActionInfo(item);
            case 'dangerZone':
                return renderDangerZone(item);
            case 'developerConfig':
                return renderDeveloperConfig(item);
            case 'proxyConfig':
                return renderProxyConfig(item);
            case 'backupRestore':
                return renderBackupRestore(item);
            case 'aboutHero':
                return renderAboutHero(item);
            case 'statsGrid':
                return renderStatsGrid(item);
            case 'keyValueList':
                return renderKeyValueList(item);
            case 'linkButtons':
                return renderLinkButtons(item);
            case 'numberInputRow':
                return renderNumberInputRow(item);
            case 'footerNote':
                return renderFooterNote(item);
            default:
                return '';
        }
    }

    function renderMarkerConfig(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="flex items-center justify-between mb-3">
                    <div>
                        <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                        <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                    </div>
                    ${renderToggleControl(item.id, item.enabled, item.id)}
                </div>
                <div class="space-y-3 ${panelStateClass(item.enabled)}" data-panel-for="${escapeAttr(item.id)}">
                    <div class="relative">
                        <input
                            type="text"
                            value="${escapeAttr(item.value)}"
                            placeholder="${escapeAttr(item.placeholder)}"
                            data-setting-id="${escapeAttr(item.id)}"
                            data-field="value"
                            data-marker-input="true"
                            class="w-full bg-dark-800 border border-dark-600 rounded-lg px-4 py-2.5 text-white text-sm focus:outline-none focus:border-accent-purple font-mono"
                        >
                        <div class="absolute right-3 top-2.5 text-xs text-gray-500">${escapeHtml(item.suffixLabel)}</div>
                    </div>
                    <div class="code-block rounded-lg p-3 text-xs text-gray-400">
                        <div class="text-gray-500 mb-2 whitespace-pre-line">${escapeHtml(item.previewComment)}</div>
                        <pre class="text-accent-purple font-mono">%%<span class="text-white" data-marker-preview="${escapeAttr(item.id)}">${escapeHtml(item.value)}</span>
{}
%%</pre>
                    </div>
                    <p class="text-xs text-gray-500">${escapeHtml(item.hint)}</p>
                </div>
            </div>
        `;
    }

    function renderPrefixedInput(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="flex items-center justify-between mb-3">
                    <div>
                        <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                        <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                    </div>
                    <div class="flex items-center gap-2">
                        ${item.restoreButton ? `
                            <button
                                type="button"
                                data-restore-default="true"
                                data-setting-id="${escapeAttr(item.id)}"
                                class="px-3 py-1.5 rounded-lg bg-dark-800 hover:bg-dark-600 text-gray-300 text-sm transition-all"
                            >
                                ${escapeHtml(item.restoreButton.label)}
                            </button>
                        ` : `
                            <button
                                type="button"
                                data-restore-default="true"
                                data-setting-id="${escapeAttr(item.id)}"
                                class="px-3 py-1.5 rounded-lg bg-dark-800 hover:bg-dark-600 text-gray-300 text-sm transition-all"
                            >
                                ${escapeHtml(item.actionLabel)}
                            </button>
                        `}
                        <button
                            type="button"
                            data-save-setting="${escapeAttr(item.id)}"
                            class="px-3 py-1.5 rounded-lg bg-dark-800 hover:bg-dark-600 text-gray-300 text-sm transition-all"
                        >
                            保存设置
                        </button>
                    </div>
                </div>
                <div class="relative flex items-stretch">
                    <span class="inline-flex items-center px-4 text-sm font-mono text-accent-purple bg-dark-900/50 border border-dark-600 border-r-0 rounded-l-lg">${escapeHtml(item.prefix)}</span>
                    <input
                        type="text"
                        value="${escapeAttr(item.value)}"
                        placeholder="${escapeAttr(item.placeholder)}"
                        data-setting-id="${escapeAttr(item.id)}"
                        data-field="value"
                        class="flex-1 min-w-0 bg-dark-800 border border-dark-600 border-l-0 rounded-r-lg py-2.5 pr-4 text-white text-sm focus:outline-none focus:border-accent-purple font-mono"
                    >
                </div>
                <p class="text-xs text-gray-500 mt-2">${escapeHtml(item.hint)}</p>
            </div>
        `;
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

    function renderCodeActionRow(item) {
        return `
            <div class="setting-item flex items-center justify-between p-4 rounded-xl bg-dark-700/30">
                <div>
                    <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                    <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                </div>
                <div class="flex items-center gap-3">
                    <code class="text-xs text-gray-400 bg-dark-800 px-3 py-1.5 rounded font-mono">${escapeHtml(item.value)}</code>
                    <button
                        type="button"
                        data-action="passive-message"
                        data-message="${escapeAttr(item.actionMessage)}"
                        class="px-3 py-1.5 rounded-lg bg-dark-800 hover:bg-dark-600 text-gray-300 text-sm transition-all"
                    >
                        ${escapeHtml(item.actionLabel)}
                    </button>
                </div>
            </div>
        `;
    }

    function renderToggleRange(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="flex items-center justify-between mb-4">
                    <div>
                        <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                        <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                    </div>
                    ${renderToggleControl(item.id, item.enabled, item.id)}
                </div>
                <div class="flex items-center gap-4 ${panelStateClass(item.enabled)}" data-panel-for="${escapeAttr(item.id)}">
                    <span class="text-sm text-gray-400 whitespace-nowrap">${escapeHtml(item.rangeLabel)}</span>
                    <div class="flex-1 max-w-[300px]">
                        <input
                            type="range"
                            min="${escapeAttr(item.min)}"
                            max="${escapeAttr(item.max)}"
                            value="${escapeAttr(item.value)}"
                            data-setting-id="${escapeAttr(item.id)}"
                            data-field="value"
                            data-range-output="${escapeAttr(item.id)}"
                            data-range-unit="${escapeAttr(` ${item.unit}`)}"
                            class="w-full"
                        >
                    </div>
                    <span class="text-sm text-white font-mono w-20 text-right" data-range-output-for="${escapeAttr(item.id)}"></span>
                </div>
            </div>
        `;
    }

    function renderPathCard(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="flex items-center justify-between mb-4">
                    <div>
                        <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                        <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                    </div>
                    <div class="flex items-center gap-2">
                        ${item.restoreButton ? `
                            <button
                                type="button"
                                data-restore-default="true"
                                data-setting-id="${escapeAttr(item.id)}"
                                class="px-3 py-1.5 rounded-lg bg-dark-800 hover:bg-dark-600 text-gray-300 text-sm transition-all"
                            >
                                ${escapeHtml(item.restoreButton.label)}
                            </button>
                        ` : ''}
                        <button
                            type="button"
                            data-change-path="true"
                            data-setting-id="${escapeAttr(item.id)}"
                            data-path-type="${escapeAttr(item.pathType || 'folder')}"
                            class="px-3 py-1.5 rounded-lg bg-dark-800 hover:bg-dark-600 text-gray-300 text-sm transition-all"
                        >
                            ${escapeHtml(item.actionLabel)}
                        </button>
                    </div>
                </div>
                <input
                    type="hidden"
                    data-setting-id="${escapeAttr(item.id)}"
                    data-field="value"
                    value="${escapeAttr(item.value)}"
                >
                <code class="block w-full text-xs text-gray-400 bg-dark-800 px-3 py-2 rounded font-mono truncate" data-setting-id="${escapeAttr(item.id)}" data-field-display="value">${escapeHtml(item.value)}</code>
                ${item.stats && item.stats.length ? `
                    <div class="mt-3 flex items-center gap-4 text-xs text-gray-500">
                        ${item.stats.map((stat) => `
                            <span>
                                ${escapeHtml(stat.label)}:
                                <span
                                    class="text-white"
                                    data-stat-setting="${escapeAttr(item.id)}"
                                    data-stat-key="${escapeAttr(stat.key)}"
                                >${escapeHtml(stat.value)}</span>
                            </span>
                        `).join('')}
                    </div>
                ` : ''}
                ${item.inlineAction ? `
                    <div class="mt-3 flex items-center justify-end">
                        <button type="button" data-action="passive-message" data-message="${escapeAttr(item.inlineAction.message || '功能演示中不可用')}" class="text-accent-purple hover:text-accent-purple/80 text-xs">
                            ${escapeHtml(item.inlineAction.label)}
                        </button>
                    </div>
                ` : ''}
            </div>
        `;
    }

    function renderSecurePathCard(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30 border border-accent-purple/20">
                <div class="flex items-center justify-between mb-4">
                    <div class="flex items-center gap-2">
                        ${renderIcon(item.icon, `w-4 h-4 ${toneTextClass(item.iconTone)}`)}
                        <div>
                            <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                            <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                        </div>
                    </div>
                    <div class="flex items-center gap-2">
                        ${item.restoreButton ? `
                            <button
                                type="button"
                                data-restore-default="true"
                                data-setting-id="${escapeAttr(item.id)}"
                                class="px-3 py-1.5 rounded-lg bg-dark-800 hover:bg-dark-600 text-gray-300 text-sm transition-all"
                            >
                                ${escapeHtml(item.restoreButton.label)}
                            </button>
                        ` : ''}
                        <button
                            type="button"
                            data-change-path="true"
                            data-setting-id="${escapeAttr(item.id)}"
                            data-path-type="${escapeAttr(item.pathType || 'folder')}"
                            class="px-3 py-1.5 rounded-lg bg-dark-800 hover:bg-dark-600 text-gray-300 text-sm transition-all"
                        >
                            ${escapeHtml(item.actionLabel)}
                        </button>
                    </div>
                </div>
                <input
                    type="hidden"
                    data-setting-id="${escapeAttr(item.id)}"
                    data-field="value"
                    value="${escapeAttr(item.value)}"
                >
                <code class="block w-full text-xs text-gray-400 bg-dark-800 px-3 py-2 rounded font-mono truncate" data-setting-id="${escapeAttr(item.id)}" data-field-display="value">${escapeHtml(item.value)}</code>
                <div class="mt-3 flex items-center gap-2 text-xs">
                    ${item.tags.map((tag) => `
                        <span class="${toneBadgeClass(tag.tone)} px-2 py-0.5 rounded">${escapeHtml(tag.label)}</span>
                    `).join('')}
                    ${item.meta.map((meta) => `
                        <span class="text-gray-500">${escapeHtml(meta.label)}: ${escapeHtml(meta.value)}</span>
                    `).join('')}
                </div>
            </div>
        `;
    }

    function renderThemeMode(item) {
        const selectedValue = item.options.find((option) => option.selected)?.value || item.options[0]?.value || '';
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="text-white font-medium mb-4">${escapeHtml(item.title)}</div>
                <input type="hidden" data-setting-id="${escapeAttr(item.id)}" data-field="value" value="${escapeAttr(selectedValue)}">
                <div class="grid grid-cols-3 gap-4">
                    ${item.options.map((option) => renderThemeOption(item, option)).join('')}
                </div>
            </div>
        `;
    }

    function renderThemeOption(item, option) {
        const selected = Boolean(option.selected);
        const preview = renderThemePreview(option.value);
        return `
            <button
                type="button"
                data-setting-id="${escapeAttr(item.id)}"
                data-theme-value="${escapeAttr(option.value)}"
                data-selected-caption="${escapeAttr(item.selectedCaption)}"
                class="theme-mode-btn p-4 rounded-xl border-2 text-center transition-all ${selected ? 'border-accent-purple bg-accent-purple/10 opacity-100' : 'border-dark-600 hover:border-gray-500 opacity-60'}"
            >
                ${preview}
                <div data-theme-label class="text-sm font-medium ${selected ? 'text-white' : 'text-gray-400'}">${escapeHtml(option.label)}</div>
                <div data-theme-caption class="text-xs text-gray-500 mt-1">${escapeHtml(selected ? option.caption : '')}</div>
            </button>
        `;
    }

    function renderColorPalette(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="text-white font-medium mb-4">${escapeHtml(item.title)}</div>
                <input type="hidden" data-setting-id="${escapeAttr(item.id)}" data-field="value" value="${escapeAttr(item.value)}">
                <div class="flex items-center gap-4">
                    ${item.options.map((option) => `
                        <button
                            type="button"
                            title="${escapeAttr(option.label)}"
                            data-setting-id="${escapeAttr(item.id)}"
                            data-color-value="${escapeAttr(option.value)}"
                            class="color-option w-10 h-10 rounded-full ${option.value === item.value ? 'selected' : ''}"
                            style="background: ${escapeAttr(option.hex)}; --color-ring: ${escapeAttr(option.hex)};"
                        ></button>
                    `).join('')}
                </div>
            </div>
        `;
    }

    function renderScaleSlider(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="flex items-center justify-between mb-4">
                    <div class="text-white font-medium">${escapeHtml(item.title)}</div>
                    <span class="text-sm text-white font-mono" data-range-output-for="${escapeAttr(item.id)}"></span>
                </div>
                <input
                    type="range"
                    min="${escapeAttr(item.min)}"
                    max="${escapeAttr(item.max)}"
                    value="${escapeAttr(item.value)}"
                    data-setting-id="${escapeAttr(item.id)}"
                    data-field="value"
                    data-range-output="${escapeAttr(item.id)}"
                    data-range-unit="${escapeAttr(item.unit)}"
                    class="w-full"
                >
                <div class="flex justify-between text-xs text-gray-500 mt-2">
                    ${item.markers.map((marker) => `<span>${escapeHtml(marker)}</span>`).join('')}
                </div>
            </div>
        `;
    }

    function renderEmailConfig(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="flex items-center justify-between mb-4">
                    <div>
                        <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                        <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                    </div>
                    ${renderToggleControl(item.id, item.enabled, item.id)}
                </div>
                <div class="space-y-3 ${panelStateClass(item.enabled)}" data-panel-for="${escapeAttr(item.id)}">
                    <input
                        type="email"
                        value="${escapeAttr(item.email)}"
                        data-setting-id="${escapeAttr(item.id)}"
                        data-field="email"
                        class="w-full bg-dark-800 border border-dark-600 rounded-lg px-4 py-2.5 text-white text-sm focus:outline-none focus:border-accent-purple"
                    >
                    <div class="flex items-center gap-3 text-xs text-gray-500">
                        ${item.checks.map((check) => `
                            <label class="flex items-center gap-2 cursor-pointer">
                                <input
                                    type="checkbox"
                                    ${check.checked ? 'checked' : ''}
                                    data-setting-id="${escapeAttr(item.id)}"
                                    data-field="${escapeAttr(check.id)}"
                                    class="rounded bg-dark-600 border-dark-500 text-accent-purple focus:ring-0"
                                >
                                <span>${escapeHtml(check.label)}</span>
                            </label>
                        `).join('')}
                    </div>
                </div>
            </div>
        `;
    }

    function renderWebhookConfig(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="flex items-center justify-between mb-4">
                    <div>
                        <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                        <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                    </div>
                    ${renderToggleControl(item.id, item.enabled, item.id)}
                </div>
                <div class="${panelStateClass(item.enabled)}" data-panel-for="${escapeAttr(item.id)}">
                    <input
                        type="url"
                        value="${escapeAttr(item.value)}"
                        placeholder="${escapeAttr(item.placeholder)}"
                        data-setting-id="${escapeAttr(item.id)}"
                        data-field="value"
                        class="w-full bg-dark-800 border border-dark-600 rounded-lg px-4 py-2.5 text-white text-sm focus:outline-none focus:border-accent-purple"
                    >
                </div>
            </div>
        `;
    }

    function renderTimeRange(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="flex items-center justify-between mb-4">
                    <div>
                        <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                        <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                    </div>
                    ${renderToggleControl(item.id, item.enabled, item.id)}
                </div>
                <div class="flex items-center gap-4 ${panelStateClass(item.enabled)}" data-panel-for="${escapeAttr(item.id)}">
                    <input
                        type="time"
                        value="${escapeAttr(item.start)}"
                        data-setting-id="${escapeAttr(item.id)}"
                        data-field="start"
                        class="bg-dark-800 border border-dark-600 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-accent-purple"
                    >
                    <span class="text-gray-500">${escapeHtml(item.separatorLabel)}</span>
                    <input
                        type="time"
                        value="${escapeAttr(item.end)}"
                        data-setting-id="${escapeAttr(item.id)}"
                        data-field="end"
                        class="bg-dark-800 border border-dark-600 rounded-lg px-3 py-2 text-white text-sm focus:outline-none focus:border-accent-purple"
                    >
                </div>
            </div>
        `;
    }

    function renderPasswordConfig(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="flex items-center justify-between mb-4">
                    <div>
                        <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                        <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                    </div>
                    ${renderToggleControl(item.id, item.enabled, item.id)}
                </div>
                <div class="grid grid-cols-2 gap-3 ${panelStateClass(item.enabled)}" data-panel-for="${escapeAttr(item.id)}">
                    <input
                        type="password"
                        placeholder="${escapeAttr(item.passwordPlaceholder)}"
                        data-setting-id="${escapeAttr(item.id)}"
                        data-field="password"
                        class="bg-dark-800 border border-dark-600 rounded-lg px-4 py-2.5 text-white text-sm focus:outline-none focus:border-accent-purple"
                    >
                    <input
                        type="password"
                        placeholder="${escapeAttr(item.confirmPlaceholder)}"
                        data-setting-id="${escapeAttr(item.id)}"
                        data-field="confirmPassword"
                        class="bg-dark-800 border border-dark-600 rounded-lg px-4 py-2.5 text-white text-sm focus:outline-none focus:border-accent-purple"
                    >
                </div>
            </div>
        `;
    }

    function renderToggleStatusRow(item) {
        return `
            <div class="setting-item flex items-center justify-between p-4 rounded-xl bg-dark-700/30">
                <div>
                    <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                    <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                </div>
                <div class="flex items-center gap-3">
                    <span class="${toneBadgeClass(item.statusTone)} px-2 py-1 rounded text-xs">${escapeHtml(item.statusLabel)}</span>
                    ${renderToggleControl(item.id, item.enabled)}
                </div>
            </div>
        `;
    }

    function renderToggleSelect(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="flex items-center justify-between mb-4">
                    <div>
                        <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                        <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                    </div>
                    ${renderToggleControl(item.id, item.enabled, item.id)}
                </div>
                <div class="flex items-center gap-4 ${panelStateClass(item.enabled)}" data-panel-for="${escapeAttr(item.id)}">
                    <span class="text-sm text-gray-400">${escapeHtml(item.selectLabel)}</span>
                    <select
                        data-setting-id="${escapeAttr(item.id)}"
                        data-field="value"
                        class="bg-dark-800 border border-dark-600 rounded-lg px-4 py-2 text-sm text-gray-300 focus:outline-none focus:border-accent-purple"
                    >
                        ${item.options.map((option) => `
                            <option value="${escapeAttr(option.value)}" ${option.value === item.value ? 'selected' : ''}>
                                ${escapeHtml(option.label)}
                            </option>
                        `).join('')}
                    </select>
                </div>
            </div>
        `;
    }

    function renderActionInfo(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="flex items-center justify-between mb-4">
                    <div>
                        <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                        <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                    </div>
                    <button
                        type="button"
                        data-action="passive-message"
                        data-message="${escapeAttr(item.actionMessage)}"
                        class="px-3 py-1.5 rounded-lg bg-dark-700 hover:bg-dark-600 text-gray-300 text-sm transition-all"
                    >
                        ${escapeHtml(item.actionLabel)}
                    </button>
                </div>
                <div class="text-xs text-gray-500">
                    ${item.info.map((info, index) => `
                        ${index > 0 ? '<span class="mx-1">•</span>' : ''}
                        ${escapeHtml(info.label)}: <span class="text-white">${escapeHtml(info.value)}</span>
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

    function renderDeveloperConfig(item) {
        return `
            <div class="space-y-4">
                <div class="setting-item flex items-center justify-between p-4 rounded-xl bg-dark-700/30">
                    <div>
                        <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                        <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                    </div>
                    ${renderToggleControl(item.id, item.enabled, item.id, 'hidden')}
                </div>
                <div data-panel-for="${escapeAttr(item.id)}" class="${item.enabled ? '' : 'hidden'} space-y-4 p-4 rounded-xl bg-dark-800/50 border border-dark-600">
                    <div>
                        <div class="text-sm text-white mb-2">${escapeHtml(item.logLevelLabel)}</div>
                        <select
                            data-setting-id="${escapeAttr(item.id)}"
                            data-field="logLevel"
                            class="w-full bg-dark-700 border border-dark-600 rounded-lg px-4 py-2 text-sm text-gray-300 focus:outline-none focus:border-accent-purple"
                        >
                            ${item.logLevelOptions.map((option) => `
                                <option value="${escapeAttr(option)}" ${option === item.logLevel ? 'selected' : ''}>${escapeHtml(option)}</option>
                            `).join('')}
                        </select>
                    </div>
                    <div>
                        <div class="text-sm text-white mb-2">${escapeHtml(item.driverPathLabel)}</div>
                        <input
                            type="text"
                            value="${escapeAttr(item.driverPath)}"
                            data-setting-id="${escapeAttr(item.id)}"
                            data-field="driverPath"
                            class="w-full bg-dark-700 border border-dark-600 rounded-lg px-4 py-2 text-sm text-gray-300 font-mono focus:outline-none focus:border-accent-purple"
                        >
                    </div>
                    <div class="flex items-center justify-between">
                        <div class="text-sm text-gray-400">${escapeHtml(item.headlessLabel)}</div>
                        ${renderToggleControl(item.id, item.headlessEnabled, '', '', 'headlessEnabled')}
                    </div>
                </div>
            </div>
        `;
    }

    function renderProxyConfig(item) {
        return `
            <div class="setting-item p-4 rounded-xl bg-dark-700/30">
                <div class="flex items-center justify-between mb-4">
                    <div>
                        <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                        <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                    </div>
                    ${renderToggleControl(item.id, item.enabled, item.id)}
                </div>
                <div class="grid grid-cols-3 gap-3 ${panelStateClass(item.enabled)}" data-panel-for="${escapeAttr(item.id)}">
                    <select
                        data-setting-id="${escapeAttr(item.id)}"
                        data-field="protocol"
                        class="bg-dark-800 border border-dark-600 rounded-lg px-3 py-2 text-sm text-gray-300"
                    >
                        ${item.protocolOptions.map((option) => `
                            <option value="${escapeAttr(option)}" ${option === item.protocol ? 'selected' : ''}>${escapeHtml(option)}</option>
                        `).join('')}
                    </select>
                    <input
                        type="text"
                        value="${escapeAttr(item.host)}"
                        placeholder="${escapeAttr(item.hostPlaceholder)}"
                        data-setting-id="${escapeAttr(item.id)}"
                        data-field="host"
                        class="bg-dark-800 border border-dark-600 rounded-lg px-3 py-2 text-sm text-gray-300"
                    >
                    <input
                        type="text"
                        value="${escapeAttr(item.port)}"
                        placeholder="${escapeAttr(item.portPlaceholder)}"
                        data-setting-id="${escapeAttr(item.id)}"
                        data-field="port"
                        class="bg-dark-800 border border-dark-600 rounded-lg px-3 py-2 text-sm text-gray-300"
                    >
                </div>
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

    function renderAboutHero(item) {
        return `
            <div class="text-center mb-8">
                <div class="w-20 h-20 rounded-2xl bg-gradient-to-br from-accent-purple to-accent-cyan flex items-center justify-center text-white font-bold text-3xl mx-auto mb-4 shadow-lg shadow-accent-purple/20">
                    ${escapeHtml(item.logoText)}
                </div>
                <h3 class="text-2xl font-bold text-white mb-1">${escapeHtml(item.productName)}</h3>
                <p class="text-gray-500 text-sm">${escapeHtml(item.description)}</p>
                <div class="mt-3 inline-flex items-center gap-2 px-3 py-1 rounded-full ${toneBadgeClass(item.statusTone)} text-xs border">
                    <span class="w-1.5 h-1.5 ${toneDotClass(item.statusTone)} rounded-full animate-pulse"></span>
                    ${escapeHtml(item.statusLabel)}
                </div>
            </div>
        `;
    }

    function renderStatsGrid(item) {
        return `
            <div class="grid grid-cols-2 gap-4 mb-6">
                ${item.items.map((entry) => `
                    <div class="p-4 rounded-xl bg-dark-700/30 text-center">
                        <div class="text-2xl font-bold text-white font-mono">${escapeHtml(entry.value)}</div>
                        <div class="text-xs text-gray-500 mt-1">${escapeHtml(entry.label)}</div>
                    </div>
                `).join('')}
            </div>
        `;
    }

    function renderKeyValueList(item) {
        return `
            <div class="space-y-3 mb-6">
                ${item.items.map((entry, index) => `
                    <div class="flex justify-between text-sm py-2 ${index < item.items.length - 1 ? 'border-b border-dark-600/50' : ''}">
                        <span class="text-gray-500">${escapeHtml(entry.label)}</span>
                        <span class="text-white ${index < item.items.length - 1 ? 'font-mono' : ''}">${escapeHtml(entry.value)}</span>
                    </div>
                `).join('')}
            </div>
        `;
    }

    function renderLinkButtons(item) {
        return `
            <div class="flex gap-3">
                ${item.items.map((entry) => `
                    <button
                        type="button"
                        data-link-message="${escapeAttr(entry.message)}"
                        class="flex-1 py-2.5 rounded-lg bg-dark-700 hover:bg-dark-600 text-gray-300 text-center text-sm transition-all"
                    >
                        ${escapeHtml(entry.label)}
                    </button>
                `).join('')}
            </div>
        `;
    }

    function renderNumberInputRow(item) {
        return `
            <div class="setting-item flex items-center justify-between p-4 rounded-xl bg-dark-700/30">
                <div>
                    <div class="text-white font-medium mb-1">${escapeHtml(item.title)}</div>
                    <div class="text-sm text-gray-500">${escapeHtml(item.description)}</div>
                </div>
                <div class="flex items-center gap-3">
                    <input
                        type="number"
                        min="${escapeAttr(String(item.min || 0))}"
                        max="${escapeAttr(String(item.max || 999))}"
                        step="${escapeAttr(String(item.step || 1))}"
                        value="${escapeAttr(String(item.value))}"
                        data-setting-id="${escapeAttr(item.id)}"
                        data-field="value"
                        class="w-24 bg-dark-800 border border-dark-600 rounded-lg px-3 py-2 text-white text-sm text-right focus:outline-none focus:border-accent-purple"
                    >
                    <span class="text-sm text-gray-500">${escapeHtml(item.unit || '')}</span>
                    ${item.restoreButton ? `
                        <button
                            type="button"
                            data-restore-default="true"
                            data-setting-id="${escapeAttr(item.id)}"
                            class="px-3 py-1.5 rounded-lg bg-dark-800 hover:bg-dark-600 text-gray-300 text-xs transition-all"
                        >
                            ${escapeHtml(item.restoreButton.label)}
                        </button>
                    ` : ''}
                </div>
            </div>
        `;
    }

    function renderFooterNote(item) {
        return `<div class="mt-6 text-center text-xs text-gray-600">${escapeHtml(item.value)}</div>`;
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

    // Map settingId to config key (frontend camelCase ID -> backend snake_case key)
    const SETTING_ID_TO_CONFIG_KEY = {
        'articleMarker': 'article_marker',
        'directoryConfigFileName': 'directory_config',
        'defaultBrowserPath': 'driver_path',
        'autoStart': 'auto_start',
        'autoSaveDraft': 'auto_save_draft',
        'autoLock': 'auto_lock',
        'runtimeDataPath': 'runtime_data_path',
        'privacyDataPath': 'privacy_data_path',
        'themeMode': 'theme_mode',
        'accentColor': 'accent_color',
        'animationEnabled': 'animation_enabled',
        'smtpEnabled': 'smtp_enabled',
        'webhookUrl': 'webhook_url',
        'quietHoursEnabled': 'quiet_hours_enabled',
        'proxyEnabled': 'proxy_enabled',
        'developerMode': 'developer_mode',
        'performanceMonitor': 'performance_monitor',
        'verboseLogging': 'verbose_logging',
        'seleniumDriverPath': 'selenium_driver_path',
        'headlessEnabled': 'headless_enabled',
        'proxyProtocol': 'proxy_protocol',
        'proxyHost': 'proxy_host',
        'proxyPort': 'proxy_port',
        'auditLogRetention': 'audit_log_days',
        'auditLogMaxSize': 'audit_log_max_size_mb',
    };

    function getConfigKey(settingId) {
        return SETTING_ID_TO_CONFIG_KEY[settingId] || settingId;
    }

    function collectSettings() {
        const settings = {};

        root.querySelectorAll('[data-setting-id][data-field]').forEach((element) => {
            const settingId = element.dataset.settingId;
            const field = element.dataset.field;
            if (!settingId || !field) {
                return;
            }

            // Convert frontend settingId to backend config key
            let configKey = getConfigKey(settingId);

            // Handle enabled field - convert to separate config key with _enabled suffix
            if (field === 'enabled') {
                // For items like articleMarker, autoSaveDraft, the enabled field maps to a separate config key
                const enabledKeyMap = {
                    'articleMarker': 'article_marker_enabled',
                    'autoStart': 'auto_start',
                    'autoSaveDraft': 'auto_save_draft_enabled',
                    'autoLock': 'auto_lock_enabled',
                    'animationEnabled': 'animation_enabled',
                    'performanceMonitor': 'performance_monitor_enabled',
                    'developerMode': 'developer_mode_enabled',
                };
                if (enabledKeyMap[settingId]) {
                    configKey = enabledKeyMap[settingId];
                } else {
                    // Fallback: append _enabled to the base config key
                    configKey = configKey + '_enabled';
                }

                const isEnabled = element.dataset.role === 'toggle'
                    ? element.classList.contains('active')
                    : element.checked;
                settings[configKey] = isEnabled;
                return;
            }

            // Handle different field types
            if (element.dataset.role === 'toggle') {
                const isEnabled = element.classList.contains('active');
                if (field === 'enabled') {
                    // For 'enabled' field, store boolean directly
                    settings[configKey] = isEnabled;
                } else {
                    // For other fields on toggle (like headlessEnabled), store as nested
                    if (!settings[configKey]) {
                        settings[configKey] = {};
                    }
                    settings[configKey][field] = isEnabled;
                }
                return;
            }

            if (element.type === 'checkbox') {
                if (!settings[configKey]) {
                    settings[configKey] = {};
                }
                settings[configKey][field] = element.checked;
                return;
            }

            // For 'value' field, store directly (not nested)
            // Special case: autoLock value field should be auto_lock_timeout
            if (field === 'value') {
                if (settingId === 'autoLock') {
                    settings['auto_lock_timeout'] = element.value;
                } else {
                    settings[configKey] = element.value;
                }
            } else {
                // For other fields, store as nested
                if (!settings[configKey]) {
                    settings[configKey] = {};
                }
                settings[configKey][field] = element.value;
            }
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

    function getBackupImportAccept() {
        const backupItem = findItem('backupRestore');
        return backupItem?.importAccept || '.json,.zip';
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

    function panelStateClass(enabled) {
        return enabled ? '' : 'opacity-50 pointer-events-none';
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

    function toneBadgeClass(tone) {
        return {
            green: 'bg-accent-green/10 text-accent-green border border-accent-green/30',
            red: 'bg-accent-red/10 text-accent-red border border-accent-red/30',
            yellow: 'bg-accent-yellow/10 text-accent-yellow border border-accent-yellow/30',
            cyan: 'bg-accent-cyan/10 text-accent-cyan border border-accent-cyan/30',
            purple: 'bg-accent-purple/10 text-accent-purple border border-accent-purple/30',
        }[tone] || 'bg-dark-700 text-gray-300 border border-dark-600';
    }

    function toneDotClass(tone) {
        return {
            green: 'bg-accent-green',
            red: 'bg-accent-red',
            yellow: 'bg-accent-yellow',
            cyan: 'bg-accent-cyan',
            purple: 'bg-accent-purple',
        }[tone] || 'bg-white';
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
            shield: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955 11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824 10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z"></path>',
            info: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>',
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
