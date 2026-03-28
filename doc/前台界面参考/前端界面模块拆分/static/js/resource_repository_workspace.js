(() => {
    const ENDPOINT = '/api/mock/resource-repository/page-data';
    const state = {
        payload: null,
        directoryMap: new Map(),
        folderIndex: new Map(),
        currentPath: '',
        activeTagId: '',
        activeFileId: '',
        fileSearchTerm: '',
        tagSearchTerm: '',
        categoryFilter: 'all',
        propertyFilter: 'all',
        statusFilter: 'all',
        selectedFileIds: new Set(),
        autoSyncEnabled: false,
        editingFolderPath: '',
        privatePublishFileIds: [],
    };

    const els = {};

    document.addEventListener('DOMContentLoaded', init);

    async function init() {
        cacheElements();
        bindEvents();
        await loadData();
    }

    function cacheElements() {
        const ids = [
            'resourceRepositoryHeader', 'currentRepositoryPath', 'assetRepositoryPath', 'breadcrumbContainer',
            'systemFolderCount', 'folderListContainer', 'pinnedFolderContainer', 'tagSearchInput', 'tagContainer', 'noTagResult',
            'fileSearchInput', 'categoryFilter', 'propertyFilter', 'statusFilter', 'fileListContainer',
            'selectAll', 'autoSyncBtn', 'autoSyncIcon', 'autoSyncText', 'autoSyncStatus', 'previewModal',
            'previewTitle', 'previewMeta', 'previewCreatedAt', 'previewUpdatedAt', 'previewStatus',
            'previewWordCount', 'previewTagsContainer', 'platformStatusSection', 'platformStatusList',
            'publishHistoryList', 'previewQuickActions', 'previewContentContainer', 'folderSettingsModal',
            'folderSettingsName', 'folderCoverPreview', 'folderCoverPlaceholder', 'folderCoverInput',
            'folderPrefixContent', 'folderSuffixContent', 'applyToSubfolders', 'privatePublishModal',
            'privatePublishFileName', 'privateConfirmCheckbox', 'privateConfirmBtn'
        ];
        ids.forEach((id) => { els[id] = document.getElementById(id); });
        els.batchPublishButton = document.querySelector('button[onclick="batchPublish()"]');
        els.folderCategoryContainer = els.folderSettingsModal?.querySelector('.flex.flex-wrap.gap-2.mb-3');
    }

    function bindEvents() {
        els.tagSearchInput?.addEventListener('input', (event) => {
            state.tagSearchTerm = event.target.value.trim().toLowerCase();
            renderTags();
        });
        els.fileSearchInput?.addEventListener('input', (event) => {
            state.fileSearchTerm = event.target.value.trim().toLowerCase();
            renderFiles();
        });
        [['categoryFilter', 'categoryFilter'], ['propertyFilter', 'propertyFilter'], ['statusFilter', 'statusFilter']].forEach(([id, key]) => {
            els[id]?.addEventListener('change', (event) => {
                state[key] = event.target.value;
                renderFiles();
            });
        });
        els.folderCoverInput?.addEventListener('input', () => updateFolderCoverPreview(els.folderCoverInput.value.trim()));
        document.addEventListener('keydown', (event) => {
            if (event.key !== 'Escape') return;
            window.closePreviewModal();
            window.closeFolderSettings();
            window.closePrivatePublishModal();
        });
    }

    async function loadData() {
        try {
            const response = await fetch(ENDPOINT, { headers: { Accept: 'application/json' } });
            if (!response.ok) throw new Error(`接口请求失败：${response.status}`);
            state.payload = stripComments(await response.json());
            state.directoryMap = new Map(state.payload.directoryBrowser.nodes.map((node) => [node.path, node]));
            state.folderIndex = buildFolderIndex();
            state.currentPath = state.payload.directoryBrowser.currentPath || '';
            state.autoSyncEnabled = Boolean(state.payload.page.autoSync.enabled);
            hydrateStaticParts();
            renderDirectoryView();
        } catch (error) {
            showNotification(error instanceof Error ? error.message : '资源仓库数据加载失败', 'error');
        }
    }

    function stripComments(value) {
        if (Array.isArray(value)) return value.map(stripComments);
        if (value && typeof value === 'object') {
            const result = {};
            Object.entries(value).forEach(([key, nested]) => {
                if (!key.startsWith('__comment')) result[key] = stripComments(nested);
            });
            return result;
        }
        return value;
    }

    function buildFolderIndex() {
        const index = new Map();
        const nodes = state.payload?.directoryBrowser?.nodes || [];
        nodes.forEach((node) => {
            index.set(node.path, {
                path: node.path,
                name: node.name,
                settingsKey: node.settingsKey || node.path || '__root__',
            });
            (node.childFolders || []).forEach((folder) => {
                index.set(folder.path, {
                    path: folder.path,
                    name: folder.name,
                    settingsKey: folder.settingsKey || folder.path || '__root__',
                });
            });
        });
        (state.payload?.pinnedFolders?.items || []).forEach((folder) => {
            index.set(folder.path, {
                path: folder.path,
                name: folder.name,
                settingsKey: folder.settingsKey || folder.path || '__root__',
            });
        });
        return index;
    }

    function hydrateStaticParts() {
        const { page, filesPanel } = state.payload;
        els.resourceRepositoryHeader?.querySelector('h1')?.replaceChildren(document.createTextNode(page.title));
        els.resourceRepositoryHeader?.querySelector('p.text-gray-500')?.replaceChildren(document.createTextNode(page.description));
        if (page.repositoryCards[0]) els.currentRepositoryPath.textContent = page.repositoryCards[0].path;
        if (page.repositoryCards[1]) els.assetRepositoryPath.textContent = page.repositoryCards[1].path;
        renderSelectOptions(els.categoryFilter, filesPanel.filters.categories);
        renderSelectOptions(els.propertyFilter, filesPanel.filters.properties);
        renderSelectOptions(els.statusFilter, filesPanel.filters.statuses);
        updateAutoSyncButton();
    }

    function renderDirectoryView() {
        const files = getVisibleFiles();
        if (!files.some((file) => file.id === state.activeFileId)) state.activeFileId = files[0]?.id || '';
        renderBreadcrumb();
        renderFolders();
        renderPinnedFolders();
        renderTags();
        renderFiles();
        hydratePreview(resolveFile(state.activeFileId));
        updateSelectAllState();
        updateBatchButtonState();
    }

    function renderBreadcrumb() {
        let crumbs = [{ label: state.payload.directoryBrowser.rootLabel, path: '' }];
        if (state.currentPath.startsWith('__')) {
            const meta = resolveFolderMeta(state.currentPath);
            if (meta) {
                crumbs.push({ label: meta.name, path: state.currentPath });
            }
        } else {
            const parts = state.currentPath ? state.currentPath.split('/') : [];
            crumbs = crumbs.concat(parts.map((_, index) => ({
                label: parts[index],
                path: parts.slice(0, index + 1).join('/'),
            })));
        }

        els.breadcrumbContainer.innerHTML = crumbs.map((item, index) => {
            const separator = index === 0 ? '' : `<svg class="w-4 h-4 text-gray-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path></svg>`;
            if (index === crumbs.length - 1) return `${separator}<span class="text-white">${escapeHtml(item.label)}</span>`;
            const home = index === 0 ? `<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"></path></svg>` : '';
            return `${separator}<button class="breadcrumb-item flex items-center gap-1 text-gray-400 hover:text-accent-purple" onclick="navigateDirectory('${escapeAttr(item.path)}')">${home}${escapeHtml(item.label)}</button>`;
        }).join('');
    }

    function renderFolders() {
        const node = getCurrentNode();
        const parentPath = state.currentPath.includes('/') ? state.currentPath.split('/').slice(0, -1).join('/') : '';
        const rows = [];

        if (state.currentPath) {
            rows.push(`<div class="folder-item flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer group" onclick="navigateDirectory('${escapeAttr(parentPath)}')">${folderIcon('text-gray-300')}<span class="text-sm text-gray-200 font-medium flex-1">..</span><span class="text-xs text-gray-500">返回上级</span></div>`);
        }

        node.childFolders.forEach((folder) => {
            rows.push(`<div class="folder-item flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer group" onclick="navigateDirectory('${escapeAttr(folder.path)}')">${folderIcon(folder.tone === 'accent' ? 'text-accent-purple' : 'text-accent-yellow')}<span class="text-sm text-gray-300 flex-1">${escapeHtml(folder.name)}</span><span class="text-xs text-gray-500">${folder.count}</span><button onclick="openFolderSettings('${escapeAttr(folder.path)}');event.stopPropagation()" class="folder-settings-btn p-1 rounded hover:bg-dark-600 text-gray-400 hover:text-accent-purple" title="文件夹设置">${settingsIcon('w-3.5 h-3.5')}</button></div>`);
        });

        els.systemFolderCount.textContent = String(node.childFolders.length);
        els.folderListContainer.innerHTML = rows.join('') || '<div class="text-xs text-gray-500 px-3 py-2">当前目录没有子文件夹</div>';
    }

    function renderPinnedFolders() {
        if (!els.pinnedFolderContainer) return;
        const items = state.payload.pinnedFolders?.items || [];
        els.pinnedFolderContainer.innerHTML = items.map((folder) => `
            <div class="folder-item flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer group ${folder.tone === 'accent' ? 'bg-accent-purple/5 border border-accent-purple/20' : ''}"
                onclick="navigateDirectory('${escapeAttr(folder.path)}')">
                ${folderIcon(folder.tone === 'accent' ? 'text-accent-purple' : folder.tone === 'success' ? 'text-accent-green' : 'text-accent-yellow', folder.icon)}
                <span class="text-sm ${folder.tone === 'accent' ? 'text-accent-purple font-medium' : 'text-gray-300'} flex-1">${escapeHtml(folder.name)}</span>
                <span class="text-xs ${folder.tone === 'accent' ? 'text-accent-purple/70' : 'text-gray-500'}">${folder.count}</span>
                ${folder.badge ? `<span class="text-[10px] px-1.5 py-0.5 rounded bg-accent-purple/20 text-accent-purple">${escapeHtml(folder.badge)}</span>` : ''}
                <button onclick="openFolderSettings('${escapeAttr(folder.path)}');event.stopPropagation()" class="folder-settings-btn p-1 rounded hover:bg-dark-600 text-gray-400 hover:text-accent-purple" title="文件夹设置">
                    ${settingsIcon('w-3.5 h-3.5')}
                </button>
            </div>
        `).join('');
    }

    function renderTags() {
        const tags = state.payload.tagsPanel.tags.filter((tag) => tag.name.toLowerCase().includes(state.tagSearchTerm));
        els.tagContainer.innerHTML = tags.map((tag) => {
            const active = tag.id === state.activeTagId ? ' ring-2 ring-white/40' : '';
            return `<span class="tag-pill px-2.5 py-1 rounded-full ${tagToneClass(tag.tone)} text-xs cursor-pointer hover:brightness-110 transition-all${active}" data-tag="${escapeAttr(tag.name)}" onclick="toggleTag('${escapeAttr(tag.id)}')">${escapeHtml(tag.name)}</span>`;
        }).join('') + '<span class="tag-pill px-2.5 py-1 rounded-full bg-dark-600 text-gray-400 text-xs cursor-pointer hover:bg-dark-500 transition-all" data-tag="more">+ 更多</span>';
        els.noTagResult?.classList.toggle('hidden', tags.length > 0);
    }

    function renderFiles() {
        const files = getVisibleFiles();
        if (files.length === 0) {
            els.fileListContainer.innerHTML = `<div class="p-6 rounded-xl border border-dashed border-dark-600 text-sm text-gray-500 text-center">${escapeHtml(state.payload.filesPanel.emptyText)}</div>`;
            hydratePreview(null);
            return;
        }

        els.fileListContainer.innerHTML = files.map((file) => {
            const selected = file.id === state.activeFileId ? ' selected' : '';
            const checked = state.selectedFileIds.has(file.id) ? ' checked' : '';
            return `<div class="file-item${selected} flex items-center gap-3 p-3 rounded-xl border border-dark-600/50 cursor-pointer group" data-file-id="${escapeAttr(file.id)}" onclick="selectFileById('${escapeAttr(file.id)}')"><input type="checkbox" class="checkbox-custom file-checkbox"${checked} onchange="updateFileSelection('${escapeAttr(file.id)}', event)" onclick="event.stopPropagation()"><div class="w-10 h-10 rounded-lg bg-accent-purple/20 flex items-center justify-center text-accent-purple flex-shrink-0">${fileIcon('w-5 h-5')}</div><div class="flex-1 min-w-0"><div class="flex items-center gap-2 mb-1"><h4 class="text-sm font-medium text-white truncate">${escapeHtml(file.name.replace(/\.md$/i, ''))}</h4>${renderBadges(file)}</div><div class="flex items-center gap-3 text-xs text-gray-500"><span>${escapeHtml(file.updatedAt.split(' ')[0])}</span><span>•</span><span>${escapeHtml(file.size)}</span><span>•</span><span class="flex items-center gap-1">${tagIcon('w-3 h-3')}${escapeHtml(file.tags.slice(0, 2).join(', '))}</span></div></div><div class="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity"><button onclick="openPreviewModal(event, '${escapeAttr(file.id)}')" class="p-2 rounded-lg hover:bg-dark-600 text-gray-400 hover:text-accent-cyan transition-all" title="预览">${eyeIcon('w-4 h-4')}</button><button onclick="runQuickAction('编辑文件');event.stopPropagation()" class="p-2 rounded-lg hover:bg-dark-600 text-gray-400 hover:text-accent-purple transition-all" title="编辑">${editIcon('w-4 h-4')}</button><button onclick="runQuickAction('删除文件');event.stopPropagation()" class="p-2 rounded-lg hover:bg-dark-600 text-gray-400 hover:text-accent-pink transition-all" title="删除">${deleteIcon('w-4 h-4')}</button></div></div>`;
        }).join('');
    }

    function getVisibleFiles() {
        const currentFiles = getCurrentNode().fileIds.map(resolveFile).filter(Boolean);
        const activeTagName = resolveTagName(state.activeTagId);
        return currentFiles.filter((file) => {
            const searchSource = [file.name, file.summary, file.categoryLabel, file.visibilityLabel, ...file.tags].join(' ').toLowerCase();
            const categoryOk = state.categoryFilter === 'all' || file.categoryId === state.categoryFilter;
            const propertyOk = state.propertyFilter === 'all' || file.property === state.propertyFilter || file.visibility === state.propertyFilter;
            const statusOk = state.statusFilter === 'all' || (state.statusFilter === 'latest' && file.isLatest) || (state.statusFilter === 'pending' && file.needsSync) || file.status === state.statusFilter;
            const searchOk = !state.fileSearchTerm || searchSource.includes(state.fileSearchTerm);
            const tagOk = !activeTagName || file.tags.includes(activeTagName);
            return categoryOk && propertyOk && statusOk && searchOk && tagOk;
        });
    }

    function renderBadges(file) {
        const badges = [badge(file.statusLabel, file.statusTone), badge(file.propertyLabel, file.propertyTone)];
        if (file.visibility !== file.property) badges.push(badge(file.visibilityLabel, file.visibilityTone));
        if (file.isLatest) badges.push(badge('最新版', 'cyan'));
        if (file.needsSync) badges.push(badge('待更新', 'yellow'));
        return badges.join('');
    }

    function hydratePreview(file) {
        if (!file) {
            els.previewTitle.textContent = '当前目录暂无文件';
            els.previewMeta.textContent = 'Markdown • 0 KB';
            els.previewCreatedAt.textContent = '-';
            els.previewUpdatedAt.textContent = '-';
            els.previewStatus.innerHTML = `${statusDot('cyan')}未选择`;
            els.previewWordCount.textContent = '0 字';
            els.previewTagsContainer.innerHTML = '';
            els.platformStatusSection.classList.add('hidden');
            els.platformStatusList.innerHTML = '';
            els.publishHistoryList.innerHTML = '';
            els.previewQuickActions.innerHTML = '';
            els.previewContentContainer.innerHTML = '<p class="text-gray-500">请选择一个文件以查看预览内容。</p>';
            return;
        }

        els.previewTitle.textContent = file.preview.title;
        els.previewMeta.textContent = `Markdown • ${file.size}`;
        els.previewCreatedAt.textContent = file.updatedAt.split(' ')[0];
        els.previewUpdatedAt.textContent = file.preview.lastUpdated;
        els.previewStatus.innerHTML = `${statusDot(file.statusTone)}${escapeHtml(file.statusLabel)}`;
        els.previewWordCount.textContent = `${file.wordCount.toLocaleString('zh-CN')} 字`;
        els.previewTagsContainer.innerHTML = file.tags.map((tag, index) => {
            const tones = ['purple', 'cyan', 'pink', 'default'];
            return `<span class="tag-pill px-2.5 py-1 rounded-full ${tagToneClass(tones[index] || 'default')} text-xs cursor-pointer hover:brightness-110">${escapeHtml(tag)}</span>`;
        }).join('') + '<span class="tag-pill px-2.5 py-1 rounded-full bg-dark-600 text-gray-400 text-xs cursor-pointer hover:bg-dark-500">+</span>';
        els.platformStatusSection.classList.toggle('hidden', file.status !== 'published');
        els.platformStatusList.innerHTML = file.platformTargets.map((item) => renderPlatformStatus(item)).join('');
        els.publishHistoryList.innerHTML = file.history.map((item) => renderHistory(item)).join('');
        els.previewQuickActions.innerHTML = file.preview.quickActions.map((action) => renderQuickAction(action)).join('');
        els.previewContentContainer.innerHTML = file.preview.contentLines.map((line, index) => `<p class="${index < file.preview.contentLines.length - 1 ? 'mb-2' : ''}${index === 0 ? ' text-white font-medium' : ''}">${escapeHtml(line)}</p>`).join('');
    }

    function renderPlatformStatus(item) {
        const subtitle = item.status === 'pending' ? '当前版本待同步' : item.status === 'failed' ? '同步失败，请查看详情' : '已同步至最新版本';
        const action = item.status === 'pending'
            ? `<button onclick="syncToPlatform('${escapeAttr(item.platform)}', '${escapeAttr(item.account)}')" class="p-1 rounded hover:bg-dark-600 text-gray-500 hover:text-accent-purple transition-all" title="立即同步">${syncIcon('w-3.5 h-3.5')}</button>`
            : `<button onclick="deletePlatformArticle('${escapeAttr(item.platform)}', '${escapeAttr(item.account)}')" class="p-1 rounded hover:bg-dark-600 text-gray-500 hover:text-accent-red transition-all opacity-0 group-hover:opacity-100" title="删除该平台文章">${deleteIcon('w-3.5 h-3.5')}</button>`;
        return `<div class="flex items-center gap-3 p-2 rounded-lg bg-dark-700/30 group"><div class="w-8 h-8 rounded-lg ${statusPanelToneClass(item.tone)} flex items-center justify-center flex-shrink-0">${statusPanelIcon(item.tone)}</div><div class="flex-1 min-w-0"><p class="text-xs text-white flex items-center gap-1">${escapeHtml(item.platform)}<span class="text-gray-500">•</span><span class="text-gray-400">${escapeHtml(item.account)}</span></p><p class="text-xs text-gray-500">${escapeHtml(subtitle)}</p></div><div class="flex items-center gap-2"><span class="text-xs ${statusTextToneClass(item.tone)}">${escapeHtml(item.statusLabel)}</span>${action}</div></div>`;
    }

    function renderHistory(item) {
        return `<div class="flex items-center gap-3 p-2 rounded-lg bg-dark-700/30"><div class="w-8 h-8 rounded-lg ${statusPanelToneClass(item.tone)} flex items-center justify-center flex-shrink-0">${statusPanelIcon(item.tone)}</div><div class="flex-1 min-w-0"><p class="text-xs text-white truncate">${escapeHtml(item.action)}</p><p class="text-[10px] text-gray-500 flex items-center gap-1"><span>${escapeHtml(item.account)}</span><span>•</span><span>${escapeHtml(item.time)}</span></p></div><span class="text-xs ${statusTextToneClass(item.tone)}">${escapeHtml(item.result)}</span></div>`;
    }

    function renderQuickAction(action) {
        const highlight = action.id === 'publish' ? 'bg-accent-purple/20 hover:bg-accent-purple/30 text-accent-purple' : 'bg-dark-700/50 hover:bg-dark-600 text-gray-300';
        const icon = action.id === 'edit' ? editIcon('w-3.5 h-3.5') : action.id === 'copy' ? copyIcon('w-3.5 h-3.5') : action.id === 'export' ? exportIcon('w-3.5 h-3.5') : uploadIcon('w-3.5 h-3.5');
        return `<button onclick="runQuickAction('${escapeAttr(action.label)}')" class="p-2 rounded-lg ${highlight} text-xs transition-all flex items-center justify-center gap-1">${icon}${escapeHtml(action.label)}</button>`;
    }

    window.navigateDirectory = (path) => {
        state.currentPath = path || '';
        state.selectedFileIds.clear();
        state.activeTagId = '';
        state.fileSearchTerm = '';
        if (els.fileSearchInput) els.fileSearchInput.value = '';
        renderDirectoryView();
    };

    window.toggleTag = (tagId) => {
        state.activeTagId = state.activeTagId === tagId ? '' : tagId;
        renderTags();
        renderFiles();
        hydratePreview(resolveFile(state.activeFileId));
    };

    window.selectFileById = (fileId) => {
        state.activeFileId = fileId;
        renderFiles();
        hydratePreview(resolveFile(fileId));
    };

    window.selectFile = (element) => {
        const fileId = element?.dataset?.fileId;
        if (fileId) window.selectFileById(fileId);
    };

    window.updateFileSelection = (fileId, event) => {
        event.stopPropagation();
        if (event.target.checked) state.selectedFileIds.add(fileId);
        else state.selectedFileIds.delete(fileId);
        updateSelectAllState();
        updateBatchButtonState();
    };

    window.updateBatchActions = (event) => {
        event.stopPropagation();
        updateBatchButtonState();
    };

    window.toggleSelectAll = () => {
        const files = getVisibleFiles();
        const selectAll = !files.every((file) => state.selectedFileIds.has(file.id));
        files.forEach((file) => selectAll ? state.selectedFileIds.add(file.id) : state.selectedFileIds.delete(file.id));
        renderFiles();
        updateSelectAllState();
        updateBatchButtonState();
    };

    window.syncRepository = () => showNotification(state.payload.notifications.syncSuccess, 'success');

    window.toggleAutoSync = () => {
        state.autoSyncEnabled = !state.autoSyncEnabled;
        updateAutoSyncButton();
        showNotification(state.autoSyncEnabled ? state.payload.notifications.autoSyncOn : state.payload.notifications.autoSyncOff, state.autoSyncEnabled ? 'success' : 'info');
    };

    function updateAutoSyncButton() {
        if (state.autoSyncEnabled) {
            els.autoSyncBtn.classList.add('border-accent-purple', 'bg-accent-purple/10');
            els.autoSyncBtn.classList.remove('border-dark-600');
            els.autoSyncText.textContent = state.payload.page.autoSync.enabledLabel;
            els.autoSyncStatus.classList.remove('bg-gray-500');
            els.autoSyncStatus.classList.add('bg-accent-green', 'animate-pulse');
            els.autoSyncIcon.innerHTML = eyeIcon('w-4 h-4');
        } else {
            els.autoSyncBtn.classList.remove('border-accent-purple', 'bg-accent-purple/10');
            els.autoSyncBtn.classList.add('border-dark-600');
            els.autoSyncText.textContent = state.payload.page.autoSync.disabledLabel;
            els.autoSyncStatus.classList.add('bg-gray-500');
            els.autoSyncStatus.classList.remove('bg-accent-green', 'animate-pulse');
            els.autoSyncIcon.innerHTML = eyeOffIcon('w-4 h-4');
        }
    }

    window.batchPublish = () => {
        if (state.selectedFileIds.size === 0) return showNotification(state.payload.notifications.selectFileFirst, 'warning');
        const selectedFiles = state.payload.files.filter((file) => state.selectedFileIds.has(file.id));
        const privateFiles = selectedFiles.filter((file) => file.isPrivate);
        if (privateFiles.length > 0) return window.openPrivatePublishModal(privateFiles.length === 1 ? privateFiles[0].name : `批量发布（${privateFiles.length} 个私密资源）`, { fileIds: privateFiles.map((file) => file.id) });
        showNotification(state.payload.notifications.batchPublishSuccess, 'success');
    };

    window.openPreviewModal = (event, idOrName) => {
        event?.stopPropagation();
        const file = resolveFile(idOrName);
        if (!file) return;
        state.activeFileId = file.id;
        hydratePreview(file);
        els.previewModal.classList.remove('hidden');
        requestAnimationFrame(() => els.previewModal.querySelector('.modal-content')?.classList.remove('translate-x-full'));
    };

    window.closePreviewModal = () => {
        const panel = els.previewModal?.querySelector('.modal-content');
        panel?.classList.add('translate-x-full');
        setTimeout(() => els.previewModal?.classList.add('hidden'), 300);
    };

    window.openFolderSettings = (path) => {
        const node = resolveFolderMeta(path);
        if (!node) return;
        const settingsKey = node.settingsKey || path || '__root__';
        const settings = state.payload.foldersPanel.settings[settingsKey] || { cover: '', prefix: '', suffix: '', categoryIds: [], applyToSubfolders: false };
        state.editingFolderPath = settingsKey;
        els.folderSettingsName.textContent = node.name || '目录';
        els.folderCoverInput.value = settings.cover || '';
        els.folderPrefixContent.value = settings.prefix || '';
        els.folderSuffixContent.value = settings.suffix || '';
        els.applyToSubfolders.checked = Boolean(settings.applyToSubfolders);
        updateFolderCoverPreview(settings.cover || '');
        renderFolderCategories(settings.categoryIds || []);
        els.folderSettingsModal.classList.remove('hidden');
    };

    function renderFolderCategories(selectedIds) {
        if (!els.folderCategoryContainer) return;
        els.folderCategoryContainer.innerHTML = state.payload.folderSettingsModal.categoryOptions.map((option) => {
            const active = selectedIds.includes(option.id);
            const cls = active ? 'bg-accent-purple/20 text-accent-purple border border-accent-purple/30' : 'bg-dark-700 text-gray-400 hover:bg-dark-600';
            return `<label class="px-3 py-1.5 rounded-lg ${cls} text-sm cursor-pointer transition-all"><input type="checkbox" class="hidden folder-category-checkbox" value="${escapeAttr(option.id)}" ${active ? 'checked' : ''}><span>${escapeHtml(option.label)}</span></label>`;
        }).join('');
    }

    window.closeFolderSettings = () => {
        els.folderSettingsModal.classList.add('hidden');
        state.editingFolderPath = '';
    };

    window.saveFolderSettings = () => {
        const categoryIds = Array.from(els.folderCategoryContainer?.querySelectorAll('.folder-category-checkbox:checked') || []).map((node) => node.value);
        state.payload.foldersPanel.settings[state.editingFolderPath || '__root__'] = {
            cover: els.folderCoverInput.value.trim(),
            prefix: els.folderPrefixContent.value,
            suffix: els.folderSuffixContent.value,
            categoryIds,
            applyToSubfolders: els.applyToSubfolders.checked,
        };
        showNotification(state.payload.notifications.folderSettingsSaved.replace('{name}', els.folderSettingsName.textContent), 'success');
        window.closeFolderSettings();
    };

    function updateFolderCoverPreview(url) {
        if (url) {
            els.folderCoverPreview.src = url;
            els.folderCoverPreview.classList.remove('hidden');
            els.folderCoverPlaceholder.classList.add('hidden');
        } else {
            els.folderCoverPreview.classList.add('hidden');
            els.folderCoverPlaceholder.classList.remove('hidden');
        }
    }

    window.openPrivatePublishModal = (fileName, context = {}) => {
        state.privatePublishFileIds = context.fileIds || [];
        els.privatePublishFileName.textContent = fileName || '未命名文件.md';
        els.privateConfirmCheckbox.checked = false;
        togglePrivateConfirmButton();
        els.privatePublishModal.classList.remove('hidden');
    };

    window.closePrivatePublishModal = () => {
        state.privatePublishFileIds = [];
        els.privatePublishModal.classList.add('hidden');
    };

    window.togglePrivateConfirmButton = () => {
        const enabled = els.privateConfirmCheckbox.checked;
        els.privateConfirmBtn.disabled = !enabled;
        els.privateConfirmBtn.classList.toggle('opacity-50', !enabled);
        els.privateConfirmBtn.classList.toggle('cursor-not-allowed', !enabled);
        els.privateConfirmBtn.classList.toggle('hover:bg-accent-red/80', enabled);
        els.privateConfirmBtn.classList.toggle('shadow-lg', enabled);
        els.privateConfirmBtn.classList.toggle('shadow-accent-red/20', enabled);
    };

    window.confirmPrivatePublish = () => {
        if (!els.privateConfirmCheckbox.checked) return;
        window.closePrivatePublishModal();
        showNotification(state.payload.notifications.privatePublishSuccess, 'success');
    };

    window.deletePlatformArticle = (platform, account) => showNotification(`已模拟删除 ${platform} · ${account} 的平台文章`, 'info');
    window.syncToPlatform = (platform, account) => showNotification(`已模拟同步到 ${platform} · ${account}`, 'success');
    window.goToMessageCenter = (messageId) => showNotification(`已模拟跳转到消息中心：${messageId}`, 'info');
    window.runQuickAction = (label) => showNotification(`${state.payload.notifications.quickActionPrefix}${label}`, 'info');

    function updateSelectAllState() {
        const files = getVisibleFiles();
        els.selectAll.checked = files.length > 0 && files.every((file) => state.selectedFileIds.has(file.id));
    }

    function updateBatchButtonState() {
        els.batchPublishButton?.classList.toggle('animate-pulse', state.selectedFileIds.size > 0);
    }

    function getCurrentNode() {
        return state.directoryMap.get(state.currentPath) || state.directoryMap.get('') || { childFolders: [], fileIds: [] };
    }

    function resolveFile(idOrName) {
        return state.payload.files.find((file) => file.id === idOrName || file.name === idOrName || file.name.replace(/\.md$/i, '') === idOrName) || null;
    }

    function resolveFolderMeta(path) {
        return state.folderIndex.get(path) || null;
    }

    function resolveTagName(tagId) {
        return state.payload.tagsPanel.tags.find((tag) => tag.id === tagId)?.name || '';
    }

    function renderSelectOptions(select, options) {
        if (!select) return;
        select.innerHTML = options.map((option) => {
            const value = option.id || option.value;
            return `<option value="${escapeAttr(value)}">${escapeHtml(option.label)}</option>`;
        }).join('');
        if (select === els.categoryFilter) select.value = state.categoryFilter;
        if (select === els.propertyFilter) select.value = state.propertyFilter;
        if (select === els.statusFilter) select.value = state.statusFilter;
    }

    function badge(label, tone) { return `<span class="px-2 py-0.5 rounded-full ${badgeToneClass(tone)} text-xs">${escapeHtml(label)}</span>`; }
    function badgeToneClass(tone) { return tone === 'green' ? 'bg-accent-green/20 text-accent-green' : tone === 'yellow' ? 'bg-accent-yellow/20 text-accent-yellow' : tone === 'cyan' ? 'bg-accent-cyan/20 text-accent-cyan' : tone === 'red' ? 'bg-accent-red/20 text-accent-red' : tone === 'orange' ? 'bg-accent-orange/20 text-accent-orange' : 'bg-accent-purple/20 text-accent-purple'; }
    function tagToneClass(tone) { return tone === 'default' ? 'bg-dark-600 text-gray-400' : `${badgeToneClass(tone)} border border-white/0`; }
    function statusPanelToneClass(tone) { return tone === 'green' ? 'bg-accent-green/20 text-accent-green' : tone === 'yellow' ? 'bg-accent-yellow/20 text-accent-yellow' : tone === 'red' ? 'bg-accent-red/20 text-accent-red' : 'bg-dark-700 text-gray-400'; }
    function statusTextToneClass(tone) { return tone === 'green' ? 'text-accent-green' : tone === 'yellow' ? 'text-accent-yellow' : tone === 'red' ? 'text-accent-red' : 'text-gray-400'; }
    function escapeHtml(value) { return String(value ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;'); }
    function escapeAttr(value) { return escapeHtml(value); }
    function statusDot(tone) { return `<span class="w-1.5 h-1.5 rounded-full ${tone === 'green' ? 'bg-accent-green' : tone === 'yellow' ? 'bg-accent-yellow' : tone === 'red' ? 'bg-accent-red' : 'bg-accent-cyan'}"></span>`; }
    function statusPanelIcon(tone) {
        if (tone === 'red') return closeIcon('w-4 h-4');
        if (tone === 'yellow') return clockIcon('w-4 h-4');
        return checkIcon('w-4 h-4');
    }
    function folderIcon(cls, type = 'folder') {
        if (type === 'draft') return `<svg class="${cls} w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"></path></svg>`;
        if (type === 'published') return `<svg class="${cls} w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>`;
        return `<svg class="${cls} w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"></path></svg>`;
    }
    function settingsIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path></svg>`; }    function fileIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path></svg>`; }
    function tagIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z"></path></svg>`; }
    function eyeIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"></path></svg>`; }
    function eyeOffIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l18 18"></path></svg>`; }
    function syncIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path></svg>`; }
    function uploadIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"></path></svg>`; }
    function editIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"></path></svg>`; }
    function deleteIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path></svg>`; }
    function copyIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"></path></svg>`; }
    function exportIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"></path></svg>`; }
    function checkIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path></svg>`; }
    function closeIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path></svg>`; }
    function clockIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>`; }

    function showNotification(message, type = 'info') {
        const tone = { success: 'bg-accent-green/20 text-accent-green border-accent-green/30', error: 'bg-accent-red/20 text-accent-red border-accent-red/30', warning: 'bg-accent-yellow/20 text-accent-yellow border-accent-yellow/30', info: 'bg-accent-cyan/20 text-accent-cyan border-accent-cyan/30' }[type] || 'bg-accent-cyan/20 text-accent-cyan border-accent-cyan/30';
        const node = document.createElement('div');
        node.className = `fixed top-4 right-4 px-4 py-3 rounded-xl border ${tone} backdrop-blur-md z-50 transform transition-all duration-300 translate-x-full opacity-0`;
        node.innerHTML = `<div class="flex items-center gap-2"><span class="text-sm font-medium">${escapeHtml(message)}</span></div>`;
        document.body.appendChild(node);
        requestAnimationFrame(() => node.classList.remove('translate-x-full', 'opacity-0'));
        setTimeout(() => { node.classList.add('translate-x-full', 'opacity-0'); setTimeout(() => node.remove(), 300); }, 2600);
    }
})();
