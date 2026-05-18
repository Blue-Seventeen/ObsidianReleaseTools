(() => {
    const ENDPOINT = '/api/resource-repository/page-data';
    const FS_ENDPOINT = '/api/fs';
    const state = {
        payload: null,
        directoryMap: new Map(),
        folderIndex: new Map(),
        currentPath: '',
        activeTagId: '',
        tagMatchingFiles: null, // 存储标签匹配的完整文件信息数组（全局搜索结果）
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
        // 文件监控相关状态
        monitorId: null,
        isMonitoring: false,
        lastEventId: null,
        pollInterval: null,
        repositoryPath: null,
        // 被动同步相关状态
        passiveSyncInterval: 15, // 默认 15 秒
        syncTimer: null,
    };

    const els = {};

    // Handle both cases: script loaded before DOM is ready and after
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', init);
    } else {
        // DOM is already ready, initialize immediately
        init();
    }

    async function init() {
        cacheElements();
        bindEvents();
        await loadStandardFieldsConfig();
        await loadData();
    }

    // 加载标准字段配置
    async function loadStandardFieldsConfig() {
        try {
            const response = await fetch('/api/publish/standard-fields');
            const result = await response.json();
            if (result.ok) {
                window.STANDARD_FIELDS_CONFIG = result.data;
            }
        } catch (error) {
            console.warn('[发布] 加载标准字段配置失败，使用默认配置:', error);
            // 使用默认配置
            window.STANDARD_FIELDS_CONFIG = {
                title: { key: 'title', label: '标题', type: 'text', required: true },
                cover: { key: 'cover', label: '封面图片', type: 'image' },
                digest: { key: 'digest', label: '摘要', type: 'textarea', rows: 3 },
                category: { key: 'category', label: '分类', type: 'select', dynamic: true },
                tags: { key: 'tags', label: '标签', type: 'tag-input', maxTags: 5 },
                comments: { key: 'comments', label: '开启评论', type: 'toggle', default: true },
                visibility: { key: 'visibility', label: '可见性', type: 'radio', options: [{ value: 'public', label: '公开' }, { value: 'private', label: '私密' }], default: 'public' },
                original_url: { key: 'original_url', label: '原文链接', type: 'text' }
            };
        }
    }

    function cacheElements() {
        const ids = [
            'resourceRepositoryHeader', 'currentRepositoryPath', 'assetRepositoryPath', 'breadcrumbContainer',
            'systemFolderCount', 'folderListContainer', 'pinnedFolderContainer', 'tagSearchInput', 'tagContainer', 'noTagResult',
            'fileSearchInput', 'categoryFilter', 'propertyFilter', 'statusFilter', 'fileListContainer',
            'selectAll', 'autoSyncBtn', 'autoSyncIcon', 'autoSyncText', 'autoSyncStatus', 'previewModal',
            'previewTitle', 'previewMeta', 'previewCreatedAt', 'previewUpdatedAt', 'previewStatus',
            'previewWordCount', 'previewResourceTagContainer', 'previewTagsContainer', 'platformStatusSection', 'platformStatusList',
            'publishHistoryList', 'previewQuickActions', 'previewContentContainer', 'folderSettingsModal',
            'folderSettingsName', 'folderCoverPreview', 'folderCoverPlaceholder', 'folderCoverInput',
            'folderPrefixContent', 'folderSuffixContent', 'applyToSubfolders', 'privatePublishModal',
            'privatePublishFileName', 'privateConfirmCheckbox', 'privateConfirmBtn',
            'btnEditFile', 'btnLocateFile', 'btnPublishFile', 'btnDeleteFile'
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
            // Esc 关闭模态框
            if (event.key === 'Escape') {
                window.closePreviewModal();
                window.closeFolderSettings();
                window.closePrivatePublishModal();
                window.closePublishPreviewModal?.();
                window.closeScheduledPublishModal?.();
            }
        });

        // 快速操作按钮事件绑定
        els.btnEditFile?.addEventListener('click', () => handleEditFile());
        els.btnLocateFile?.addEventListener('click', () => handleLocateFile());
        els.btnPublishFile?.addEventListener('click', () => handlePublishFile());
        els.btnDeleteFile?.addEventListener('click', () => handleDeleteFile());
    }

    async function loadData() {
        try {
            const response = await fetch(ENDPOINT, { headers: { Accept: 'application/json' } });
            if (!response.ok) throw new Error(`接口请求失败：${response.status}`);
            const json = stripComments(await response.json());
            // Handle both wrapped and direct response formats
            state.payload = json.data || json;

            // 初始化空的 directoryMap 和文件列表，始终使用真实文件系统
            state.directoryMap = new Map();
            state.directoryMap.set('', { childFolders: [], fileIds: [] });
            state.payload.files = []; // 初始化空文件列表

            // 加载资源仓库配置
            const config = await loadRepositoryConfig();

            // 加载标签统计
            await loadTagsStatistics();

            state.folderIndex = buildFolderIndex();
            state.currentPath = '';
            state.autoSyncEnabled = config?.repository?.auto_sync_enabled || false;
            hydrateStaticParts();
            renderDirectoryView();

            if (config?.repository) {
                const repoDir = config.repository.repository_directory;
                const defaultOpenDir = config.repository.default_open_directory;
                const assetDir = config.repository.asset_directory;

                // 设置仓库路径
                if (repoDir) {
                    state.repositoryPath = repoDir;
                }

                // 读取被动同步间隔配置
                if (config.repository.passive_sync_interval_seconds) {
                    state.passiveSyncInterval = config.repository.passive_sync_interval_seconds;
                }

                // 页面加载时，同步目录状态
                const syncPath = defaultOpenDir || repoDir;
                if (syncPath) {
                    state.currentPath = defaultOpenDir || '';
                    await syncDirectoryStatus();
                    renderDirectoryView();
                }

                // 检查是否需要自动启动监控
                if (config.repository.auto_sync_enabled && state.repositoryPath) {
                    state.autoSyncEnabled = true;
                    updateAutoSyncButton();
                    await startFileMonitoring();
                    startPassiveSync();
                }
            }
        } catch (error) {
            showNotification(error instanceof Error ? error.message : '资源仓库数据加载失败', 'error');
        }
    }

    // 加载标签统计
    async function loadTagsStatistics() {
        try {
            const response = await fetch('/api/articles/tags/stats');
            const result = await response.json();

            if (result.ok && result.data) {
                // 更新 tagsPanel.tags
                if (!state.payload) {
                    state.payload = {};
                }
                if (!state.payload.tagsPanel) {
                    state.payload.tagsPanel = {};
                }
                state.payload.tagsPanel.tags = result.data.tags || [];

                // 重新渲染标签
                renderTags();
            }
        } catch (error) {
            console.error('加载标签统计失败:', error);
            // 使用默认标签
            if (!state.payload.tagsPanel) {
                state.payload.tagsPanel = { tags: [] };
            }
        }
    }

    // 刷新标签统计（用于标签修改后更新计数）
    async function refreshTagStats() {
        await loadTagsStatistics();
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
        // 注意：不在这里更新仓库路径，因为 loadRepositoryConfig() 会用真实配置更新
        // 仓库路径显示由 loadRepositoryConfig() 和仓库切换逻辑负责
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
        const repoPath = state.repositoryPath || '';
        const currentPath = state.currentPath || '';

        // 构建面包屑：以仓库根目录为起点
        const crumbs = [];

        // 根节点：仓库根目录
        crumbs.push({ label: '根目录', path: repoPath });

        // 如果当前路径是仓库根目录的子目录，添加相对路径
        if (currentPath && repoPath && currentPath !== repoPath) {
            // 规范化路径进行比较
            const normalizedCurrent = currentPath.replace(/[\\\/]+$/, '').toLowerCase();
            const normalizedRepo = repoPath.replace(/[\\\/]+$/, '').toLowerCase();

            // 确保当前路径是仓库路径的子目录
            if (normalizedCurrent.startsWith(normalizedRepo) && normalizedCurrent.length > normalizedRepo.length) {
                // 获取相对路径部分
                const separator = currentPath.includes('\\') ? '\\' : '/';
                const relativePath = currentPath.slice(repoPath.replace(/[\\\/]+$/, '').length);
                // 分割相对路径为各个部分
                const parts = relativePath.split(separator).filter(p => p);
                // 构建每个面包屑项
                let accumulatedPath = repoPath.replace(/[\\\/]+$/, '');
                parts.forEach((part, index) => {
                    accumulatedPath += separator + parts[index];
                    crumbs.push({ label: part, path: accumulatedPath });
                });
            }
        }

        // 如果只有一个根目录，简单渲染
        if (crumbs.length === 1) {
            els.breadcrumbContainer.innerHTML = `<button class="breadcrumb-item flex items-center gap-1 text-white" onclick="navigateDirectory('${escapeAttr(crumbs[0].path)}')"><svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"></path></svg>根目录</button>`;
            return;
        }

        // 多级目录：固定根目录 + 可滚动路径区域
        const rootItem = crumbs[0];
        const subItems = crumbs.slice(1);

        // 根目录部分（固定）- 包含分隔符箭头
        const rootHtml = `<button class="breadcrumb-item flex items-center gap-1 text-gray-400 hover:text-accent-purple flex-shrink-0" onclick="navigateDirectory('${escapeAttr(rootItem.path)}')"><svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"></path></svg>根目录</button><svg class="w-4 h-4 text-gray-600 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path></svg>`;

        // 子路径部分（可滚动，无滚动条）
        const subItemsHtml = subItems.map((item, index) => {
            const isLast = index === subItems.length - 1;
            const separatorHtml = index === 0 ? '' : `<svg class="w-4 h-4 text-gray-600 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path></svg>`;

            if (isLast) {
                return `${separatorHtml}<span class="text-white whitespace-nowrap">${escapeHtml(item.label)}</span>`;
            }
            return `${separatorHtml}<button class="breadcrumb-item flex items-center gap-1 text-gray-400 hover:text-accent-purple whitespace-nowrap" onclick="navigateDirectory('${escapeAttr(item.path)}')">${escapeHtml(item.label)}</button>`;
        }).join('');

        // 组装：根目录（含分隔符） + 可滚动区域（隐藏滚动条）
        els.breadcrumbContainer.innerHTML = `
            ${rootHtml}
            <div class="breadcrumb-scroll flex items-center overflow-x-hidden" style="cursor: default;">
                ${subItemsHtml}
            </div>
        `;

        // 添加鼠标滚轮横向滚动支持
        const scrollContainer = els.breadcrumbContainer.querySelector('.breadcrumb-scroll');
        if (scrollContainer) {
            scrollContainer.addEventListener('wheel', (e) => {
                if (e.deltaY !== 0) {
                    e.preventDefault();
                    scrollContainer.scrollLeft += e.deltaY;
                }
            }, { passive: false });

            // 自动滚动到最右侧（显示当前目录）
            requestAnimationFrame(() => {
                scrollContainer.scrollLeft = scrollContainer.scrollWidth;
            });
        }
    }

    function renderFolders() {
        const node = getCurrentNode();
        // 处理跨平台路径分隔符（Windows 使用 \，Unix 使用 /）
        const separator = state.currentPath.includes('\\') ? '\\' : '/';
        // 计算父路径：只有当当前路径不是仓库根路径时才计算
        let parentPath = '';
        const repoPath = state.repositoryPath || '';
        // 规范化路径比较（移除末尾分隔符，Windows 路径转小写）
        const normalizedCurrent = state.currentPath.replace(/[\\\/]+$/, '').toLowerCase();
        const normalizedRepo = repoPath.replace(/[\\\/]+$/, '').toLowerCase();

        // 只有当前路径比仓库根路径更深时，才允许返回上级
        // 条件：1. 有当前路径 2. 当前路径不等于仓库根路径 3. 当前路径以仓库根路径开头（确保在仓库内）
        if (state.currentPath && normalizedCurrent !== normalizedRepo && normalizedCurrent.startsWith(normalizedRepo)) {
            parentPath = state.currentPath.split(separator).slice(0, -1).join(separator) || repoPath;
            // 确保父路径不会超出仓库根路径（小写比较）
            const normalizedParent = parentPath.replace(/[\\\/]+$/, '').toLowerCase();
            if (normalizedParent.length < normalizedRepo.length || !normalizedParent.startsWith(normalizedRepo)) {
                parentPath = repoPath;
            }
        }
        // 是否显示返回上级按钮：有有效的父路径且不在虚拟文件夹中且不在仓库根目录
        const showParentButton = parentPath !== '' && normalizedCurrent !== normalizedRepo && !state.currentPath.startsWith('__');
        const rows = [];

        // 只有父路径有效时才显示返回上级按钮
        if (showParentButton) {
            rows.push(`<div class="folder-item flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer group" onclick="navigateDirectory('${escapeAttr(parentPath)}')">${folderIcon('text-gray-300')}<span class="text-sm text-gray-200 font-medium flex-1">..</span><span class="text-xs text-gray-500">返回上级</span></div>`);
        }

        node.childFolders.forEach((folder) => {
            // 截断过长的文件夹名称（约30个字符）
            const displayName = folder.name.length > 30 ? folder.name.slice(0, 30) + '..' : folder.name;
            const title = folder.name.length > 30 ? folder.name : ''; // 鼠标悬停显示完整名称
            rows.push(`<div class="folder-item flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer group" onclick="navigateDirectory('${escapeAttr(folder.path)}')">${folderIcon(folder.tone === 'accent' ? 'text-accent-purple' : 'text-accent-yellow')}<span class="text-sm text-gray-300 flex-1 truncate"${title ? ` title="${escapeAttr(title)}"` : ''}>${escapeHtml(displayName)}</span><span class="text-xs text-gray-500">${folder.count}</span><button onclick="openFolderSettings('${escapeAttr(folder.path)}');event.stopPropagation()" class="folder-settings-btn p-1 rounded hover:bg-dark-600 text-gray-400 hover:text-accent-purple" title="文件夹设置">${settingsIcon('w-3.5 h-3.5')}</button></div>`);
        });

        els.systemFolderCount.textContent = String(node.childFolders.length);
        els.folderListContainer.innerHTML = rows.join('') || '<div class="text-xs text-gray-500 px-3 py-2">当前目录没有子文件夹</div>';
    }

    function renderPinnedFolders() {
        if (!els.pinnedFolderContainer) return;
        const items = state.payload.pinnedFolders?.items || [];
        els.pinnedFolderContainer.innerHTML = items.map((folder) => {
            const toneClass = folder.tone === 'accent' ? 'text-accent-purple' : folder.tone === 'success' ? 'text-accent-green' : folder.tone === 'red' ? 'text-accent-red' : 'text-accent-yellow';
            const bgClass = folder.tone === 'accent' ? 'bg-accent-purple/5 border border-accent-purple/20' : folder.tone === 'success' ? 'bg-accent-green/5 border border-accent-green/20' : folder.tone === 'red' ? 'bg-accent-red/5 border border-accent-red/20' : '';
            const textClass = folder.tone === 'accent' ? 'text-accent-purple font-medium' : folder.tone === 'success' ? 'text-accent-green font-medium' : folder.tone === 'red' ? 'text-accent-red font-medium' : 'text-gray-300';
            const countClass = folder.tone === 'accent' ? 'text-accent-purple/70' : folder.tone === 'success' ? 'text-accent-green/70' : folder.tone === 'red' ? 'text-accent-red/70' : 'text-gray-500';
            return `
            <div class="folder-item flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer group ${bgClass}"
                onclick="navigateDirectory('${escapeAttr(folder.path)}')">
                ${folderIcon(toneClass, folder.icon)}
                <span class="text-sm ${textClass} flex-1">${escapeHtml(folder.name)}</span>
                <span class="text-xs ${countClass}">${folder.count}</span>
            </div>
        `;
        }).join('');
    }

    function renderTags() {
        // 获取所有标签，按使用次数排序
        const allTags = state.payload.tagsPanel.tags || [];

        // 分离系统标签和用户标签
        const systemTags = allTags.filter(tag => tag.is_system);
        const userTags = allTags.filter(tag => !tag.is_system)
            .sort((a, b) => (b.count || 0) - (a.count || 0)); // 按使用次数降序

        // 搜索过滤
        const searchFilter = state.tagSearchTerm.toLowerCase();
        const filteredSystemTags = systemTags.filter(tag => tag.name.toLowerCase().includes(searchFilter));
        const filteredUserTags = userTags.filter(tag => tag.name.toLowerCase().includes(searchFilter));

        // 计算显示限制（约3行，每行约4个标签）
        const maxUserTags = 10;
        const showMore = filteredUserTags.length > maxUserTags;
        const displayUserTags = filteredUserTags.slice(0, maxUserTags);

        // 构建HTML：系统标签 + 用户标签
        let html = '';

        // 系统标签（常驻在前）
        filteredSystemTags.forEach(tag => {
            const active = tag.id === state.activeTagId ? ' active' : '';
            const countBadge = tag.count > 0 ? `<span class="tag-count">${tag.count}</span>` : '';
            html += `<span class="tag-card ${tagCardClass(tag.tone)}${active}" data-tag="${escapeAttr(tag.name)}" onclick="toggleTag('${escapeAttr(tag.id)}')">${escapeHtml(tag.name)}${countBadge}</span>`;
        });

        // 用户标签
        displayUserTags.forEach(tag => {
            const active = tag.id === state.activeTagId ? ' active' : '';
            const countBadge = tag.count > 0 ? `<span class="tag-count">${tag.count}</span>` : '';
            html += `<span class="tag-card ${tagCardClass(tag.tone)}${active}" data-tag="${escapeAttr(tag.name)}" onclick="toggleTag('${escapeAttr(tag.id)}')">${escapeHtml(tag.name)}${countBadge}</span>`;
        });

        // 更多按钮
        if (showMore) {
            html += '<span class="tag-card default" data-tag="more" onclick="showMoreTags()"><span class="opacity-60">+</span> 更多</span>';
        }

        els.tagContainer.innerHTML = html;
        els.noTagResult?.classList.toggle('hidden', filteredSystemTags.length > 0 || filteredUserTags.length > 0);
    }

    // 显示更多标签（弹窗）
    window.showMoreTags = () => {
        const allTags = state.payload.tagsPanel.tags || [];
        const userTags = allTags.filter(tag => !tag.is_system)
            .sort((a, b) => (b.count || 0) - (a.count || 0));

        // 创建弹窗
        let tagsHtml = userTags.map(tag => {
            const active = tag.id === state.activeTagId ? ' active' : '';
            const countBadge = tag.count > 0 ? `<span class="tag-count">${tag.count}</span>` : '';
            return `<span class="tag-card ${tagCardClass(tag.tone)}${active}" onclick="selectTagFromModal('${escapeAttr(tag.id)}')">${escapeHtml(tag.name)}${countBadge}</span>`;
        }).join('');

        const modalHtml = `
            <div id="moreTagsModal" class="fixed inset-0 z-50 flex items-center justify-center">
                <div class="modal-overlay absolute inset-0 bg-black/60 backdrop-blur-sm" onclick="closeMoreTagsModal()"></div>
                <div class="relative bg-dark-800 border border-dark-600 rounded-2xl p-6 w-[480px] max-h-[70vh] shadow-2xl">
                    <div class="flex items-center justify-between mb-4">
                        <h3 class="text-lg font-semibold text-white">全部标签</h3>
                        <button onclick="closeMoreTagsModal()" class="p-1.5 rounded-lg hover:bg-dark-700 text-gray-400 hover:text-white transition-all">
                            <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path></svg>
                        </button>
                    </div>
                    <div class="flex flex-wrap gap-2 max-h-[50vh] overflow-y-auto custom-scrollbar">
                        ${tagsHtml}
                    </div>
                </div>
            </div>
        `;

        document.body.insertAdjacentHTML('beforeend', modalHtml);
    };

    // 从弹窗中选择标签
    window.selectTagFromModal = (tagId) => {
        closeMoreTagsModal();
        toggleTag(tagId);
    };

    window.closeMoreTagsModal = () => {
        const modal = document.getElementById('moreTagsModal');
        if (modal) modal.remove();
    };

    function renderFiles() {
        const files = getVisibleFiles();
        if (files.length === 0) {
            const emptyText = state.payload?.filesPanel?.emptyText || '当前目录下没有文件';
            els.fileListContainer.innerHTML = `<div class="p-6 rounded-xl border border-dashed border-dark-600 text-sm text-gray-500 text-center">${escapeHtml(emptyText)}</div>`;
            hydratePreview(null);
            return;
        }

        els.fileListContainer.innerHTML = files.map((file) => {
            const selected = file.id === state.activeFileId ? ' selected' : '';
            const checked = state.selectedFileIds.has(file.id) ? ' checked' : '';
            // 处理日期格式（支持 ISO 和空格分隔格式）
            const dateStr = file.updatedAt ? (file.updatedAt.split('T')[0] || file.updatedAt.split(' ')[0] || '-') : '-';
            // 显示完整文件名（保留后缀）
            const displayName = file.name || '未命名';
            // 获取文件扩展名用于图标渲染
            const fileExt = file.extension || (file.name ? '.' + file.name.split('.').pop() : '');
            // 用户自定义标签渲染（逗号分隔，带图标）
            const customTags = (file.tags || []).map(t => typeof t === 'string' ? t : t.name).join(', ');
            const customTagsHtml = customTags ? `<span>•</span><span class="flex items-center gap-1"><svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z"></path></svg>${escapeHtml(customTags)}</span>` : '';
            return `<div class="file-item${selected} flex items-center gap-3 p-3 rounded-xl border border-dark-600/50 cursor-pointer group" data-file-id="${escapeAttr(file.id)}" onclick="selectFileById('${escapeAttr(file.id)}')"><input type="checkbox" class="checkbox-custom file-checkbox"${checked} onchange="updateFileSelection('${escapeAttr(file.id)}', event)" onclick="event.stopPropagation()"><div class="w-10 h-10 rounded-lg bg-accent-purple/20 flex items-center justify-center text-accent-purple flex-shrink-0">${fileIcon('w-5 h-5', fileExt)}</div><div class="flex-1 min-w-0"><div class="flex items-center gap-2 mb-1 flex-wrap"><h4 class="text-sm font-medium text-white truncate">${escapeHtml(displayName)}</h4>${renderBadges(file)}</div><div class="flex items-center gap-3 text-xs text-gray-500"><span>${escapeHtml(dateStr)}</span><span>•</span><span>${escapeHtml(file.size)}</span>${customTagsHtml}</div></div><div class="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity"><button onclick="quickPublish('${escapeAttr(file.id)}', event)" class="p-2 rounded-lg hover:bg-dark-600 text-gray-400 hover:text-accent-green transition-all" title="发布">${uploadIcon('w-4 h-4')}</button><button onclick="openPreviewModal(event, '${escapeAttr(file.id)}')" class="p-2 rounded-lg hover:bg-dark-600 text-gray-400 hover:text-accent-cyan transition-all" title="预览">${eyeIcon('w-4 h-4')}</button><button onclick="editFileById('${escapeAttr(file.id)}', event)" class="p-2 rounded-lg hover:bg-dark-600 text-gray-400 hover:text-accent-purple transition-all" title="编辑">${editIcon('w-4 h-4')}</button><button onclick="deleteFileById('${escapeAttr(file.id)}', event)" class="p-2 rounded-lg hover:bg-dark-600 text-gray-400 hover:text-accent-pink transition-all" title="删除">${deleteIcon('w-4 h-4')}</button></div></div>`;
        }).join('');
    }

    function getVisibleFiles() {
        // 如果选中了标签且有全局匹配的文件列表，直接显示全局匹配的文件
        if (state.activeTagId && state.tagMatchingFiles && state.tagMatchingFiles.length > 0) {
            // 全局标签匹配：直接返回后端返回的完整文件信息
            return state.tagMatchingFiles;
        }

        // 正常情况：显示当前目录下的文件
        const files = state.payload?.files || [];
        const activeTag = state.payload.tagsPanel?.tags?.find((tag) => tag.id === state.activeTagId);

        return files.filter((file) => {
            // 搜索源：文件名、摘要、资源类型、状态、用户标签
            const searchSource = [
                file.name,
                file.summary || '',
                file.resourceLabel || '',
                file.statusLabel || '',
                ...(file.tags || []).map(t => typeof t === 'string' ? t : t.name)
            ].join(' ').toLowerCase();
            // 状态过滤：全部 | 已发布 | 未发布
            const statusOk = state.statusFilter === 'all' ||
                (state.statusFilter === 'published' && file.status === 'published') ||
                (state.statusFilter === 'unpublished' && file.status === 'unpublished');
            // 搜索过滤
            const searchOk = !state.fileSearchTerm || searchSource.includes(state.fileSearchTerm);

            return statusOk && searchOk;
        });
    }

    function renderBadges(file) {
        const badges = [];

        // 1. 状态标签（系统维护）：未发布 | 已发布
        if (file.statusLabel) {
            badges.push(badge(file.statusLabel, file.statusTone));
        }

        // 2. 扩展状态标签（跟在状态标签后面）：草稿箱 | 已删除
        if (file.extendedStatusLabel) {
            badges.push(badge(file.extendedStatusLabel, file.extendedStatusTone));
        }

        // 3. 资源标签：私密资源 | 本地资源 | 公开资源 | 付费资源
        if (file.resourceLabel) {
            badges.push(badge(file.resourceLabel, file.resourceTone));
        }

        // 4. 版本标签（已发布内容才有）：最新版 | 待同步
        if (file.status === 'published') {
            if (file.needsSync) {
                badges.push(badge('待同步', 'yellow'));
            } else if (file.isLatest) {
                badges.push(badge('最新版', 'cyan'));
            }
        }

        // 注意：用户自定义标签不再作为徽章显示，而是在文件列表第二行以逗号分隔形式展示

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
            // 重置资源标签
            if (els.previewResourceTagContainer) {
                els.previewResourceTagContainer.innerHTML = renderResourceTags(null);
            }
            els.previewTagsContainer.innerHTML = '<span class="tag-card default" onclick="addCustomTag()" style="opacity: 0.6;">+</span>';
            els.platformStatusSection.classList.add('hidden');
            els.platformStatusList.innerHTML = '';
            els.publishHistoryList.innerHTML = '';
            // 快速操作按钮保持不变，事件处理函数会检查是否选中了文件
            els.previewContentContainer.innerHTML = '<p class="text-gray-500">请选择一个文件以查看预览内容。</p>';
            return;
        }

        els.previewTitle.textContent = file.preview?.title || file.name || '未命名';
        els.previewMeta.textContent = `Markdown • ${file.size || '0 KB'}`;
        els.previewCreatedAt.textContent = file.updatedAt ? (file.updatedAt.split('T')[0] || file.updatedAt.split(' ')[0] || '-') : '-';
        els.previewUpdatedAt.textContent = file.preview?.lastUpdated || '-';
        els.previewStatus.innerHTML = `${statusDot(file.statusTone || 'cyan')}${escapeHtml(file.statusLabel || '未发布')}`;
        els.previewWordCount.textContent = `${(file.wordCount || 0).toLocaleString('zh-CN')} 字`;

        // 渲染资源标签（单选）
        if (els.previewResourceTagContainer) {
            els.previewResourceTagContainer.innerHTML = renderResourceTags(file.resourceType || 'local', file.paidPrice);
        }

        // 渲染用户自定义标签
        const fileTags = file.tags || [];
        els.previewTagsContainer.innerHTML = fileTags.map((tag, index) => {
            const tones = ['purple', 'cyan', 'pink', 'default'];
            const tagName = typeof tag === 'string' ? tag : tag.name;
            return `<span class="tag-card ${tagCardClass(tones[index % 4])}">${escapeHtml(tagName)}</span>`;
        }).join('') + '<span class="tag-card default" onclick="addCustomTag()" style="opacity: 0.6;">+</span>';

        els.platformStatusSection.classList.toggle('hidden', file.status !== 'published');
        els.platformStatusList.innerHTML = (file.platformTargets || []).map((item) => renderPlatformStatus(item)).join('');
        els.publishHistoryList.innerHTML = (file.history || []).map((item) => renderHistory(item)).join('');
        // 快速操作按钮已在模板中定义，此处不再动态生成
        // 内容预览由 loadFileContentPreview 函数单独加载
        els.previewContentContainer.innerHTML = '<p class="text-white font-medium">加载中...</p>';
    }

    // 渲染资源标签（单选）
    function renderResourceTags(selectedType, paidPrice = null) {
        const resourceTypes = [
            { key: 'private', label: '私密资源', tone: 'red' },
            { key: 'local', label: '本地资源', tone: 'cyan' },
            { key: 'public', label: '公开资源', tone: 'green' },
            { key: 'paid', label: '付费资源', tone: 'orange' },
        ];

        return resourceTypes.map(type => {
            const isSelected = type.key === selectedType;
            const activeClass = isSelected ? ' active' : '';
            // 付费资源显示金额
            const priceDisplay = type.key === 'paid' && paidPrice ? ` ¥${paidPrice}` : '';
            return `<span class="tag-card ${tagCardClass(type.tone)}${activeClass}" data-resource="${type.key}" onclick="selectResourceTag('${type.key}')">${type.label}${priceDisplay}</span>`;
        }).join('');
    }

    // 选择资源标签
    window.selectResourceTag = async (resourceType) => {
        // 如果选择付费资源，弹出金额输入框
        if (resourceType === 'paid') {
            showPaidPriceModal();
            return;
        }

        // 调用后端 API 更新资源类型
        const file = resolveFile(state.activeFileId);
        if (!file || !file.path) {
            showNotification('请先选择一个文件', 'warning');
            return;
        }

        try {
            const response = await fetch('/api/articles/metadata/resource-type', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    path: file.path,
                    resource_type: resourceType,
                }),
            });

            const result = await response.json();
            if (result.ok) {
                // 更新本地状态
                file.resourceType = resourceType;
                file.paidPrice = null;

                // 根据类型更新标签文本和颜色
                const resourceConfig = {
                    private: { label: '私密资源', tone: 'red' },
                    local: { label: '本地资源', tone: 'cyan' },
                    public: { label: '公开资源', tone: 'green' },
                    paid: { label: '付费资源', tone: 'orange' },
                };
                const config = resourceConfig[resourceType] || resourceConfig.local;
                file.resourceLabel = config.label;
                file.resourceTone = config.tone;

                // 更新资源标签显示
                if (els.previewResourceTagContainer) {
                    els.previewResourceTagContainer.innerHTML = renderResourceTags(resourceType, null);
                }
                // 更新文件列表中的标签显示
                renderFiles();
                showNotification(result.data?.message || `资源标签已更新为: ${config.label}`, 'success');
                // 刷新标签统计（系统标签数量可能变化）
                refreshTagStats();
            } else {
                showNotification(result.message || '更新资源类型失败', 'error');
            }
        } catch (error) {
            console.error('更新资源类型时出错:', error);
            showNotification('更新资源类型失败', 'error');
        }
    };

    // 显示付费金额输入弹窗
    function showPaidPriceModal() {
        const file = resolveFile(state.activeFileId);
        const currentPrice = file?.paidPrice || '';

        // 创建弹窗
        const modalHtml = `
            <div id="paidPriceModal" class="fixed inset-0 z-50 flex items-center justify-center">
                <div class="modal-overlay absolute inset-0 bg-black/60 backdrop-blur-sm" onclick="closePaidPriceModal()"></div>
                <div class="relative bg-dark-800 border border-dark-600 rounded-2xl p-6 w-[360px] shadow-2xl">
                    <h3 class="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                        <svg class="w-5 h-5 text-accent-orange" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                        </svg>
                        设置付费金额
                    </h3>
                    <div class="mb-4">
                        <label class="text-sm text-gray-400 mb-2 block">请输入资源价格（元）</label>
                        <div class="relative">
                            <span class="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500">¥</span>
                            <input type="number" id="paidPriceInput" value="${currentPrice}" min="0" step="0.01" placeholder="0.00"
                                class="w-full bg-dark-700 border border-dark-600 rounded-lg pl-8 pr-4 py-2.5 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-accent-orange/50 focus:ring-1 focus:ring-accent-orange/30">
                        </div>
                        <p class="text-xs text-gray-500 mt-2">设置后，该资源将标记为付费内容</p>
                    </div>
                    <div class="flex gap-3">
                        <button onclick="closePaidPriceModal()" class="flex-1 px-4 py-2 rounded-lg bg-dark-700 hover:bg-dark-600 text-gray-300 text-sm transition-all">取消</button>
                        <button onclick="confirmPaidPrice()" class="flex-1 px-4 py-2 rounded-lg bg-accent-orange hover:bg-accent-orange/80 text-white text-sm font-medium transition-all">确认</button>
                    </div>
                </div>
            </div>
        `;

        // 添加到页面
        document.body.insertAdjacentHTML('beforeend', modalHtml);
    }

    // 关闭付费金额弹窗
    window.closePaidPriceModal = () => {
        const modal = document.getElementById('paidPriceModal');
        if (modal) modal.remove();
    };

    // 确认付费金额
    window.confirmPaidPrice = async () => {
        const priceInput = document.getElementById('paidPriceInput');
        const price = parseFloat(priceInput?.value) || 0;

        if (price <= 0) {
            showNotification('请输入有效的金额', 'warning');
            return;
        }

        const file = resolveFile(state.activeFileId);
        if (!file || !file.path) {
            showNotification('请先选择一个文件', 'warning');
            closePaidPriceModal();
            return;
        }

        try {
            // 调用后端 API 更新资源类型
            const response = await fetch('/api/articles/metadata/resource-type', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    path: file.path,
                    resource_type: 'paid',
                    paid_price: price,
                }),
            });

            const result = await response.json();
            if (result.ok) {
                // 更新本地状态
                file.resourceType = 'paid';
                file.paidPrice = price;
                file.resourceLabel = `付费资源 ¥${price}`;
                file.resourceTone = 'orange';

                // 更新资源标签显示
                if (els.previewResourceTagContainer) {
                    els.previewResourceTagContainer.innerHTML = renderResourceTags('paid', price);
                }
                // 更新文件列表中的标签显示
                renderFiles();
                showNotification(result.data?.message || `已设置为付费资源: ¥${price}`, 'success');
                // 刷新标签统计（付费资源数量可能变化）
                refreshTagStats();
            } else {
                showNotification(result.message || '更新付费资源失败', 'error');
            }
        } catch (error) {
            console.error('更新付费资源时出错:', error);
            showNotification('更新付费资源失败', 'error');
        }

        closePaidPriceModal();
    };

    // 添加自定义标签
    window.addCustomTag = () => {
        const file = resolveFile(state.activeFileId);
        const existingTags = file?.tags || [];

        // 创建弹窗
        const modalHtml = `
            <div id="addTagModal" class="fixed inset-0 z-50 flex items-center justify-center">
                <div class="modal-overlay absolute inset-0 bg-black/60 backdrop-blur-sm" onclick="closeAddTagModal()"></div>
                <div class="relative bg-dark-800 border border-dark-600 rounded-2xl p-6 w-[400px] shadow-2xl">
                    <h3 class="text-lg font-semibold text-white mb-4 flex items-center gap-2">
                        <svg class="w-5 h-5 text-accent-purple" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z"></path>
                        </svg>
                        添加自定义标签
                    </h3>
                    <div class="mb-4">
                        <label class="text-sm text-gray-400 mb-2 block">标签名称</label>
                        <input type="text" id="newTagInput" placeholder="输入标签名称..."
                            class="w-full bg-dark-700 border border-dark-600 rounded-lg px-4 py-2.5 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-accent-purple/50 focus:ring-1 focus:ring-accent-purple/30">
                        ${existingTags.length > 0 ? `
                            <div class="mt-3">
                                <label class="text-xs text-gray-500 mb-2 block">已有标签</label>
                                <div class="flex flex-wrap gap-1.5">
                                    ${existingTags.map((tag, index) => `
                                        <span class="tag-card ${tagCardClass(['purple', 'cyan', 'pink', 'default'][index % 4])} flex items-center gap-1">
                                            ${escapeHtml(tag.name || tag)}
                                            <button onclick="removeCustomTag(${index})" class="hover:opacity-100 opacity-60 transition-opacity" style="margin-left: 2px;">×</button>
                                        </span>
                                    `).join('')}
                                </div>
                            </div>
                        ` : ''}
                    </div>
                    <div class="flex gap-3">
                        <button onclick="closeAddTagModal()" class="flex-1 px-4 py-2 rounded-lg bg-dark-700 hover:bg-dark-600 text-gray-300 text-sm transition-all">取消</button>
                        <button onclick="confirmAddTag()" class="flex-1 px-4 py-2 rounded-lg bg-accent-purple hover:bg-accent-purple/80 text-white text-sm font-medium transition-all">添加</button>
                    </div>
                </div>
            </div>
        `;

        document.body.insertAdjacentHTML('beforeend', modalHtml);

        // 聚焦输入框
        setTimeout(() => {
            const input = document.getElementById('newTagInput');
            if (input) input.focus();
        }, 100);
    };

    // 关闭添加标签弹窗
    window.closeAddTagModal = () => {
        const modal = document.getElementById('addTagModal');
        if (modal) modal.remove();
    };

    // 确认添加标签
    window.confirmAddTag = async () => {
        const input = document.getElementById('newTagInput');
        const tagName = input?.value?.trim();

        if (!tagName) {
            showNotification('请输入标签名称', 'warning');
            return;
        }

        const file = resolveFile(state.activeFileId);
        if (!file || !file.path) {
            showNotification('请先选择一个文件', 'warning');
            closeAddTagModal();
            return;
        }

        if (!file.tags) file.tags = [];

        // 检查是否已存在
        if (file.tags.some(t => (t.name || t) === tagName)) {
            showNotification('该标签已存在', 'warning');
            return;
        }

        try {
            // 调用后端 API 添加标签
            const response = await fetch('/api/articles/metadata/tags/add', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    path: file.path,
                    name: tagName,
                    tone: 'purple',
                }),
            });

            const result = await response.json();
            if (result.ok) {
                // 更新本地状态
                file.tags.push({ name: tagName, tone: 'purple' });

                // 更新预览中的标签显示
                const fileTags = file.tags || [];
                els.previewTagsContainer.innerHTML = fileTags.map((tag, index) => {
                    const tones = ['purple', 'cyan', 'pink', 'default'];
                    const tagName = typeof tag === 'string' ? tag : tag.name;
                    return `<span class="tag-card ${tagCardClass(tones[index % 4])}">${escapeHtml(tagName)}</span>`;
                }).join('') + '<span class="tag-card default" onclick="addCustomTag()" style="opacity: 0.6;">+</span>';

                // 更新文件列表中的标签显示
                renderFiles();
                showNotification(result.data?.message || `已添加标签: ${tagName}`, 'success');
                // 刷新标签统计
                refreshTagStats();
            } else {
                showNotification(result.message || '添加标签失败', 'error');
            }
        } catch (error) {
            console.error('添加标签时出错:', error);
            showNotification('添加标签失败', 'error');
        }

        closeAddTagModal();
    };

    // 移除自定义标签
    window.removeCustomTag = async (index) => {
        const file = resolveFile(state.activeFileId);
        if (!file || !file.tags || !file.tags[index] || !file.path) {
            return;
        }

        const removedTag = file.tags[index].name || file.tags[index];

        try {
            // 调用后端 API 移除标签
            const response = await fetch('/api/articles/metadata/tags/remove', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    path: file.path,
                    name: removedTag,
                }),
            });

            const result = await response.json();
            if (result.ok) {
                // 更新本地状态
                file.tags.splice(index, 1);

                // 更新预览中的标签显示
                const fileTags = file.tags || [];
                els.previewTagsContainer.innerHTML = fileTags.map((tag, idx) => {
                    const tones = ['purple', 'cyan', 'pink', 'default'];
                    const tagName = typeof tag === 'string' ? tag : tag.name;
                    return `<span class="tag-card ${tagCardClass(tones[idx % 4])}">${escapeHtml(tagName)}</span>`;
                }).join('') + '<span class="tag-card default" onclick="addCustomTag()" style="opacity: 0.6;">+</span>';

                renderFiles();
                showNotification(result.data?.message || `已移除标签: ${removedTag}`, 'info');
                // 刷新标签统计
                refreshTagStats();

                // 关闭并重新打开弹窗以更新显示
                closeAddTagModal();
                addCustomTag();
            } else {
                showNotification(result.message || '移除标签失败', 'error');
            }
        } catch (error) {
            console.error('移除标签时出错:', error);
            showNotification('移除标签失败', 'error');
        }
    };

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

    window.navigateDirectory = async (path) => {
        state.currentPath = path || '';
        state.selectedFileIds.clear();
        state.activeTagId = '';
        state.fileSearchTerm = '';
        if (els.fileSearchInput) els.fileSearchInput.value = '';
        renderDirectoryView();

        // 保存当前打开的路径（仅对非虚拟文件夹）
        if (path && !path.startsWith('__')) {
            saveRepositoryConfig({ repository: { default_open_directory: path } });
            // 用户进入文件夹时，同步该文件夹状态
            await syncDirectoryStatus();
            renderDirectoryView();
        }
    };

    window.toggleTag = async (tagId) => {
        console.log('[标签] 切换标签, tagId:', tagId, '当前 activeTagId:', state.activeTagId);

        // 如果点击已选中的标签，取消选中
        if (state.activeTagId === tagId) {
            state.activeTagId = '';
            state.tagMatchingFiles = null; // 清除标签匹配的文件列表
            renderTags();
            renderFiles();
            hydratePreview(resolveFile(state.activeFileId));
            return;
        }

        // 选中新标签
        state.activeTagId = tagId;

        // 获取标签信息
        const tag = state.payload.tagsPanel?.tags?.find(t => t.id === tagId);
        if (!tag) {
            console.warn('[标签] 未找到标签信息');
            renderTags();
            renderFiles();
            return;
        }

        // 从后端获取包含该标签的所有文件
        try {
            const params = new URLSearchParams({
                tag: tag.name,
                is_system: tag.is_system ? 'true' : 'false'
            });
            const response = await fetch(`/api/articles/tags/files?${params}`);
            const result = await response.json();

            if (result.ok && result.data) {
                // 调试：输出后端返回的文件信息
                console.log('[标签] 后端返回的文件列表:', result.data.files.slice(0, 3));
                console.log('[标签] 匹配的文件数:', result.data.files.length);

                // 存储完整的文件信息数组（后端已返回完整的文件对象）
                state.tagMatchingFiles = result.data.files;
            } else {
                state.tagMatchingFiles = null;
                console.warn('[标签] 获取文件列表失败:', result.message);
            }
        } catch (error) {
            console.error('[标签] 获取文件列表出错:', error);
            state.tagMatchingFiles = null;
        }

        renderTags();
        renderFiles();
        hydratePreview(resolveFile(state.activeFileId));
    };

    window.selectFileById = (fileId) => {
        console.log('[选择文件] fileId:', fileId);
        state.activeFileId = fileId;
        renderFiles();
        hydratePreview(resolveFile(fileId));
        // 从后端加载文件元数据
        loadFileMetadata(fileId);
        // 加载文件内容预览
        loadFileContentPreview(fileId);
    };

    // 从后端加载文件元数据
    async function loadFileMetadata(fileId) {
        const file = resolveFile(fileId);
        if (!file || !file.path) return;

        try {
            const response = await fetch(`/api/articles/metadata?path=${encodeURIComponent(file.path)}`);
            const result = await response.json();

            if (result.ok && result.data) {
                const metadata = result.data;

                if (metadata.exists) {
                    // 更新本地文件的元数据
                    file.resourceType = metadata.resource_type || 'local';
                    file.paidPrice = metadata.paid_price || null;
                    file.tags = (metadata.tags || []).map(t => ({
                        name: t.name,
                        tone: t.tone || 'purple'
                    }));

                    // 更新标签显示
                    const resourceConfig = {
                        private: { label: '私密资源', tone: 'red' },
                        local: { label: '本地资源', tone: 'cyan' },
                        public: { label: '公开资源', tone: 'green' },
                        paid: { label: '付费资源', tone: 'orange' },
                    };
                    const config = resourceConfig[file.resourceType] || resourceConfig.local;
                    file.resourceLabel = config.label;
                    file.resourceTone = config.tone;

                    // 更新预览区域
                    if (els.previewResourceTagContainer) {
                        els.previewResourceTagContainer.innerHTML = renderResourceTags(file.resourceType, file.paidPrice);
                    }

                    // 更新用户自定义标签显示
                    const fileTags = file.tags || [];
                    els.previewTagsContainer.innerHTML = fileTags.map((tag, index) => {
                        const tones = ['purple', 'cyan', 'pink', 'default'];
                        const tagName = typeof tag === 'string' ? tag : tag.name;
                        return `<span class="tag-card ${tagCardClass(tones[index % 4])}">${escapeHtml(tagName)}</span>`;
                    }).join('') + '<span class="tag-card default" onclick="addCustomTag()" style="opacity: 0.6;">+</span>';

                    // 更新文件列表
                    renderFiles();
                } else {
                    // 元数据不存在，使用默认值
                    file.resourceType = 'local';
                    file.paidPrice = null;
                    file.tags = [];
                    file.resourceLabel = '本地资源';
                    file.resourceTone = 'cyan';

                    // 更新预览区域为默认值
                    if (els.previewResourceTagContainer) {
                        els.previewResourceTagContainer.innerHTML = renderResourceTags('local', null);
                    }
                    els.previewTagsContainer.innerHTML = '<span class="tag-card default" onclick="addCustomTag()" style="opacity: 0.6;">+</span>';
                }
            }
        } catch (error) {
            console.error('加载文件元数据时出错:', error);
        }
    }

    // 加载文件内容预览
    async function loadFileContentPreview(fileId) {
        console.log('[预览] 开始加载, fileId:', fileId);

        // 检查元素是否存在
        if (!els.previewContentContainer) {
            console.error('[预览] previewContentContainer 元素未找到!');
            return;
        }

        const file = resolveFile(fileId);
        console.log('[预览] 解析到的文件对象:', file);

        if (!file) {
            console.warn('[预览] 未找到文件对象');
            els.previewContentContainer.innerHTML = '<p class="text-gray-500">未找到文件</p>';
            return;
        }

        // 使用 full_path 或 path
        const filePath = file.full_path || file.path;
        console.log('[预览] 文件路径:', filePath);

        if (!filePath) {
            console.warn('[预览] 文件路径为空, file对象:', file);
            els.previewContentContainer.innerHTML = '<p class="text-gray-500">文件路径无效</p>';
            return;
        }

        // 先显示加载状态
        els.previewContentContainer.innerHTML = '<p class="text-white font-medium">加载中...</p>';

        try {
            const url = `${FS_ENDPOINT}/file/preview?path=${encodeURIComponent(filePath)}&max_lines=50&max_chars=3000`;
            console.log('[预览] 请求 URL:', url);

            const response = await fetch(url);
            console.log('[预览] 响应状态:', response.status);

            const result = await response.json();
            console.log('[预览] 响应结果:', result);

            if (result.ok && result.data) {
                const data = result.data;

                if (data.preview_type === 'unsupported') {
                    els.previewContentContainer.innerHTML = `
                        <div class="flex flex-col items-center justify-center py-4 text-gray-500">
                            <svg class="w-8 h-8 mb-2 opacity-50" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                            </svg>
                            <p class="text-xs">${escapeHtml(data.message || '该文件类型不支持内容预览')}</p>
                        </div>
                    `;
                    return;
                }

                // 处理内容
                const content = data.content || '';
                const lines = content.split('\n');

                // 构建预览 HTML
                let html = '';
                const maxDisplayLines = 50;

                lines.slice(0, maxDisplayLines).forEach((line, index) => {
                    const isFirstLine = index === 0;
                    const isMarkdownTitle = data.file_type === 'markdown' && line.startsWith('#');

                    // 根据文件类型添加语法高亮类
                    let lineClass = 'break-all whitespace-pre-wrap';
                    if (isFirstLine) {
                        lineClass += ' text-white font-medium';
                    } else if (isMarkdownTitle) {
                        lineClass += ' text-accent-cyan font-medium';
                    }

                    // 转义 HTML，空行显示 &nbsp;
                    const escapedLine = escapeHtml(line) || '&nbsp;';
                    html += `<p class="${lineClass} mb-0.5">${escapedLine}</p>`;
                });

                // 如果内容被截断，显示提示
                if (data.preview_type === 'partial') {
                    html += `
                        <div class="mt-2 pt-2 border-t border-dark-600/50 text-center">
                            <span class="text-xs text-gray-500">
                                内容已截断 · 共 ${data.total_lines} 行 · ${data.total_chars} 字符
                            </span>
                        </div>
                    `;
                }

                els.previewContentContainer.innerHTML = html;
            } else {
                els.previewContentContainer.innerHTML = `<p class="text-gray-500">${escapeHtml(result.message || '无法加载预览内容')}</p>`;
            }
        } catch (error) {
            console.error('加载文件预览时出错:', error);
            els.previewContentContainer.innerHTML = '<p class="text-accent-red">加载预览失败</p>';
        }
    }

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

    window.syncRepository = async () => {
        showNotification(state.payload.notifications.syncSuccess, 'success');
        // 手动同步时刷新文件列表
        await syncDirectoryStatus();
    };

    // 仓库路径变更回调（由全局 selectRepositoryPath 调用）
    window.onRepositoryPathChanged = async (newPath) => {
        state.repositoryPath = newPath;
        state.currentPath = ''; // 重置当前路径到根目录

        // 如果监控已启动，重新监控新路径
        if (state.isMonitoring) {
            await stopFileMonitoring();
            await startFileMonitoring();
        }

        // 立即同步新目录
        await syncDirectoryStatus();
        renderDirectoryView();

        showNotification(`仓库已切换到: ${newPath}`, 'success');
    };

    window.toggleAutoSync = async () => {
        state.autoSyncEnabled = !state.autoSyncEnabled;
        updateAutoSyncButton();

        // 保存配置
        await saveRepositoryConfig({ repository: { auto_sync_enabled: state.autoSyncEnabled } });

        if (state.autoSyncEnabled) {
            showNotification(state.payload.notifications.autoSyncOn, 'success');
            // 启动文件监控
            await startFileMonitoring();
            // 启动被动同步，1 秒 1 次
            startPassiveSync(1);
        } else {
            showNotification(state.payload.notifications.autoSyncOff, 'info');
            // 停止文件监控
            await stopFileMonitoring();
            // 完全停止被动同步
            stopPassiveSync();
        }
    };

    // ========== 被动同步功能 ==========

    // 启动被动同步
    function startPassiveSync(intervalSeconds) {
        if (state.syncTimer) return; // 已经在运行

        const interval = intervalSeconds || state.passiveSyncInterval;
        state.syncTimer = setInterval(syncDirectoryStatus, interval * 1000);
        console.log(`被动同步已启动，间隔: ${interval} 秒`);
    }

    // 停止被动同步
    function stopPassiveSync() {
        if (state.syncTimer) {
            clearInterval(state.syncTimer);
            state.syncTimer = null;
            console.log('被动同步已停止');
        }
    }

    // 同步目录状态（从后端获取最新数据）
    async function syncDirectoryStatus() {
        const path = state.currentPath || state.repositoryPath;
        if (!path) return;

        try {
            const response = await fetch(`${FS_ENDPOINT}/directory/status?path=${encodeURIComponent(path)}&include_files=true&include_tree=false`);
            const result = await response.json();

            if (result.ok && result.data) {
                // 更新文件夹列表
                updateFolderList(result.data.folders);
                // 更新文件列表
                updateFileList(result.data.files);
            }
        } catch (error) {
            console.error('同步目录状态时出错:', error);
        }
    }

    // 更新文件夹列表（增量更新，只在数据变化时才重新渲染）
    function updateFolderList(folders) {
        if (!state.payload) return;
        if (!folders) folders = []; // 处理 null/undefined

        // 构建新文件夹的路径签名（用于检测变化）
        const newFolderPaths = folders.map(f => f.full_path).sort().join('|');
        const currentNode = state.directoryMap.get(state.currentPath);
        const existingFolders = currentNode?.childFolders || [];
        const oldFolderPaths = existingFolders.map(f => f.path).sort().join('|');

        // 如果数据没有变化，跳过渲染
        if (newFolderPaths === oldFolderPaths) {
            return;
        }

        // 更新 directoryMap
        const updatedNode = currentNode || { childFolders: [], fileIds: [] };
        updatedNode.childFolders = folders.map(folder => ({
            path: folder.full_path,
            name: folder.name,
            count: folder.children_count || 0,
            tone: 'default',
        }));
        state.directoryMap.set(state.currentPath, updatedNode);

        // 更新 folderIndex
        folders.forEach(folder => {
            state.folderIndex.set(folder.full_path, {
                path: folder.full_path,
                name: folder.name,
                settingsKey: folder.full_path,
            });
        });

        // 数据有变化，才重新渲染
        renderFolders();
    }

    // 启动文件监控
    async function startFileMonitoring() {
        if (state.isMonitoring) return;

        try {
            // 获取仓库路径
            if (!state.repositoryPath) {
                console.warn('仓库路径未配置，无法启动监控');
                return;
            }

            // 调用后端 API 启动监控
            const response = await fetch(`${FS_ENDPOINT}/monitor/start`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    path: state.repositoryPath,
                    recursive: true,
                }),
            });

            const result = await response.json();
            if (result.ok && result.data) {
                state.monitorId = result.data.monitor_id;
                state.isMonitoring = true;
                console.log('文件监控已启动:', state.monitorId);

                // 启动事件轮询
                startEventPolling();
            } else {
                console.error('启动监控失败:', result.message || result.error);
            }
        } catch (error) {
            console.error('启动文件监控时出错:', error);
        }
    }

    // 停止文件监控
    async function stopFileMonitoring() {
        if (!state.isMonitoring || !state.monitorId) return;

        try {
            // 停止事件轮询
            stopEventPolling();

            // 调用后端 API 停止监控
            const response = await fetch(`${FS_ENDPOINT}/monitor/stop`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ monitor_id: state.monitorId }),
            });

            const result = await response.json();
            if (result.ok) {
                console.log('文件监控已停止:', state.monitorId);
            }

            state.monitorId = null;
            state.isMonitoring = false;
        } catch (error) {
            console.error('停止文件监控时出错:', error);
        }
    }

    // 启动事件轮询
    function startEventPolling() {
        if (state.pollInterval) return;

        state.pollInterval = setInterval(pollFileEvents, 2000); // 每2秒轮询一次
        console.log('事件轮询已启动');
    }

    // 停止事件轮询
    function stopEventPolling() {
        if (state.pollInterval) {
            clearInterval(state.pollInterval);
            state.pollInterval = null;
            console.log('事件轮询已停止');
        }
    }

    // 轮询文件事件
    async function pollFileEvents() {
        if (!state.isMonitoring) return;

        try {
            const response = await fetch(`${FS_ENDPOINT}/events/poll`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    last_event_id: state.lastEventId,
                    path_prefix: state.currentPath,
                    limit: 50,
                }),
            });

            const result = await response.json();
            if (result.ok && result.data && result.data.events.length > 0) {
                // 处理事件
                for (const event of result.data.events) {
                    handleFileEvent(event);
                    state.lastEventId = event.event_id;
                }
            }
        } catch (error) {
            console.error('轮询文件事件时出错:', error);
        }
    }

    // 处理文件事件
    function handleFileEvent(event) {
        console.log('收到文件事件:', event.event_type, event.file_path);

        switch (event.event_type) {
            case 'created':
                // 如果文件在当前目录下，刷新文件列表
                if (isInCurrentPath(event.file_path)) {
                    refreshFileList();
                }
                break;

            case 'modified':
                // 如果文件在当前目录下，刷新文件列表
                if (isInCurrentPath(event.file_path)) {
                    refreshFileList();
                }
                break;

            case 'deleted':
                // 如果文件在当前目录下，从列表中移除
                if (isInCurrentPath(event.file_path)) {
                    removeFileFromView(event.file_path);
                }
                break;

            case 'moved':
                // 处理移动事件
                if (isInCurrentPath(event.src_path)) {
                    removeFileFromView(event.src_path);
                }
                if (isInCurrentPath(event.dest_path)) {
                    refreshFileList();
                }
                break;
        }
    }

    // 检查路径是否在当前浏览路径下
    function isInCurrentPath(filePath) {
        if (!state.currentPath) return true; // 根目录
        return filePath.startsWith(state.currentPath);
    }

    // 刷新文件列表
    async function refreshFileList() {
        try {
            const path = state.currentPath || state.repositoryPath;
            if (!path) return;

            const response = await fetch(`${FS_ENDPOINT}/directory/files?path=${encodeURIComponent(path)}`);
            const result = await response.json();

            if (result.ok && result.data) {
                // 更新文件列表
                updateFileList(result.data.files);
            }
        } catch (error) {
            console.error('刷新文件列表时出错:', error);
        }
    }

    // 更新文件列表（增量更新，只在数据变化时才重新渲染）
    function updateFileList(files) {
        if (!state.payload) return;
        if (!files) files = []; // 处理 null/undefined

        // 构建新文件的路径签名（用于检测变化）
        const newFilePaths = files.map(f => f.full_path || f.path).sort().join('|');
        const existingFiles = state.payload.files || [];
        const oldFilePaths = existingFiles.map(f => f.path).sort().join('|');

        // 如果数据没有变化，跳过渲染
        if (newFilePaths === oldFilePaths) {
            return;
        }

        // 转换文件格式以匹配前端预期
        // 使用后端返回的元数据，如果没有则使用默认值
        state.payload.files = files.map(file => ({
            id: file.full_path || file.path,
            name: file.name,
            path: file.full_path || file.path,
            full_path: file.full_path || file.path,
            size: formatFileSize(file.size || 0),
            extension: file.extension || '',
            updatedAt: file.modified_time || new Date().toISOString(),
            // 用户自定义标签（从后端获取）
            tags: file.tags || [],
            // 状态标签：未发布(默认) | 已发布
            status: 'unpublished',
            statusLabel: '未发布',
            statusTone: 'yellow',
            // 扩展状态标签：无 | 草稿箱 | 已删除
            extendedStatus: null,
            extendedStatusLabel: '',
            extendedStatusTone: '',
            // 资源标签：从后端获取，默认本地资源
            resourceType: file.resource_type || 'local',
            resourceLabel: file.resource_label || '本地资源',
            resourceTone: file.resource_tone || 'cyan',
            paidPrice: file.paid_price || null,
            // 版本标签（已发布才有）：最新版 | 待同步
            isLatest: false,
            needsSync: false,
            summary: '',
            preview: {
                title: file.name.replace(/\.[^/.]+$/, ''),
                lastUpdated: file.modified_time ? file.modified_time.split('T')[0] : '-',
                contentLines: ['加载中...'],
                quickActions: [
                    { id: 'edit', label: '编辑' },
                    { id: 'copy', label: '复制' },
                    { id: 'export', label: '导出' },
                    { id: 'publish', label: '发布' },
                ],
            },
            platformTargets: [],
            history: [],
        }));

        // 数据有变化，才重新渲染
        renderFiles();
    }

    // 从视图中移除文件
    function removeFileFromView(filePath) {
        if (!state.payload) return;

        const index = state.payload.files.findIndex(f => f.path === filePath);
        if (index >= 0) {
            state.payload.files.splice(index, 1);
            renderFiles();
        }
    }

    // 格式化文件大小
    function formatFileSize(bytes) {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
    }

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
        // 加载文件内容预览
        loadFileContentPreview(file.id);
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

    // 快速发布（从文件列表按钮调用）
    window.quickPublish = (fileId, event) => {
        event?.stopPropagation();
        const file = fileId ? resolveFile(fileId) : null;
        if (!file) {
            showNotification('文件不存在', 'error');
            return;
        }
        // 设置当前活动文件
        state.activeFileId = file.id;
        // 打开发布模态框
        openPublishModal();
    };

    // 编辑指定文件（供文件列表按钮调用）
    window.editFileById = async (fileId, event) => {
        event?.stopPropagation();
        const file = fileId ? resolveFile(fileId) : null;
        if (!file?.full_path) {
            showNotification('文件不存在', 'error');
            return;
        }
        await _doEditFile(file);
    };

    // 编辑当前预览的文件（供快速操作按钮调用）
    async function handleEditFile() {
        const file = state.activeFileId ? resolveFile(state.activeFileId) : null;
        if (!file?.full_path) {
            showNotification('请先选择一个文件', 'warning');
            return;
        }
        await _doEditFile(file);
    }

    // 实际执行编辑文件操作
    async function _doEditFile(file) {
        try {
            const response = await fetch('/api/fs/file/open', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ path: file.full_path })
            });
            const result = await response.json();
            if (result.ok) {
                const data = result.data;

                // 如果返回了 Obsidian URL，使用 Obsidian 打开
                if (data.method === 'obsidian' && data.obsidian_url) {
                    // 使用 iframe 或 window.location 打开 Obsidian URL
                    const iframe = document.createElement('iframe');
                    iframe.style.display = 'none';
                    iframe.src = data.obsidian_url;
                    document.body.appendChild(iframe);

                    // 3秒后移除 iframe
                    setTimeout(() => iframe.remove(), 3000);

                    showNotification(`已在 Obsidian 中打开: ${data.vault}`, 'success');
                } else {
                    showNotification(data.message || '已用系统编辑器打开文件', 'success');
                }
            } else {
                showNotification(result.message || '打开文件失败', 'error');
            }
        } catch (error) {
            showNotification('打开文件失败: ' + error.message, 'error');
        }
    }

    async function handleLocateFile() {
        const file = state.activeFileId ? resolveFile(state.activeFileId) : null;
        if (!file?.full_path) {
            showNotification('请先选择一个文件', 'warning');
            return;
        }
        try {
            const response = await fetch('/api/fs/file/locate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ path: file.full_path })
            });
            const result = await response.json();
            if (result.ok) {
                showNotification(result.data?.message || '已定位文件', 'success');
            } else {
                showNotification(result.message || '定位文件失败', 'error');
            }
        } catch (error) {
            showNotification('定位文件失败: ' + error.message, 'error');
        }
    }

    function handlePublishFile() {
        const file = state.activeFileId ? resolveFile(state.activeFileId) : null;
        if (!file) {
            showNotification('请先选择一个文件', 'warning');
            return;
        }
        // 打开发布模态框
        openPublishModal();
    }

    async function handleDeleteFile() {
        const file = state.activeFileId ? resolveFile(state.activeFileId) : null;
        if (!file?.full_path) {
            showNotification('请先选择一个文件', 'warning');
            return;
        }
        // 打开删除确认弹窗
        openDeleteFileModal(file);
    }

    // 打开删除文件确认弹窗
    function openDeleteFileModal(file) {
        const modal = document.getElementById('deleteFileModal');
        const fileNameEl = document.getElementById('deleteFileName');
        const filePathEl = document.getElementById('deleteFilePath');

        if (fileNameEl) fileNameEl.textContent = file.name || '未命名文件';
        if (filePathEl) filePathEl.textContent = file.full_path || '';

        modal?.classList.remove('hidden');
    }

    // 关闭删除文件确认弹窗
    window.closeDeleteFileModal = () => {
        const modal = document.getElementById('deleteFileModal');
        modal?.classList.add('hidden');
    };

    // 确认删除文件
    window.confirmDeleteFile = async () => {
        const file = state.activeFileId ? resolveFile(state.activeFileId) : null;
        if (!file?.full_path) {
            showNotification('文件不存在', 'error');
            closeDeleteFileModal();
            return;
        }

        const deleteBtn = document.getElementById('confirmDeleteBtn');
        if (deleteBtn) {
            deleteBtn.disabled = true;
            deleteBtn.innerHTML = `
                <svg class="w-4 h-4 animate-spin" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>
                </svg>
                删除中...
            `;
        }

        try {
            const response = await fetch('/api/fs/file/delete', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ path: file.full_path, use_trash: true })
            });
            const result = await response.json();

            if (result.ok) {
                showNotification(result.data?.message || '文件已移至回收站', 'success');
                closeDeleteFileModal();
                // 关闭预览模态框
                closePreviewModal();
                // 清除当前预览的文件
                state.activeFileId = '';
                // 刷新文件列表
                await syncDirectoryStatus();
                renderFiles();
                hydratePreview(null);
            } else {
                showNotification(result.message || result.error?.message || '删除文件失败', 'error');
            }
        } catch (error) {
            showNotification('删除文件失败: ' + error.message, 'error');
        } finally {
            // 恢复按钮状态
            if (deleteBtn) {
                deleteBtn.disabled = false;
                deleteBtn.innerHTML = `
                    <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
                    </svg>
                    确认删除
                `;
            }
        }
    };

    // 通过文件 ID 删除文件（供文件列表按钮调用）
    window.deleteFileById = (fileId, event) => {
        event?.stopPropagation();
        const file = resolveFile(fileId);
        if (!file) {
            showNotification('文件不存在', 'error');
            return;
        }
        // 设置当前活动文件并打开删除确认弹窗
        state.activeFileId = fileId;
        openDeleteFileModal(file);
    };

    // ============================================================
    // 发布功能
    // ============================================================

    // 发布状态
    const publishState = {
        plugins: [],
        selectedPluginId: null,
        selectedAccountId: null,
        selectedAccountIds: [], // 支持多选
        pluginConfig: null,
        isPublishing: false,
        isPreviewLoading: false,
    };

    // 打开发布模态框
    window.openPublishModal = async () => {
        const file = resolveFile(state.activeFileId);
        if (!file) {
            showNotification('请先选择要发布的文件', 'warning');
            return;
        }

        // 重置状态
        publishState.plugins = [];
        publishState.selectedPluginId = null;
        publishState.selectedAccountId = null;
        publishState.selectedAccountIds = [];
        publishState.pluginConfig = null;
        publishState.isPublishing = false;
        publishState.isPreviewLoading = false;

        // 显示模态框
        const modal = document.getElementById('publishModal');
        if (modal) {
            modal.classList.remove('hidden');
        }

        // 更新文件名显示
        const fileCountEl = document.getElementById('publishFileCount');
        if (fileCountEl) {
            fileCountEl.textContent = `准备发布「${file.name}」`;
        }

        // 显示加载状态
        document.getElementById('publishLoading')?.classList.remove('hidden');
        document.getElementById('publishNoPlugins')?.classList.add('hidden');
        document.getElementById('publishNoPlugins')?.classList.remove('flex');
        document.getElementById('publishPluginList')?.classList.add('hidden');

        // 加载插件列表
        await loadPublishPlugins();
    };

    // 关闭发布模态框
    window.closePublishModal = () => {
        const modal = document.getElementById('publishModal');
        if (modal) {
            modal.classList.add('hidden');
        }
        window.closePublishPreviewModal?.();
        window.closeScheduledPublishModal?.();
    };

    // 加载可用插件
    async function loadPublishPlugins() {
        try {
            const response = await fetch('/api/publish/plugins');
            const result = await response.json();

            if (result.ok) {
                publishState.plugins = result.data || [];

                if (publishState.plugins.length === 0) {
                    // 无可用插件
                    document.getElementById('publishLoading')?.classList.add('hidden');
                    document.getElementById('publishNoPlugins')?.classList.remove('hidden');
                    document.getElementById('publishNoPlugins')?.classList.add('flex');
                } else {
                    // 有插件，显示列表
                    document.getElementById('publishLoading')?.classList.add('hidden');
                    document.getElementById('publishPluginList')?.classList.remove('hidden');
                    renderPublishPluginTabs();
                }
            } else {
                console.error('[发布] 加载插件失败:', result.error);
                showNoPlugins();
            }
        } catch (error) {
            console.error('[发布] 加载插件异常:', error);
            showNoPlugins();
        }
    }

    // 显示无插件状态
    function showNoPlugins() {
        document.getElementById('publishLoading')?.classList.add('hidden');
        document.getElementById('publishNoPlugins')?.classList.remove('hidden');
        document.getElementById('publishNoPlugins')?.classList.add('flex');
    }

    // 渲染插件标签
    function renderPublishPluginTabs() {
        const container = document.getElementById('publish-plugins-container');
        if (!container) return;

        const iconMap = {
            'mp.weixin.qq.com': { tone: 'green', label: '微信公众号' },
            'zhihu': { tone: 'blue', label: '知乎' },
            'juejin': { tone: 'blue', label: '掘金' },
            'csdn': { tone: 'red', label: 'CSDN' },
            'blog.csdn.net': { tone: 'red', label: 'CSDN 博客' },
        };

        container.innerHTML = publishState.plugins.map((plugin, index) => {
            const platformInfo = iconMap[plugin.platform] || { tone: 'purple', label: plugin.name };
            const isActive = index === 0 && !publishState.selectedPluginId || publishState.selectedPluginId === plugin.id;

            if (isActive && !publishState.selectedPluginId) {
                publishState.selectedPluginId = plugin.id;
            }

            return `
                <button onclick="selectPublishPlugin('${plugin.id}')"
                    class="publish-plugin-tab flex items-center gap-2 px-4 py-2.5 rounded-xl text-sm font-medium transition-all whitespace-nowrap
                    ${isActive ? 'bg-accent-purple/20 text-accent-purple border border-accent-purple/30' : 'bg-dark-700 text-gray-400 hover:bg-dark-600 hover:text-white'}"
                    data-plugin-id="${plugin.id}">
                    <span class="w-2 h-2 rounded-full bg-accent-${platformInfo.tone}"></span>
                    ${platformInfo.label}
                </button>
            `;
        }).join('');

        // 渲染第一个插件的内容
        if (publishState.selectedPluginId) {
            loadPluginConfig(publishState.selectedPluginId);
        }
    }

    // 选择插件
    window.selectPublishPlugin = (pluginId) => {
        publishState.selectedPluginId = pluginId;

        // 更新标签样式
        document.querySelectorAll('.publish-plugin-tab').forEach(tab => {
            const isActive = tab.dataset.pluginId === pluginId;
            tab.classList.toggle('bg-accent-purple/20', isActive);
            tab.classList.toggle('text-accent-purple', isActive);
            tab.classList.toggle('border', isActive);
            tab.classList.toggle('border-accent-purple/30', isActive);
            tab.classList.toggle('bg-dark-700', !isActive);
            tab.classList.toggle('text-gray-400', !isActive);
        });

        // 加载插件配置
        loadPluginConfig(pluginId);
    };

    // 加载插件配置
    async function loadPluginConfig(pluginId) {
        const container = document.getElementById('publish-form-container');
        if (!container) return;

        // 首先加载账号列表
        container.innerHTML = '<div class="text-center py-8 text-gray-400">加载账号列表中...</div>';

        try {
            // 获取该插件的账号列表
            const accountsResponse = await fetch(`/api/publish/plugins/${encodeURIComponent(pluginId)}/accounts`);
            const accountsResult = await accountsResponse.json();

            if (!accountsResult.ok) {
                container.innerHTML = `<div class="text-center py-8 text-red-400">加载账号失败</div>`;
                return;
            }

            const accounts = accountsResult.data || [];

            if (accounts.length === 0) {
                // 无可用账号，提示用户添加
                container.innerHTML = `
                    <div class="text-center py-8">
                        <div class="w-16 h-16 rounded-full bg-dark-700 flex items-center justify-center mx-auto mb-4">
                            <svg class="w-8 h-8 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                                    d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z"></path>
                            </svg>
                        </div>
                        <h4 class="text-white font-medium mb-2">暂无可用账号</h4>
                        <p class="text-gray-400 text-sm mb-4">请先在账号管理中添加该平台的账号</p>
                        <button onclick="goToAccountManagement()" class="px-4 py-2 rounded-lg bg-accent-purple hover:bg-accent-purple/80 text-white text-sm font-medium transition-all">
                            前往添加账号
                        </button>
                    </div>
                `;
                return;
            }

            // 找到默认账号或第一个账号
            const defaultAccount = accounts.find(a => a.is_default) || accounts[0];
            publishState.selectedAccountId = defaultAccount.account_id;
            publishState.selectedAccountIds = [defaultAccount.account_id];

            // 只要接口返回了账号，就始终渲染账号选择区。
            // 这样单账号场景也能明确展示当前发布账号，且保持选中状态与提交流程一致。
            renderAccountSelection(pluginId, accounts, defaultAccount.account_id);

            // 加载配置（账号选择会显示在表单上方）
            await loadAndRenderPluginConfig(pluginId, true);
        } catch (error) {
            console.error('[发布] 加载账号列表失败:', error);
            container.innerHTML = `<div class="text-center py-8 text-red-400">加载账号列表失败</div>`;
        }
    }

    // 渲染账号选择界面
    function renderAccountSelection(pluginId, accounts, selectedAccountId) {
        // 保存账号选择数据
        publishState.accounts = accounts;
        publishState.selectedAccountIds = [selectedAccountId]; // 改为数组，支持多选

        // 获取每个账号名称的首字用于头像
        const getAvatarChar = (name) => {
            if (!name) return '?';
            return name.charAt(0).toUpperCase();
        };

        // 生成渐变颜色
        const gradients = [
            'from-accent-purple to-accent-cyan',
            'from-accent-cyan to-accent-green',
            'from-accent-green to-accent-yellow',
            'from-accent-yellow to-accent-orange',
            'from-accent-orange to-accent-pink',
            'from-accent-pink to-accent-purple'
        ];
        const getGradient = (index) => gradients[index % gradients.length];

        publishState.accountSelectionHtml = `
            <div id="account-selection-section" class="mb-4">
                <div class="flex items-center justify-between mb-3">
                    <h4 class="text-sm font-medium text-gray-300">选择发布账号</h4>
                    <div class="flex items-center gap-3">
                        <span id="selected-account-count" class="text-xs text-accent-purple font-medium">已选 1 个</span>
                        <button type="button" onclick="toggleSelectAllAccounts()" class="text-xs text-gray-400 hover:text-white transition-colors">
                            全选
                        </button>
                    </div>
                </div>

                <!-- 搜索框 -->
                <div class="relative mb-3">
                    <svg class="w-4 h-4 text-gray-500 absolute left-3 top-1/2 -translate-y-1/2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>
                    </svg>
                    <input type="text"
                        id="account-search-input"
                        placeholder="搜索账号名称或 ID..."
                        oninput="filterAccounts(this.value)"
                        class="w-full bg-dark-700/80 border border-dark-600 rounded-lg pl-9 pr-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none focus:border-accent-purple/50 focus:ring-1 focus:ring-accent-purple/30 transition-all">
                </div>

                <!-- 账号列表 -->
                <div id="account-list" class="space-y-2 max-h-[220px] overflow-y-auto pr-1 custom-scrollbar">
                    ${accounts.map((account, index) => `
                        <label class="account-item flex items-center gap-3 p-3 rounded-xl cursor-pointer transition-all
                            ${account.account_id === selectedAccountId
                                ? 'bg-accent-purple/10 border border-accent-purple/30'
                                : 'bg-dark-700/30 border border-transparent hover:bg-dark-700/50 hover:border-dark-600'}"
                            data-account-id="${account.account_id}"
                            data-account-search="${(account.display_name || '').toLowerCase()} ${(account.account_id || '').toLowerCase()}">

                            <!-- 自定义复选框 -->
                            <input type="checkbox"
                                name="selected_accounts"
                                value="${account.account_id}"
                                ${account.account_id === selectedAccountId ? 'checked' : ''}
                                onchange="toggleAccountSelection('${account.account_id}')"
                                class="checkbox-custom">

                            <!-- 渐变头像 -->
                            <div class="w-10 h-10 rounded-full bg-gradient-to-br ${getGradient(index)} flex items-center justify-center text-white font-bold text-sm flex-shrink-0 account-avatar">
                                ${getAvatarChar(account.display_name)}
                            </div>

                            <!-- 账号信息 -->
                            <div class="min-w-0 flex-1">
                                <div class="flex items-center gap-2">
                                    <span class="text-white font-medium truncate">${account.display_name || '未命名账号'}</span>
                                    ${account.is_default ? '<span class="px-1.5 py-0.5 rounded text-[10px] bg-accent-cyan/20 text-accent-cyan flex-shrink-0">默认</span>' : ''}
                                </div>
                                <div class="text-xs text-gray-500 font-mono truncate mt-0.5">${account.account_id}</div>
                            </div>

                            <!-- 状态指示器 -->
                            ${account.active ? `
                                <div class="flex items-center gap-1.5 flex-shrink-0">
                                    <span class="w-2 h-2 rounded-full bg-accent-green shadow-[0_0_6px_rgba(34,197,94,0.5)]"></span>
                                    <span class="text-xs text-accent-green/80">在线</span>
                                </div>
                            ` : `
                                <div class="flex items-center gap-1.5 flex-shrink-0">
                                    <span class="w-2 h-2 rounded-full bg-gray-500"></span>
                                    <span class="text-xs text-gray-500">离线</span>
                                </div>
                            `}
                        </label>
                    `).join('')}
                </div>

                <!-- 隐藏域存储选中的账号 -->
                <input type="hidden" id="selected-accounts-input" name="selected_accounts_json" value='${JSON.stringify([selectedAccountId])}'>
            </div>
        `;
    }

    // 切换单个账号选择
    window.toggleAccountSelection = (accountId) => {
        const index = publishState.selectedAccountIds.indexOf(accountId);
        if (index > -1) {
            publishState.selectedAccountIds.splice(index, 1);
        } else {
            publishState.selectedAccountIds.push(accountId);
        }

        updateAccountSelectionUI();
    };

    // 全选/取消全选
    window.toggleSelectAllAccounts = () => {
        const allIds = publishState.accounts.map(a => a.account_id);
        const allSelected = publishState.selectedAccountIds.length === allIds.length;

        if (allSelected) {
            publishState.selectedAccountIds = [];
        } else {
            publishState.selectedAccountIds = [...allIds];
        }

        // 更新复选框状态
        document.querySelectorAll('.account-item input[type="checkbox"]').forEach(checkbox => {
            checkbox.checked = !allSelected;
        });

        updateAccountSelectionUI();
    };

    // 搜索过滤账号
    window.filterAccounts = (searchTerm) => {
        const term = searchTerm.toLowerCase().trim();
        const items = document.querySelectorAll('.account-item');

        items.forEach(item => {
            const searchText = item.dataset.accountSearch || '';
            if (!term || searchText.includes(term)) {
                item.style.display = '';
            } else {
                item.style.display = 'none';
            }
        });
    };

    // 更新账号选择 UI
    function updateAccountSelectionUI() {
        // 更新计数显示
        const countEl = document.getElementById('selected-account-count');
        if (countEl) {
            countEl.textContent = `已选择 ${publishState.selectedAccountIds.length} 个`;
        }

        // 更新隐藏域
        const inputEl = document.getElementById('selected-accounts-input');
        if (inputEl) {
            inputEl.value = JSON.stringify(publishState.selectedAccountIds);
        }

        // 更新账号项样式
        document.querySelectorAll('.account-item').forEach(item => {
            const accountId = item.dataset.accountId;
            const isSelected = publishState.selectedAccountIds.includes(accountId);

            item.classList.toggle('bg-accent-purple/10', isSelected);
            item.classList.toggle('border-accent-purple/30', isSelected);
            item.classList.toggle('bg-dark-700/50', !isSelected);
            item.classList.toggle('border-transparent', !isSelected);
        });

        // 更新第一个选中账号作为主账号
        if (publishState.selectedAccountIds.length > 0) {
            publishState.selectedAccountId = publishState.selectedAccountIds[0];
        }
    }

    // 加载并渲染插件配置
    async function loadAndRenderPluginConfig(pluginId, withAccountSelection = false) {
        const container = document.getElementById('publish-form-container');
        if (!container) return;

        // 清空容器并显示加载状态（如果不是账号选择模式）
        if (!withAccountSelection) {
            container.innerHTML = '<div class="text-center py-8 text-gray-400">加载配置中...</div>';
        }

        try {
            const response = await fetch(`/api/publish/plugins/${encodeURIComponent(pluginId)}/config`);
            const result = await response.json();

            if (!result.ok) {
                container.innerHTML = `<div class="text-center py-8 text-red-400">加载配置失败: ${result.error?.message || '未知错误'}</div>`;
                return;
            }

            publishState.pluginConfig = result.data;

            // 使用 PublishTemplates 渲染表单
            if (typeof PublishTemplates !== 'undefined') {
                renderPublishForm(result.data, withAccountSelection);
            } else {
                container.innerHTML = '<div class="text-center py-8 text-red-400">模板模块未加载</div>';
            }
        } catch (error) {
            console.error('[发布] 加载插件配置失败:', error);
            container.innerHTML = `<div class="text-center py-8 text-red-400">加载配置失败</div>`;
        }
    }

    // 前往账号管理
    window.goToAccountManagement = () => {
        closePublishModal();
        if (window.electronAPI?.navigate) {
            window.electronAPI.navigate('/account-management');
        } else {
            window.location.href = '/account-management';
        }
    };

    // 渲染发布表单
    function renderPublishForm(config, withAccountSelection = false) {
        const container = document.getElementById('publish-form-container');
        if (!container) return;

        // 获取当前文件信息，用于填充默认值
        const file = resolveFile(state.activeFileId);
        const selectedAccount = (publishState.accounts || []).find(account => account.account_id === publishState.selectedAccountId)
            || (publishState.accounts || []).find(account => account.is_default)
            || null;
        const accountConfig = selectedAccount?.config || {};
        const defaultValues = {
            title: file?.preview?.title || file?.name?.replace(/\.[^/.]+$/, '') || '',
            // 封面图片可以从文件的 frontmatter 中获取（如果有的话）
            cover: file?.preview?.cover || ''
        };
        const extendedDefaultValues = {
            author: accountConfig.author_name || '',
            attachment_directory_path: accountConfig.attachment_directory_path || '',
            marktrans_style_id: String(
                accountConfig.marktrans_style_id
                ?? accountConfig.template_id
                ?? ''
            ),
        };

        let formHtml = '';

        // 如果有账号选择，先添加账号选择区域
        if (withAccountSelection && publishState.accountSelectionHtml) {
            formHtml += publishState.accountSelectionHtml;
        }

        formHtml += '<form id="publish-form" class="space-y-4">';

        // 标准字段
        if (config.standardFields && config.standardFields.length > 0) {
            // 先获取标准字段配置
            const standardConfig = window.STANDARD_FIELDS_CONFIG || {};

            formHtml += `
                <div class="space-y-4">
                    <h4 class="text-sm font-medium text-gray-300">基本信息</h4>
                    ${config.standardFields.map(key => {
                        const fieldConfig = standardConfig[key];
                        if (fieldConfig) {
                            // 使用文件默认值（标题、封面等）
                            const defaultValue = defaultValues[key];
                            return PublishTemplates.renderField(fieldConfig, defaultValue);
                        }
                        return '';
                    }).join('')}
                </div>
            `;
        }

        // 扩展字段
        if (config.extendedFields && config.extendedFields.length > 0) {
            formHtml += `
                <div class="border-t border-dark-600 pt-4 mt-4">
                    <h4 class="text-sm font-medium text-gray-300 mb-3">平台设置</h4>
                    ${PublishTemplates.renderFields(config.extendedFields, extendedDefaultValues)}
                </div>
            `;
        }

        // 平台扩展设置
        if (config.platformExtensions) {
            formHtml += PublishTemplates.renderPlatformExtensions(config.platformExtensions, {});
        }

        formHtml += '</form>';
        container.innerHTML = formHtml;

        // 如果有封面图片默认值，加载预览
        if (defaultValues.cover) {
            loadCoverPreview(defaultValues.cover);
        }

        // 加载动态选项
        loadDynamicOptions(config);
    }

    // 加载封面图片预览
    async function loadCoverPreview(coverPath) {
        if (!coverPath) return;

        // 检查是否是本地路径
        const isLocalPath = !coverPath.startsWith('http') && !coverPath.startsWith('data:');
        if (isLocalPath) {
            // 请求后端读取本地图片
            try {
                const response = await fetch(`/api/fs/file/image?path=${encodeURIComponent(coverPath)}`);
                const result = await response.json();
                if (result.ok) {
                    // 更新预览（保持本地路径作为值）
                    const preview = document.querySelector('[data-preview="cover"]');
                    if (preview) {
                        preview.innerHTML = `<img src="${result.data.data_url}" class="w-full h-full object-cover" alt="预览">`;
                    }
                    // 添加清除按钮
                    const buttonContainer = preview?.parentElement?.querySelector('.flex.gap-2');
                    if (buttonContainer && !buttonContainer.querySelector('[data-clear-btn]')) {
                        const clearBtn = document.createElement('button');
                        clearBtn.type = 'button';
                        clearBtn.setAttribute('data-clear-btn', 'true');
                        clearBtn.className = 'px-3 py-1.5 rounded-lg bg-dark-700 hover:bg-red-500/20 text-sm text-gray-300 hover:text-red-400 transition-colors';
                        clearBtn.textContent = '清除';
                        clearBtn.onclick = () => PublishTemplates.clearImage('cover');
                        buttonContainer.appendChild(clearBtn);
                    }
                }
            } catch (error) {
                console.warn('加载封面预览失败:', error);
            }
        }
    }

    // 加载动态选项
    async function loadDynamicOptions(config) {
        const fields = [...(config.extendedFields || [])];

        for (const field of fields) {
            if (field.dynamic && field.source) {
                try {
                    const response = await fetch(`/api/publish/plugins/${encodeURIComponent(publishState.selectedPluginId)}/options?field=${encodeURIComponent(field.key)}`);
                    const result = await response.json();

                    if (result.ok) {
                        field.options = result.data?.options || [];
                        field._loaded = true;

                        // 重新渲染该字段
                        const fieldContainer = document.querySelector(`[data-field-key="${field.key}"]`);
                        if (fieldContainer) {
                            const tempDiv = document.createElement('div');
                            tempDiv.innerHTML = PublishTemplates.renderField(field, null);
                            fieldContainer.replaceWith(tempDiv.firstElementChild);
                        }
                    }
                } catch (error) {
                    console.error('[发布] 加载动态选项失败:', field.key, error);
                }
            }
        }
    }

    // 跳转到插件管理
    window.goToPluginManagement = () => {
        closePublishModal();
        // 使用 Electron API 打开插件管理页面
        if (window.electronAPI?.navigate) {
            window.electronAPI.navigate('/plugins');
        } else {
            // 回退：使用浏览器导航
            window.location.href = '/plugins';
        }
    };

    function getPublishActionContext() {
        const file = resolveFile(state.activeFileId);
        if (!file) {
            showNotification('请先选择要发布的文件', 'warning');
            return null;
        }

        if (!file.full_path) {
            showNotification('当前文件缺少完整路径，无法发布', 'error');
            return null;
        }

        if (!publishState.selectedPluginId) {
            showNotification('请选择发布平台', 'warning');
            return null;
        }

        if (!publishState.selectedAccountIds || publishState.selectedAccountIds.length === 0) {
            showNotification('请至少选择一个发布账号', 'warning');
            return null;
        }

        const plugin = publishState.plugins.find(p => p.id === publishState.selectedPluginId) || null;
        const accountIds = [...publishState.selectedAccountIds];
        const accounts = (publishState.accounts || []).filter(account => accountIds.includes(account.account_id));
        return { file, plugin, accountIds, accounts };
    }

    function collectPublishFormData() {
        const form = document.getElementById('publish-form');
        if (!form) return {};

        if (!form.checkValidity()) {
            form.reportValidity();
            return null;
        }

        if (typeof PublishTemplates !== 'undefined' && typeof PublishTemplates.collectFormData === 'function') {
            return PublishTemplates.collectFormData(form);
        }

        const formData = {};
        new FormData(form).forEach((value, key) => {
            if (Object.prototype.hasOwnProperty.call(formData, key)) {
                formData[key] = Array.isArray(formData[key]) ? [...formData[key], value] : [formData[key], value];
            } else {
                formData[key] = value;
            }
        });
        return formData;
    }

    function setButtonBusy(button, isBusy, busyText) {
        if (!button) return;
        if (isBusy) {
            button.dataset.originalHtml = button.innerHTML;
            button.disabled = true;
            button.classList.add('opacity-75', 'cursor-not-allowed');
            button.innerHTML = `
                <div class="animate-spin w-4 h-4 border-2 border-current border-t-transparent rounded-full"></div>
                ${escapeHtml(busyText)}
            `;
        } else {
            button.disabled = false;
            button.classList.remove('opacity-75', 'cursor-not-allowed');
            if (button.dataset.originalHtml) {
                button.innerHTML = button.dataset.originalHtml;
                delete button.dataset.originalHtml;
            }
        }
    }

    function formatPreviewValue(value) {
        if (Array.isArray(value)) return value.filter(Boolean).join('、');
        if (value && typeof value === 'object') return JSON.stringify(value);
        if (typeof value === 'boolean') return value ? '是' : '否';
        return String(value ?? '');
    }

    function normalizePreviewTags(value) {
        if (Array.isArray(value)) return value.filter(Boolean);
        if (typeof value === 'string') {
            return value.split(/[,，\s]+/).map(item => item.trim()).filter(Boolean);
        }
        return [];
    }

    function renderPreviewContent(content) {
        const lines = String(content || '').split('\n');
        if (!content) {
            return '<p class="text-gray-500">暂无可预览的正文内容。</p>';
        }

        return lines.map((line) => {
            const trimmed = line.trim();
            if (!trimmed) return '<div class="h-3"></div>';
            if (/^#{1,6}\s+/.test(trimmed)) {
                const level = Math.min((trimmed.match(/^#+/)?.[0].length || 2) + 1, 4);
                const text = trimmed.replace(/^#{1,6}\s+/, '');
                return `<h${level} class="text-slate-950 font-semibold mt-4 mb-2">${escapeHtml(text)}</h${level}>`;
            }
            if (/^[-*]\s+/.test(trimmed)) {
                return `<div class="flex gap-2 text-slate-700 leading-7"><span class="text-emerald-600">•</span><span>${escapeHtml(trimmed.replace(/^[-*]\s+/, ''))}</span></div>`;
            }
            if (/^>\s?/.test(trimmed)) {
                return `<blockquote class="border-l-2 border-emerald-300 pl-3 text-slate-600 italic my-2">${escapeHtml(trimmed.replace(/^>\s?/, ''))}</blockquote>`;
            }
            return `<p class="text-slate-700 leading-7">${escapeHtml(line)}</p>`;
        }).join('');
    }

    function renderPublishPreviewDocument(context, formData, previewData) {
        const { file, plugin, accountIds, accounts } = context;
        const title = formData.title || file.preview?.title || file.name?.replace(/\.[^/.]+$/, '') || file.name || '未命名文章';
        const digest = formData.digest || formData.summary || formData.description || '';
        const cover = formData.cover || formData.cover_url || formData.coverPath || '';
        const tags = normalizePreviewTags(formData.tags || formData.tag || formData.keywords);
        const accountNames = accounts.length > 0
            ? accounts.map(account => account.display_name || account.account_id)
            : accountIds;
        const excludedKeys = new Set(['title', 'digest', 'summary', 'description', 'cover', 'cover_url', 'coverPath', 'tags', 'tag', 'keywords', 'selected_accounts_json']);
        const extraFields = Object.entries(formData)
            .filter(([key, value]) => !excludedKeys.has(key) && formatPreviewValue(value))
            .slice(0, 10);
        const content = previewData?.content || '';
        const previewBadge = previewData?.preview_type === 'partial'
            ? '<span class="px-2 py-1 rounded-full bg-accent-yellow/20 text-accent-yellow text-xs">已截断预览</span>'
            : '<span class="px-2 py-1 rounded-full bg-accent-green/20 text-accent-green text-xs">完整预览</span>';

        return `
            <div class="grid gap-5 lg:grid-cols-[280px_1fr]">
                <aside class="space-y-4">
                    <div class="rounded-2xl bg-dark-700/60 border border-dark-600 p-4">
                        <div class="text-xs text-gray-500 mb-2">发布目标</div>
                        <div class="text-white font-semibold">${escapeHtml(plugin?.name || publishState.selectedPluginId)}</div>
                        <div class="text-sm text-gray-400 mt-2">${escapeHtml(accountNames.join('、'))}</div>
                    </div>
                    <div class="rounded-2xl bg-dark-700/60 border border-dark-600 p-4">
                        <div class="text-xs text-gray-500 mb-2">源文件</div>
                        <div class="text-white text-sm font-medium break-all">${escapeHtml(file.name || '')}</div>
                        <div class="text-xs text-gray-500 mt-2 break-all">${escapeHtml(file.full_path || file.path || '')}</div>
                    </div>
                    ${extraFields.length ? `
                        <div class="rounded-2xl bg-dark-700/60 border border-dark-600 p-4">
                            <div class="text-xs text-gray-500 mb-3">平台参数</div>
                            <div class="space-y-2">
                                ${extraFields.map(([key, value]) => `
                                    <div>
                                        <div class="text-xs text-gray-500">${escapeHtml(key)}</div>
                                        <div class="text-sm text-gray-300 break-all">${escapeHtml(formatPreviewValue(value))}</div>
                                    </div>
                                `).join('')}
                            </div>
                        </div>
                    ` : ''}
                </aside>
                <article class="rounded-2xl bg-white text-slate-900 shadow-xl overflow-hidden">
                    ${cover ? `<div class="h-48 bg-slate-200 overflow-hidden"><img src="${escapeAttr(cover)}" alt="cover" class="w-full h-full object-cover"></div>` : ''}
                    <div class="p-6">
                        <div class="flex items-center gap-2 mb-4">${previewBadge}</div>
                        <h1 class="text-3xl font-bold leading-tight text-slate-950">${escapeHtml(title)}</h1>
                        ${digest ? `<p class="mt-3 text-slate-600 leading-7">${escapeHtml(digest)}</p>` : ''}
                        ${tags.length ? `
                            <div class="flex flex-wrap gap-2 mt-4">
                                ${tags.map(tag => `<span class="px-2.5 py-1 rounded-full bg-slate-100 text-slate-600 text-xs">#${escapeHtml(tag)}</span>`).join('')}
                            </div>
                        ` : ''}
                        <div class="mt-6 pt-6 border-t border-slate-200 publish-preview-content">
                            ${renderPreviewContent(content)}
                        </div>
                    </div>
                </article>
            </div>
        `;
    }

    window.openPublishPreview = async () => {
        if (publishState.isPreviewLoading) return;

        const context = getPublishActionContext();
        if (!context) return;

        const formData = collectPublishFormData();
        if (!formData) return;

        const modal = document.getElementById('publishPreviewModal');
        const body = document.getElementById('publishPreviewBody');
        if (!modal || !body) {
            showNotification('发布预览弹窗未初始化', 'error');
            return;
        }

        publishState.isPreviewLoading = true;
        publishState.previewReturnFocus = document.activeElement;
        modal.classList.remove('hidden');
        body.innerHTML = '<div class="flex items-center justify-center gap-3 py-16 text-gray-300"><div class="animate-spin w-5 h-5 border-2 border-accent-green border-t-transparent rounded-full"></div><span>正在生成发布预览...</span></div>';

        const btn = document.getElementById('publishPreviewBtn');
        setButtonBusy(btn, true, '生成中...');

        try {
            const response = await fetch(`/api/fs/file/preview?path=${encodeURIComponent(context.file.full_path)}&max_lines=500&max_chars=20000`);
            const result = await response.json();
            if (!result.ok) {
                throw new Error(result.error?.message || result.error || result.message || '读取正文失败');
            }
            body.innerHTML = renderPublishPreviewDocument(context, formData, result.data || {});
        } catch (error) {
            console.error('[发布] 生成发布预览失败:', error);
            body.innerHTML = `
                <div class="rounded-xl bg-accent-red/10 border border-accent-red/30 p-4 text-accent-red mb-4">
                    正文读取失败：${escapeHtml(error.message || '未知错误')}
                </div>
                ${renderPublishPreviewDocument(context, formData, { content: '', preview_type: 'unsupported' })}
            `;
            showNotification('发布预览生成失败，请检查文件是否可读取', 'error');
        } finally {
            publishState.isPreviewLoading = false;
            setButtonBusy(btn, false);
        }
    };

    window.closePublishPreviewModal = () => {
        const modal = document.getElementById('publishPreviewModal');
        modal?.classList.add('hidden');
        const trigger = publishState.previewReturnFocus;
        if (trigger && typeof trigger.focus === 'function') {
            trigger.focus();
        }
        publishState.previewReturnFocus = null;
    };

    // 确认发布
    window.confirmPublish = async () => {
        if (publishState.isPublishing) {
            return;
        }

        const context = getPublishActionContext();
        if (!context) return;
        const { file } = context;

        const formData = collectPublishFormData();
        if (!formData) return;

        publishState.isPublishing = true;

        // 更新按钮状态
        const btn = document.getElementById('publishConfirmBtn');
        if (btn) {
            btn.disabled = true;
            btn.innerHTML = `
                <div class="animate-spin w-4 h-4 border-2 border-white border-t-transparent rounded-full"></div>
                发布中...
            `;
        }

        try {
            const response = await fetch('/api/publish/execute', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    plugin_id: publishState.selectedPluginId,
                    account_ids: publishState.selectedAccountIds, // 支持多账号
                    file_paths: [file.full_path],
                    config: formData,
                }),
            });

            const result = await response.json();

            if (result.ok) {
                const plugin = publishState.plugins.find(p => p.id === publishState.selectedPluginId);
                const accountCount = publishState.selectedAccountIds.length;

                if (result.data?.scheduled) {
                    showNotification(`已设置定时发布到 ${plugin?.name || '平台'} 的 ${accountCount} 个账号`, 'success');
                } else {
                    const successCount = result.data?.success_count ?? 0;
                    const waitingCount = result.data?.waiting_challenge_count ?? 0;
                    const failedCount = result.data?.failed_count ?? 0;
                    if (successCount > 0 && waitingCount === 0 && failedCount === 0) {
                        showNotification(`已发布到 ${plugin?.name || '平台'} (${successCount}/${accountCount} 个账号)`, 'success');
                    } else if (waitingCount > 0) {
                        showNotification(`${plugin?.name || '平台'} 有 ${waitingCount} 个任务需要登录或人工确认，请到任务队列继续处理`, 'warning');
                    } else {
                        const firstError = result.data?.results?.find(item => item && item.success === false && !item.waiting_challenge)?.error;
                        showNotification(firstError || '发布失败，请重试', 'error');
                    }
                }
                closePublishModal();
            } else {
                showNotification(result.error?.message || result.error || '发布失败，请重试', 'error');
            }
        } catch (error) {
            console.error('[发布] 发布失败:', error);
            showNotification('发布失败，请重试', 'error');
        } finally {
            publishState.isPublishing = false;

            // 恢复按钮状态
            if (btn) {
                btn.disabled = false;
                btn.innerHTML = `
                    <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                            d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"></path>
                    </svg>
                    立即发布
                `;
            }
        }
    };

    // 发布到草稿箱
    window.confirmPublishToDraft = async () => {
        if (publishState.isPublishing) {
            return;
        }

        const context = getPublishActionContext();
        if (!context) return;
        const { file } = context;

        const formData = collectPublishFormData();
        if (!formData) return;

        publishState.isPublishing = true;

        // 更新按钮状态
        const btn = document.getElementById('publishDraftBtn');
        if (btn) {
            btn.disabled = true;
            btn.innerHTML = `
                <div class="animate-spin w-4 h-4 border-2 border-white border-t-transparent rounded-full"></div>
                保存中...
            `;
        }

        try {
            const response = await fetch('/api/publish/execute', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    plugin_id: publishState.selectedPluginId,
                    account_ids: publishState.selectedAccountIds,
                    file_paths: [file.full_path],
                    config: formData,
                    publish_type: 'draft' // 标记为草稿发布
                }),
            });

            const result = await response.json();

            if (result.ok) {
                const plugin = publishState.plugins.find(p => p.id === publishState.selectedPluginId);
                const accountCount = publishState.selectedAccountIds.length;
                const successCount = result.data?.success_count ?? 0;
                const waitingCount = result.data?.waiting_challenge_count ?? 0;
                const failedCount = result.data?.failed_count ?? 0;

                if (successCount > 0 && waitingCount === 0 && failedCount === 0) {
                    showNotification(`已保存到 ${plugin?.name || '平台'} 草稿箱 (${successCount}/${accountCount} 个账号)`, 'success');
                    closePublishModal();
                } else if (waitingCount > 0 && failedCount === 0) {
                    showNotification(`${plugin?.name || '平台'} 有 ${waitingCount} 个草稿任务需要登录或人工确认，请到任务队列继续处理`, 'warning');
                    closePublishModal();
                } else if (successCount > 0) {
                    showNotification(`${plugin?.name || '平台'} 草稿箱保存部分成功 (${successCount}/${accountCount})，另有 ${waitingCount} 个任务等待处理`, 'warning');
                } else {
                    const firstError = result.data?.results?.find(item => item && item.success === false && !item.waiting_challenge)?.error;
                    showNotification(firstError || '保存草稿失败，请重试', 'error');
                }
            } else {
                showNotification(result.error?.message || result.error || '保存草稿失败，请重试', 'error');
            }
        } catch (error) {
            console.error('[发布] 保存草稿失败:', error);
            showNotification('保存草稿失败，请重试', 'error');
        } finally {
            publishState.isPublishing = false;

            // 恢复按钮状态
            if (btn) {
                btn.disabled = false;
                btn.innerHTML = `
                    <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"></path>
                    </svg>
                    存草稿
                `;
            }
        }
    };

    // 打开定时发布模态框
    window.openScheduledPublish = () => {
        if (!getPublishActionContext()) return;
        if (!collectPublishFormData()) return;

        const modal = document.getElementById('scheduledPublishModal');
        if (modal) {
            modal.classList.remove('hidden');

            // 设置默认时间为当前时间 + 1小时
            const now = new Date();
            now.setHours(now.getHours() + 1);
            now.setMinutes(0);

            const dateInput = document.getElementById('scheduledDate');
            const timeInput = document.getElementById('scheduledTime');

            if (dateInput) {
                dateInput.value = now.toISOString().split('T')[0];
                // 设置最小日期为今天
                dateInput.min = new Date().toISOString().split('T')[0];
            }
            if (timeInput) {
                timeInput.value = now.toTimeString().slice(0, 5);
            }
        }
    };

    // 关闭定时发布模态框
    window.closeScheduledPublishModal = () => {
        const modal = document.getElementById('scheduledPublishModal');
        if (modal) {
            modal.classList.add('hidden');
        }
    };

    // 确认定时发布
    window.confirmScheduledPublish = async () => {
        if (publishState.isPublishing) {
            return;
        }

        const context = getPublishActionContext();
        if (!context) return;
        const { file } = context;

        const dateInput = document.getElementById('scheduledDate');
        const timeInput = document.getElementById('scheduledTime');

        if (!dateInput?.value || !timeInput?.value) {
            showNotification('请选择发布日期和时间', 'warning');
            return;
        }

        // 组合日期时间
        const scheduledTime = new Date(`${dateInput.value}T${timeInput.value}`);

        // 检查时间是否有效（必须是将来的时间）
        if (scheduledTime <= new Date()) {
            showNotification('发布时间必须是将来的时间', 'warning');
            return;
        }

        const formData = collectPublishFormData();
        if (!formData) return;

        publishState.isPublishing = true;

        // 更新按钮状态
        const btn = document.getElementById('scheduledPublishConfirmBtn');
        if (btn) {
            btn.disabled = true;
            btn.innerHTML = `
                <div class="animate-spin w-4 h-4 border-2 border-white border-t-transparent rounded-full"></div>
                设置中...
            `;
        }

        try {
            const response = await fetch('/api/publish/execute', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    plugin_id: publishState.selectedPluginId,
                    account_ids: publishState.selectedAccountIds,
                    file_paths: [file.full_path],
                    config: formData,
                    publish_type: 'scheduled',
                    scheduled_time: scheduledTime.toISOString()
                }),
            });

            const result = await response.json();

            if (result.ok) {
                const plugin = publishState.plugins.find(p => p.id === publishState.selectedPluginId);
                const formattedTime = scheduledTime.toLocaleString('zh-CN', {
                    year: 'numeric',
                    month: 'long',
                    day: 'numeric',
                    hour: '2-digit',
                    minute: '2-digit'
                });
                showNotification(`已设置定时发布到 ${plugin?.name || '平台'}，时间：${formattedTime}`, 'success');
                closeScheduledPublishModal();
                closePublishModal();
            } else {
                showNotification(result.error?.message || result.error || '设置定时发布失败，请重试', 'error');
            }
        } catch (error) {
            console.error('[发布] 设置定时发布失败:', error);
            showNotification('设置定时发布失败，请重试', 'error');
        } finally {
            publishState.isPublishing = false;

            // 恢复按钮状态
            if (btn) {
                btn.disabled = false;
                btn.innerHTML = `
                    <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path>
                    </svg>
                    确认定时
                `;
            }
        }
    };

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
        // 处理虚拟文件夹
        if (path === '__drafts__') return { path: '__drafts__', name: '草稿箱', settingsKey: '__drafts__' };
        if (path === '__published__') return { path: '__published__', name: '已发布', settingsKey: '__published__' };
        if (path === '__deleted__') return { path: '__deleted__', name: '已删除', settingsKey: '__deleted__' };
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
    function tagCardClass(tone) { return tone === 'default' ? 'default' : tone; }
    function statusPanelToneClass(tone) { return tone === 'green' ? 'bg-accent-green/20 text-accent-green' : tone === 'yellow' ? 'bg-accent-yellow/20 text-accent-yellow' : tone === 'red' ? 'bg-accent-red/20 text-accent-red' : 'bg-dark-700 text-gray-400'; }
    function statusTextToneClass(tone) { return tone === 'green' ? 'text-accent-green' : tone === 'yellow' ? 'text-accent-yellow' : tone === 'red' ? 'text-accent-red' : 'text-gray-400'; }
    function escapeHtml(value) { return String(value ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;'); }
    function escapeAttr(value) {
        // 对于放入 JS 字符串中的值，需要先转义反斜杠
        return String(value ?? '').replace(/\\/g, '\\\\').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;');
    }
    function statusDot(tone) { return `<span class="w-1.5 h-1.5 rounded-full ${tone === 'green' ? 'bg-accent-green' : tone === 'yellow' ? 'bg-accent-yellow' : tone === 'red' ? 'bg-accent-red' : 'bg-accent-cyan'}"></span>`; }
    function statusPanelIcon(tone) {
        if (tone === 'red') return closeIcon('w-4 h-4');
        if (tone === 'yellow') return clockIcon('w-4 h-4');
        return checkIcon('w-4 h-4');
    }
    function folderIcon(cls, type = 'folder') {
        if (type === 'draft') return `<svg class="${cls} w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"></path></svg>`;
        if (type === 'published') return `<svg class="${cls} w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg>`;
        if (type === 'trash') return `<svg class="${cls} w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path></svg>`;
        return `<svg class="${cls} w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"></path></svg>`;
    }
    function settingsIcon(cls) { return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path></svg>`; }    function fileIcon(cls, ext = '') {
        const extLower = (ext || '').toLowerCase();
        // Markdown 文件
        if (['.md', '.markdown'].includes(extLower)) {
            return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path></svg>`;
        }
        // 图片文件
        if (['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.svg', '.webp', '.ico'].includes(extLower)) {
            return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"></path></svg>`;
        }
        // 代码文件
        if (['.py', '.js', '.ts', '.jsx', '.tsx', '.html', '.css', '.scss', '.less', '.json', '.yaml', '.yml', '.xml', '.sql', '.sh', '.bat', '.ps1', '.go', '.java', '.c', '.cpp', '.h', '.rs', '.rb', '.php', '.swift', '.kt'].includes(extLower)) {
            return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4"></path></svg>`;
        }
        // PDF 文件
        if (extLower === '.pdf') {
            return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z"></path></svg>`;
        }
        // Word 文档
        if (['.doc', '.docx'].includes(extLower)) {
            return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path></svg>`;
        }
        // Excel 表格
        if (['.xls', '.xlsx', '.csv'].includes(extLower)) {
            return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 17V7m0 10a2 2 0 01-2 2H5a2 2 0 01-2-2V7a2 2 0 012-2h2a2 2 0 012 2m0 10a2 2 0 002 2h2a2 2 0 002-2M9 7a2 2 0 012-2h2a2 2 0 012 2m0 10V7m0 10a2 2 0 002 2h2a2 2 0 002-2V7a2 2 0 00-2-2h-2a2 2 0 00-2 2"></path></svg>`;
        }
        // 压缩文件
        if (['.zip', '.rar', '.7z', '.tar', '.gz', '.bz2'].includes(extLower)) {
            return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4"></path></svg>`;
        }
        // 音频文件
        if (['.mp3', '.wav', '.flac', '.aac', '.ogg', '.wma'].includes(extLower)) {
            return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 19V6l12-3v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-3c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zM9 10l12-3"></path></svg>`;
        }
        // 视频文件
        if (['.mp4', '.avi', '.mkv', '.mov', '.wmv', '.flv', '.webm'].includes(extLower)) {
            return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z"></path></svg>`;
        }
        // 文本文件
        if (['.txt', '.log', '.cfg', '.conf', '.ini'].includes(extLower)) {
            return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path></svg>`;
        }
        // 默认文件图标
        return `<svg class="${cls}" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path></svg>`;
    }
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

// 全局函数 - Electron 目录选择和配置保存
async function selectRepositoryPath() {
    if (window.electronAPI && window.electronAPI.selectFolder) {
        const path = await window.electronAPI.selectFolder({
            title: '选择仓库目录'
        });
        if (path) {
            const pathEl = document.getElementById('currentRepositoryPath');
            if (pathEl) {
                // 路径过长时截断：只显示最后27个字符，前面用..
                const displayPath = path.length > 29 ? '..' + path.slice(-27) : path;
                pathEl.textContent = displayPath;
                pathEl.title = path; // 鼠标悬停显示完整路径
                console.log('仓库路径已更新:', path);

                // 保存到配置 - 同时设置 repository_directory（仓库根路径）和 default_open_directory（上次打开路径）
                await saveRepositoryConfig({
                    repository: {
                        repository_directory: path,
                        default_open_directory: path
                    }
                });

                // 通知 IIFE 内部更新仓库路径并同步
                if (window.onRepositoryPathChanged) {
                    await window.onRepositoryPathChanged(path);
                }
            }
        }
    } else {
        console.warn('Electron API 不可用，请在 Electron 环境中运行');
    }
}

async function selectAssetPath() {
    if (window.electronAPI && window.electronAPI.selectFolder) {
        const path = await window.electronAPI.selectFolder({
            title: '选择附件资源目录'
        });
        if (path) {
            const pathEl = document.getElementById('assetRepositoryPath');
            if (pathEl) {
                // 路径过长时截断：只显示最后27个字符，前面用..
                const displayPath = path.length > 29 ? '..' + path.slice(-27) : path;
                pathEl.textContent = displayPath;
                pathEl.title = path; // 鼠标悬停显示完整路径
                console.log('附件资源路径已更新:', path);

                // 保存到配置 - 使用嵌套结构
                await saveRepositoryConfig({ repository: { asset_directory: path } });
            }
        }
    } else {
        console.warn('Electron API 不可用，请在 Electron 环境中运行');
    }
}

// 保存资源仓库配置
async function saveRepositoryConfig(updates) {
    try {
        const response = await fetch('/api/resource-repository/config', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(updates)
        });

        const result = await response.json();
        if (result.ok) {
            console.log('配置已保存:', result.data?.message || 'success');
        } else {
            console.error('保存配置失败:', result.message || result.error);
        }
    } catch (error) {
        console.error('保存配置时出错:', error);
    }
}

// 加载资源仓库配置（全局函数，只负责读取配置并更新 UI）
async function loadRepositoryConfig() {
    try {
        const response = await fetch('/api/resource-repository/config');
        const result = await response.json();

        if (result.ok && result.data) {
            const config = result.data;

            // 更新当前仓库路径显示 - 优先使用 repository_directory（仓库根路径）
            const repoPath = config.repository?.repository_directory || config.repository?.default_open_directory;
            if (repoPath) {
                const pathEl = document.getElementById('currentRepositoryPath');
                if (pathEl) {
                    const displayPath = repoPath.length > 29 ? '..' + repoPath.slice(-27) : repoPath;
                    pathEl.textContent = displayPath;
                    pathEl.title = repoPath;
                }
            }

            // 更新附件资源路径显示
            if (config.repository?.asset_directory) {
                const path = config.repository.asset_directory;
                const pathEl = document.getElementById('assetRepositoryPath');
                if (pathEl) {
                    const displayPath = path.length > 29 ? '..' + path.slice(-27) : path;
                    pathEl.textContent = displayPath;
                    pathEl.title = path;
                }
            }

            // 返回配置，让 IIFE 内部处理监控逻辑
            return config;
        }
        return null;
    } catch (error) {
        console.error('加载配置时出错:', error);
        return null;
    }
}
