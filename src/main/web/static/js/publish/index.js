/**
 * 发布模块入口
 *
 * 导出发布相关函数到全局 window 对象
 */

const PublishModule = (function () {
    'use strict';

    // ============================================================
    // 状态管理
    // ============================================================

    const state = {
        plugins: [],              // 可用插件列表
        selectedPluginId: null,   // 当前选中的插件 ID
        pluginConfig: null,       // 当前插件的发布配置
        formData: {},             // 表单数据
        isPublishing: false,      // 是否正在发布
        targetFiles: [],          // 待发布文件列表
    };

    // ============================================================
    // API 调用
    // ============================================================

    /**
     * 获取可用于发布的插件列表
     */
    async function fetchPublishPlugins() {
        try {
            const response = await fetch('/api/publish/plugins');
            const result = await response.json();

            if (result.ok) {
                return result.data || [];
            } else {
                console.error('获取发布插件失败:', result.error);
                return [];
            }
        } catch (error) {
            console.error('获取发布插件失败:', error);
            return [];
        }
    }

    /**
     * 获取插件的发布配置
     */
    async function fetchPluginConfig(pluginId) {
        try {
            const response = await fetch(`/api/publish/plugins/${encodeURIComponent(pluginId)}/config`);
            const result = await response.json();

            if (result.ok) {
                return result.data;
            } else {
                console.error('获取插件配置失败:', result.error);
                return null;
            }
        } catch (error) {
            console.error('获取插件配置失败:', error);
            return null;
        }
    }

    /**
     * 获取插件的动态选项
     */
    async function fetchPluginOptions(pluginId, fieldKey) {
        try {
            const response = await fetch(`/api/publish/plugins/${encodeURIComponent(pluginId)}/options?field=${encodeURIComponent(fieldKey)}`);
            const result = await response.json();

            if (result.ok) {
                return result.data?.options || [];
            } else {
                console.error('获取动态选项失败:', result.error);
                return [];
            }
        } catch (error) {
            console.error('获取动态选项失败:', error);
            return [];
        }
    }

    /**
     * 执行发布
     */
    async function executePublish(pluginId, formData) {
        try {
            const response = await fetch('/api/publish/execute', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    plugin_id: pluginId,
                    file_paths: state.targetFiles,
                    publish_type: formData.publish_type || 'draft',
                    publish_strategy: formData.publish_strategy || 'openapi_then_browser',
                    config: formData,
                }),
            });

            return await response.json();
        } catch (error) {
            console.error('发布失败:', error);
            return { ok: false, error: '发布请求失败' };
        }
    }

    // ============================================================
    // 模态框操作
    // ============================================================

    /**
     * 打开发布模态框
     * @param {string[]} filePaths - 待发布的文件路径列表
     */
    async function openPublishModal(filePaths = []) {
        state.targetFiles = filePaths;
        state.selectedPluginId = null;
        state.pluginConfig = null;
        state.formData = {};
        state.isPublishing = false;

        // 显示模态框
        const modal = document.getElementById('publish-modal');
        if (!modal) {
            console.error('发布模态框不存在');
            return;
        }

        modal.classList.remove('hidden');

        // 加载插件列表
        await loadPlugins();
    }

    /**
     * 关闭发布模态框
     */
    function closePublishModal() {
        const modal = document.getElementById('publish-modal');
        if (modal) {
            modal.classList.add('hidden');
        }

        // 重置状态
        state.selectedPluginId = null;
        state.pluginConfig = null;
        state.formData = {};
        state.isPublishing = false;
    }

    // ============================================================
    // 插件加载与渲染
    // ============================================================

    /**
     * 加载插件列表
     */
    async function loadPlugins() {
        const container = document.getElementById('publish-plugins-container');
        const content = document.getElementById('publish-content');
        const loading = document.getElementById('publish-loading');
        const noPlugins = document.getElementById('publish-no-plugins');

        if (!container || !content || !loading || !noPlugins) {
            console.error('发布模态框结构不完整');
            return;
        }

        // 显示加载状态
        loading.classList.remove('hidden');
        content.classList.add('hidden');
        noPlugins.classList.add('hidden');

        // 获取插件列表
        state.plugins = await fetchPublishPlugins();

        // 隐藏加载状态
        loading.classList.add('hidden');

        if (state.plugins.length === 0) {
            noPlugins.classList.remove('hidden');
            return;
        }

        content.classList.remove('hidden');

        // 渲染插件标签
        renderPluginTabs();
    }

    /**
     * 渲染插件标签
     */
    function renderPluginTabs() {
        const container = document.getElementById('publish-plugins-container');
        if (!container) return;

        container.innerHTML = state.plugins.map(plugin => `
            <button type="button"
                class="plugin-tab px-4 py-2 rounded-lg text-sm font-medium transition-colors
                    ${state.selectedPluginId === plugin.id ? 'bg-accent-purple text-white' : 'bg-dark-700 text-gray-300 hover:bg-dark-600'}"
                data-plugin-id="${plugin.id}"
                onclick="PublishModule.selectPlugin('${plugin.id}')">
                ${escapeHtml(plugin.name)}
            </button>
        `).join('');

        // 自动选中第一个插件
        if (state.plugins.length > 0 && !state.selectedPluginId) {
            selectPlugin(state.plugins[0].id);
        }
    }

    /**
     * 选择插件
     */
    async function selectPlugin(pluginId) {
        state.selectedPluginId = pluginId;

        // 更新标签样式
        const tabs = document.querySelectorAll('.plugin-tab');
        tabs.forEach(tab => {
            const isSelected = tab.dataset.pluginId === pluginId;
            tab.classList.toggle('bg-accent-purple', isSelected);
            tab.classList.toggle('text-white', isSelected);
            tab.classList.toggle('bg-dark-700', !isSelected);
            tab.classList.toggle('text-gray-300', !isSelected);
        });

        // 加载插件配置
        await loadPluginConfig(pluginId);
    }

    /**
     * 加载插件配置并渲染表单
     */
    async function loadPluginConfig(pluginId) {
        const formContainer = document.getElementById('publish-form-container');
        if (!formContainer) return;

        formContainer.innerHTML = '<div class="text-center py-8 text-gray-400">加载配置中...</div>';

        const config = await fetchPluginConfig(pluginId);
        if (!config) {
            formContainer.innerHTML = '<div class="text-center py-8 text-red-400">加载配置失败</div>';
            return;
        }

        state.pluginConfig = config;

        // 渲染表单
        renderPublishForm(config);
    }

    /**
     * 渲染发布表单
     */
    function renderPublishForm(config) {
        const formContainer = document.getElementById('publish-form-container');
        if (!formContainer) return;

        let formHtml = '<form id="publish-form" class="space-y-4">';

        // 标准字段
        if (config.standardFields && config.standardFields.length > 0) {
            formHtml += `
                <div class="space-y-4">
                    <h4 class="text-sm font-medium text-gray-300">基本信息</h4>
                    ${PublishTemplates.renderStandardFields(config.standardFields, state.formData)}
                </div>
            `;
        }

        // 扩展字段
        if (config.extendedFields && config.extendedFields.length > 0) {
            formHtml += `
                <div class="border-t border-dark-600 pt-4 mt-4">
                    <h4 class="text-sm font-medium text-gray-300 mb-3">平台设置</h4>
                    ${PublishTemplates.renderFields(config.extendedFields, state.formData)}
                </div>
            `;
        }

        // 平台扩展设置
        if (config.platformExtensions) {
            formHtml += PublishTemplates.renderPlatformExtensions(config.platformExtensions, state.formData);
        }

        formHtml += '</form>';

        formContainer.innerHTML = formHtml;

        // 加载动态选项
        loadDynamicOptions(config);
    }

    /**
     * 加载动态选项
     */
    async function loadDynamicOptions(config) {
        const fields = [...(config.extendedFields || [])];

        for (const field of fields) {
            if (field.dynamic && field.source) {
                const options = await fetchPluginOptions(state.selectedPluginId, field.key);
                field.options = options;
                field._loaded = true;

                // 重新渲染该字段
                const fieldContainer = document.querySelector(`[data-field-key="${field.key}"]`);
                if (fieldContainer) {
                    const tempDiv = document.createElement('div');
                    tempDiv.innerHTML = PublishTemplates.renderField(field, state.formData[field.key]);
                    fieldContainer.replaceWith(tempDiv.firstElementChild);
                }
            }
        }
    }

    // ============================================================
    // 发布操作
    // ============================================================

    /**
     * 确认发布
     */
    async function confirmPublish() {
        if (state.isPublishing) return;

        const form = document.getElementById('publish-form');
        if (!form) return;

        // 验证表单
        if (!form.checkValidity()) {
            form.reportValidity();
            return;
        }

        // 收集表单数据
        const formData = PublishTemplates.collectFormData(form);

        state.isPublishing = true;

        // 更新按钮状态
        const btn = document.getElementById('publish-confirm-btn');
        if (btn) {
            btn.disabled = true;
            btn.innerHTML = `
                <svg class="animate-spin w-4 h-4 mr-2" fill="none" viewBox="0 0 24 24">
                    <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                    <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                发布中...
            `;
        }

        try {
            const result = await executePublish(state.selectedPluginId, formData);

            if (result.ok) {
                showPublishResult('success', '发布成功！');
                // 延迟关闭模态框
                setTimeout(() => {
                    closePublishModal();
                    // 刷新文件列表（如果有的话）
                    if (window.refreshFileList) {
                        window.refreshFileList();
                    }
                }, 1500);
            } else {
                showPublishResult('error', result.error || '发布失败，请重试');
            }
        } catch (error) {
            console.error('发布出错:', error);
            showPublishResult('error', '发布出错，请重试');
        } finally {
            state.isPublishing = false;

            if (btn) {
                btn.disabled = false;
                btn.innerHTML = '开始发布';
            }
        }
    }

    /**
     * 显示发布结果
     */
    function showPublishResult(type, message) {
        const resultContainer = document.getElementById('publish-result');
        if (!resultContainer) return;

        const isSuccess = type === 'success';
        resultContainer.className = `mt-4 p-3 rounded-lg text-sm ${isSuccess ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'}`;
        resultContainer.textContent = message;
        resultContainer.classList.remove('hidden');

        // 3秒后隐藏
        setTimeout(() => {
            resultContainer.classList.add('hidden');
        }, 3000);
    }

    // ============================================================
    // 工具函数
    // ============================================================

    /**
     * HTML 转义
     */
    function escapeHtml(str) {
        if (str === null || str === undefined) {
            return '';
        }
        const div = document.createElement('div');
        div.textContent = String(str);
        return div.innerHTML;
    }

    // ============================================================
    // 刷新表单（供外部调用）
    // ============================================================

    window.refreshPublishForm = function () {
        if (state.pluginConfig) {
            renderPublishForm(state.pluginConfig);
        }
    };

    // ============================================================
    // 导出
    // ============================================================

    return {
        // 状态
        state,

        // 模态框操作
        openPublishModal,
        closePublishModal,

        // 插件操作
        selectPlugin,

        // 发布操作
        confirmPublish,

        // 工具函数
        escapeHtml,
    };
})();

// 导出到全局
window.PublishModule = PublishModule;

// 便捷函数
window.openPublishModal = PublishModule.openPublishModal;
window.closePublishModal = PublishModule.closePublishModal;
window.confirmPublish = PublishModule.confirmPublish;
