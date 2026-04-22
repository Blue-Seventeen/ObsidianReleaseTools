/**
 * 发布配置模板渲染器
 *
 * 提供各种类型字段的渲染函数和交互逻辑
 */

const PublishTemplates = (function () {
    'use strict';

    // ============================================================
    // 模板渲染器
    // ============================================================

    const templateRenderers = {
        /**
         * 文本输入
         */
        text: (field, value) => `
            <div class="form-field" data-field-key="${field.key}">
                <label class="block text-sm text-gray-400 mb-1.5">${field.label}${field.required ? '<span class="text-red-400 ml-1">*</span>' : ''}</label>
                <input type="text" name="${field.key}" value="${escapeHtml(value || '')}"
                    placeholder="${escapeHtml(field.placeholder || '')}"
                    ${field.required ? 'required' : ''}
                    class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:border-accent-purple focus:outline-none transition-colors">
                ${field.description ? `<p class="text-xs text-gray-500 mt-1">${field.description}</p>` : ''}
            </div>
        `,

        /**
         * 多行文本
         */
        textarea: (field, value) => `
            <div class="form-field" data-field-key="${field.key}">
                <label class="block text-sm text-gray-400 mb-1.5">${field.label}${field.required ? '<span class="text-red-400 ml-1">*</span>' : ''}</label>
                <textarea name="${field.key}" rows="${field.rows || 3}"
                    placeholder="${escapeHtml(field.placeholder || '')}"
                    ${field.required ? 'required' : ''}
                    class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:border-accent-purple focus:outline-none transition-colors resize-none">${escapeHtml(value || '')}</textarea>
                ${field.description ? `<p class="text-xs text-gray-500 mt-1">${field.description}</p>` : ''}
            </div>
        `,

        /**
         * 数字输入
         */
        number: (field, value) => `
            <div class="form-field" data-field-key="${field.key}">
                <label class="block text-sm text-gray-400 mb-1.5">${field.label}${field.required ? '<span class="text-red-400 ml-1">*</span>' : ''}</label>
                <input type="number" name="${field.key}" value="${value ?? field.default ?? ''}"
                    placeholder="${escapeHtml(field.placeholder || '')}"
                    min="${field.min ?? ''}"
                    max="${field.max ?? ''}"
                    step="${field.step || 1}"
                    ${field.required ? 'required' : ''}
                    class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white placeholder-gray-500 focus:border-accent-purple focus:outline-none transition-colors">
                ${field.description ? `<p class="text-xs text-gray-500 mt-1">${field.description}</p>` : ''}
            </div>
        `,

        /**
         * 单选下拉框
         */
        select: (field, value) => {
            const options = field.options || [];
            const isLoading = field.dynamic && !field._loaded;
            const currentValue = value || field.default || '';

            return `
                <div class="form-field" data-field-key="${field.key}" data-dynamic="${field.dynamic || false}">
                    <label class="block text-sm text-gray-400 mb-1.5">${field.label}${field.required ? '<span class="text-red-400 ml-1">*</span>' : ''}</label>
                    <div class="relative">
                        <select name="${field.key}"
                            ${field.required ? 'required' : ''}
                            ${isLoading ? 'disabled' : ''}
                            class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white focus:border-accent-purple focus:outline-none transition-colors appearance-none cursor-pointer">
                            ${isLoading ? `<option value="">加载中...</option>` : ''}
                            ${!isLoading && !field.required ? `<option value="">请选择</option>` : ''}
                            ${options.map(opt => `
                                <option value="${escapeHtml(opt.value)}" ${opt.value === currentValue ? 'selected' : ''}>
                                    ${escapeHtml(opt.label)}
                                </option>
                            `).join('')}
                        </select>
                        <div class="absolute right-3 top-1/2 -translate-y-1/2 pointer-events-none">
                            <svg class="w-4 h-4 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path>
                            </svg>
                        </div>
                    </div>
                    ${field.description ? `<p class="text-xs text-gray-500 mt-1">${field.description}</p>` : ''}
                </div>
            `;
        },

        /**
         * 多选下拉框
         */
        'multi-select': (field, value) => {
            const options = field.options || [];
            const selectedValues = Array.isArray(value) ? value : (value ? [value] : []);
            const isLoading = field.dynamic && !field._loaded;

            return `
                <div class="form-field" data-field-key="${field.key}" data-dynamic="${field.dynamic || false}">
                    <label class="block text-sm text-gray-400 mb-1.5">${field.label}${field.required ? '<span class="text-red-400 ml-1">*</span>' : ''}</label>
                    <div class="bg-dark-700 border border-dark-600 rounded-lg p-2 ${isLoading ? 'opacity-50' : ''}">
                        ${isLoading ? `
                            <div class="text-sm text-gray-400 py-2 text-center">加载中...</div>
                        ` : `
                            <div class="flex flex-wrap gap-2 mb-2 selected-tags" data-field="${field.key}">
                                ${selectedValues.map(v => {
                                    const opt = options.find(o => o.value === v);
                                    return opt ? `
                                        <span class="inline-flex items-center gap-1 px-2 py-1 bg-accent-purple/20 text-accent-purple rounded text-xs">
                                            ${escapeHtml(opt.label)}
                                            <button type="button" onclick="PublishTemplates.removeMultiSelectItem('${field.key}', '${escapeHtml(v)}')" class="hover:text-white">
                                                <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                                                </svg>
                                            </button>
                                        </span>
                                    ` : '';
                                }).join('')}
                            </div>
                            <div class="flex flex-wrap gap-1">
                                ${options.filter(o => !selectedValues.includes(o.value)).map(opt => `
                                    <button type="button"
                                        onclick="PublishTemplates.addMultiSelectItem('${field.key}', '${escapeHtml(opt.value)}', '${escapeHtml(opt.label)}')"
                                        class="px-2 py-1 bg-dark-600 hover:bg-dark-500 text-gray-300 rounded text-xs transition-colors">
                                        + ${escapeHtml(opt.label)}
                                    </button>
                                `).join('')}
                            </div>
                            <input type="hidden" name="${field.key}" value='${JSON.stringify(selectedValues)}'>
                        `}
                    </div>
                    ${field.description ? `<p class="text-xs text-gray-500 mt-1">${field.description}</p>` : ''}
                </div>
            `;
        },

        /**
         * 单选按钮组
         */
        radio: (field, value) => {
            const options = field.options || [];
            const currentValue = value || field.default || (options[0]?.value ?? '');

            return `
                <div class="form-field" data-field-key="${field.key}">
                    <label class="block text-sm text-gray-400 mb-1.5">${field.label}${field.required ? '<span class="text-red-400 ml-1">*</span>' : ''}</label>
                    <div class="flex flex-wrap gap-3">
                        ${options.map(opt => `
                            <label class="flex items-center gap-2 cursor-pointer group">
                                <input type="radio" name="${field.key}" value="${escapeHtml(opt.value)}"
                                    ${opt.value === currentValue ? 'checked' : ''}
                                    class="w-4 h-4 text-accent-purple bg-dark-700 border-dark-600 focus:ring-accent-purple focus:ring-offset-0">
                                <span class="text-sm text-gray-300 group-hover:text-white transition-colors">${escapeHtml(opt.label)}</span>
                            </label>
                        `).join('')}
                    </div>
                    ${field.description ? `<p class="text-xs text-gray-500 mt-1">${field.description}</p>` : ''}
                </div>
            `;
        },

        /**
         * 开关控件
         */
        toggle: (field, value) => {
            const isEnabled = value ?? field.default ?? false;
            const hasChildren = field.children && field.children.length > 0;

            return `
                <div class="form-field" data-field-key="${field.key}">
                    <div class="flex items-center justify-between">
                        <div>
                            <label class="text-sm text-gray-400">${field.label}</label>
                            ${field.description ? `<p class="text-xs text-gray-500 mt-0.5">${field.description}</p>` : ''}
                        </div>
                        <button type="button"
                            onclick="PublishTemplates.toggleSwitch('${field.key}')"
                            data-toggle="${field.key}"
                            class="relative w-10 h-5 rounded-full transition-colors ${isEnabled ? 'bg-accent-purple' : 'bg-dark-600'}">
                            <span class="absolute top-0.5 left-0.5 w-4 h-4 rounded-full bg-white transition-transform ${isEnabled ? 'translate-x-5' : ''}"></span>
                        </button>
                    </div>
                    <input type="hidden" name="${field.key}" value="${isEnabled ? 'true' : 'false'}">
                    ${hasChildren ? `
                        <div class="toggle-children mt-3 pl-4 border-l-2 border-dark-600 ${isEnabled ? '' : 'hidden'}" data-parent="${field.key}">
                            ${field.children.map(child => renderField(child, undefined)).join('')}
                        </div>
                    ` : ''}
                </div>
            `;
        },

        /**
         * 图片上传
         */
        image: (field, value) => `
            <div class="form-field" data-field-key="${field.key}">
                <label class="block text-sm text-gray-400 mb-1.5">${field.label}${field.required ? '<span class="text-red-400 ml-1">*</span>' : ''}</label>
                <div class="flex items-start gap-3">
                    <div class="w-20 h-20 rounded-lg bg-dark-700 border border-dark-600 flex items-center justify-center overflow-hidden flex-shrink-0"
                        data-preview="${field.key}">
                        ${value ? `
                            <img src="${escapeHtml(value)}" class="w-full h-full object-cover" alt="封面预览">
                        ` : `
                            <svg class="w-8 h-8 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"></path>
                            </svg>
                        `}
                    </div>
                    <div class="flex-1">
                        <input type="hidden" name="${field.key}" value="${escapeHtml(value || '')}">
                        <div class="flex gap-2">
                            <button type="button"
                                onclick="PublishTemplates.selectImage('${field.key}')"
                                class="px-3 py-1.5 rounded-lg bg-dark-700 hover:bg-dark-600 text-sm text-gray-300 transition-colors">
                                选择图片
                            </button>
                            ${value ? `
                                <button type="button"
                                    onclick="PublishTemplates.clearImage('${field.key}')"
                                    class="px-3 py-1.5 rounded-lg bg-dark-700 hover:bg-red-500/20 text-sm text-gray-300 hover:text-red-400 transition-colors">
                                    清除
                                </button>
                            ` : ''}
                        </div>
                        ${field.description ? `<p class="text-xs text-gray-500 mt-2">${field.description}</p>` : ''}
                    </div>
                </div>
            </div>
        `,

        /**
         * 标签输入器
         */
        'tag-input': (field, value) => {
            const tags = Array.isArray(value) ? value : [];
            const maxTags = field.maxTags || 5;

            return `
                <div class="form-field" data-field-key="${field.key}">
                    <label class="block text-sm text-gray-400 mb-1.5">${field.label}${field.required ? '<span class="text-red-400 ml-1">*</span>' : ''}</label>
                    <div class="bg-dark-700 border border-dark-600 rounded-lg p-2">
                        <div class="flex flex-wrap gap-2 mb-2" data-tags="${field.key}">
                            ${tags.map(tag => `
                                <span class="inline-flex items-center gap-1 px-2 py-1 bg-accent-cyan/20 text-accent-cyan rounded text-xs">
                                    ${escapeHtml(tag)}
                                    <button type="button" onclick="PublishTemplates.removeTag('${field.key}', '${escapeHtml(tag)}')" class="hover:text-white">
                                        <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                                        </svg>
                                    </button>
                                </span>
                            `).join('')}
                        </div>
                        ${tags.length < maxTags ? `
                            <input type="text"
                                placeholder="${escapeHtml(field.placeholder || '输入标签后按回车')}"
                                onkeydown="PublishTemplates.handleTagInput(event, '${field.key}', ${maxTags})"
                                class="w-full bg-transparent text-sm text-white placeholder-gray-500 outline-none">
                        ` : `
                            <p class="text-xs text-gray-500">最多添加 ${maxTags} 个标签</p>
                        `}
                        <input type="hidden" name="${field.key}" value='${JSON.stringify(tags)}'>
                    </div>
                    ${field.description ? `<p class="text-xs text-gray-500 mt-1">${field.description}</p>` : ''}
                </div>
            `;
        },

        /**
         * 信息展示块
         */
        'info-block': (field, value) => {
            const variant = field.variant || 'info';
            const variantStyles = {
                info: 'bg-blue-500/10 border-blue-500/30 text-blue-400',
                warning: 'bg-yellow-500/10 border-yellow-500/30 text-yellow-400',
                success: 'bg-green-500/10 border-green-500/30 text-green-400',
                error: 'bg-red-500/10 border-red-500/30 text-red-400'
            };
            const style = variantStyles[variant] || variantStyles.info;

            return `
                <div class="form-field" data-field-key="${field.key}">
                    <div class="rounded-lg border px-3 py-2 ${style}">
                        <p class="text-sm">${field.content || field.label || ''}</p>
                    </div>
                </div>
            `;
        },

        /**
         * 日期时间选择
         */
        datetime: (field, value) => `
            <div class="form-field" data-field-key="${field.key}">
                <label class="block text-sm text-gray-400 mb-1.5">${field.label}${field.required ? '<span class="text-red-400 ml-1">*</span>' : ''}</label>
                <input type="datetime-local" name="${field.key}" value="${value || ''}"
                    ${field.required ? 'required' : ''}
                    class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white focus:border-accent-purple focus:outline-none transition-colors">
                ${field.description ? `<p class="text-xs text-gray-500 mt-1">${field.description}</p>` : ''}
            </div>
        `
    };

    // ============================================================
    // 渲染函数
    // ============================================================

    /**
     * 渲染单个字段
     */
    function renderField(field, value) {
        const renderer = templateRenderers[field.type];
        if (!renderer) {
            console.warn(`Unknown field type: ${field.type}`);
            return `<div class="text-red-400 text-sm">Unknown field type: ${field.type}</div>`;
        }
        return renderer(field, value);
    }

    /**
     * 渲染表单字段列表
     */
    function renderFields(fields, values = {}) {
        if (!fields || !Array.isArray(fields)) {
            return '';
        }
        return fields.map(field => renderField(field, values[field.key])).join('');
    }

    /**
     * 渲染标准字段
     */
    function renderStandardFields(standardFieldKeys, values = {}) {
        // 标准字段配置由后端提供
        return standardFieldKeys.map(key => {
            const config = window.STANDARD_FIELDS_CONFIG?.[key];
            if (!config) {
                console.warn(`Unknown standard field: ${key}`);
                return '';
            }
            return renderField(config, values[key]);
        }).join('');
    }

    /**
     * 渲染平台扩展设置
     */
    function renderPlatformExtensions(extensions, values = {}) {
        if (!extensions) {
            return '';
        }

        const extensionKeys = Object.keys(extensions).filter(key => extensions[key].enabled !== false);
        if (extensionKeys.length === 0) {
            return '';
        }

        const fields = extensionKeys.map(key => ({
            key: `platform_ext_${key}`,
            label: extensions[key].label,
            type: extensions[key].type,
            description: extensions[key].description,
            placeholder: extensions[key].placeholder,
            default: extensions[key].default
        }));

        return `
            <div class="border-t border-dark-600 pt-4 mt-4">
                <h4 class="text-sm font-medium text-gray-300 mb-3">平台扩展设置</h4>
                ${renderFields(fields, values)}
            </div>
        `;
    }

    // ============================================================
    // 交互函数
    // ============================================================

    /**
     * 切换开关状态
     */
    function toggleSwitch(fieldKey) {
        const button = document.querySelector(`[data-toggle="${fieldKey}"]`);
        const input = document.querySelector(`input[name="${fieldKey}"]`);
        const children = document.querySelector(`[data-parent="${fieldKey}"]`);

        if (!button || !input) return;

        const isEnabled = input.value === 'true';
        const newValue = !isEnabled;

        // 更新状态
        input.value = String(newValue);
        button.classList.toggle('bg-accent-purple', newValue);
        button.classList.toggle('bg-dark-600', !newValue);
        button.querySelector('span').classList.toggle('translate-x-5', newValue);

        // 显示/隐藏子字段
        if (children) {
            children.classList.toggle('hidden', !newValue);
        }
    }

    /**
     * 选择图片（使用 Electron 选择本地图片）
     */
    async function selectImage(fieldKey) {
        // 检查是否在 Electron 环境中
        if (window.electronAPI?.selectFile) {
            try {
                // 使用 Electron 文件选择对话框
                const filePath = await window.electronAPI.selectFile({
                    title: '选择封面图片',
                    filters: [
                        { name: '图片文件', extensions: ['png', 'jpg', 'jpeg', 'gif', 'webp', 'bmp', 'svg'] }
                    ]
                });

                if (!filePath) return; // 用户取消选择

                // 先显示加载状态
                const preview = document.querySelector(`[data-preview="${fieldKey}"]`);
                if (preview) {
                    preview.innerHTML = `
                        <div class="w-full h-full flex items-center justify-center">
                            <div class="animate-spin w-6 h-6 border-2 border-accent-purple border-t-transparent rounded-full"></div>
                        </div>
                    `;
                }

                // 请求后端读取图片并返回 base64 用于预览
                const response = await fetch(`/api/fs/file/image?path=${encodeURIComponent(filePath)}`);
                const result = await response.json();

                if (result.ok) {
                    // 更新预览
                    updateImagePreview(fieldKey, result.data.data_url, filePath);
                } else {
                    console.error('加载图片失败:', result.error);
                    alert('加载图片失败: ' + (result.error?.message || '未知错误'));
                    // 恢复默认预览
                    clearImage(fieldKey);
                }
            } catch (error) {
                console.error('选择图片失败:', error);
                alert('选择图片失败: ' + error.message);
            }
        } else {
            // 回退：使用浏览器文件选择器
            const input = document.createElement('input');
            input.type = 'file';
            input.accept = 'image/*';

            input.onchange = async (e) => {
                const file = e.target.files[0];
                if (!file) return;

                const reader = new FileReader();
                reader.onload = (event) => {
                    const dataUrl = event.target.result;
                    updateImagePreview(fieldKey, dataUrl, file.name);
                };
                reader.readAsDataURL(file);
            };

            input.click();
        }
    }

    /**
     * 更新图片预览
     * @param {string} fieldKey - 字段 key
     * @param {string} imageUrl - 图片 URL（base64 或网络地址）
     * @param {string} localPath - 本地路径（可选）
     */
    function updateImagePreview(fieldKey, imageUrl, localPath) {
        const preview = document.querySelector(`[data-preview="${fieldKey}"]`);
        const hiddenInput = document.querySelector(`input[name="${fieldKey}"]`);

        if (preview) {
            preview.innerHTML = `<img src="${imageUrl}" class="w-full h-full object-cover" alt="预览">`;
        }

        if (hiddenInput) {
            // 如果提供了本地路径，存储本地路径；否则存储 base64 数据
            hiddenInput.value = localPath || imageUrl;
        }

        // 添加清除按钮（如果按钮区域存在）
        const buttonContainer = preview?.parentElement?.querySelector('.flex.gap-2');
        if (buttonContainer && !buttonContainer.querySelector('[data-clear-btn]')) {
            const clearBtn = document.createElement('button');
            clearBtn.type = 'button';
            clearBtn.setAttribute('data-clear-btn', 'true');
            clearBtn.className = 'px-3 py-1.5 rounded-lg bg-dark-700 hover:bg-red-500/20 text-sm text-gray-300 hover:text-red-400 transition-colors';
            clearBtn.textContent = '清除';
            clearBtn.onclick = () => clearImage(fieldKey);
            buttonContainer.appendChild(clearBtn);
        }
    }

    /**
     * 清除图片
     */
    function clearImage(fieldKey) {
        const preview = document.querySelector(`[data-preview="${fieldKey}"]`);
        const hiddenInput = document.querySelector(`input[name="${fieldKey}"]`);

        if (preview) {
            preview.innerHTML = `
                <svg class="w-8 h-8 text-gray-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z"></path>
                </svg>
            `;
        }

        if (hiddenInput) {
            hiddenInput.value = '';
        }
    }

    /**
     * 处理标签输入
     */
    function handleTagInput(event, fieldKey, maxTags) {
        if (event.key !== 'Enter') return;

        event.preventDefault();
        const input = event.target;
        const value = input.value.trim();

        if (!value) return;

        const hiddenInput = document.querySelector(`input[name="${fieldKey}"]`);
        const tagsContainer = document.querySelector(`[data-tags="${fieldKey}"]`);

        if (!hiddenInput || !tagsContainer) return;

        let tags = [];
        try {
            tags = JSON.parse(hiddenInput.value || '[]');
        } catch (e) {
            tags = [];
        }

        if (tags.length >= maxTags) {
            return;
        }

        if (tags.includes(value)) {
            input.value = '';
            return;
        }

        tags.push(value);
        hiddenInput.value = JSON.stringify(tags);

        // 添加标签元素
        const tagElement = document.createElement('span');
        tagElement.className = 'inline-flex items-center gap-1 px-2 py-1 bg-accent-cyan/20 text-accent-cyan rounded text-xs';
        tagElement.innerHTML = `
            ${escapeHtml(value)}
            <button type="button" onclick="PublishTemplates.removeTag('${fieldKey}', '${escapeHtml(value)}')" class="hover:text-white">
                <svg class="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
                </svg>
            </button>
        `;
        tagsContainer.appendChild(tagElement);

        input.value = '';
    }

    /**
     * 移除标签
     */
    function removeTag(fieldKey, tagValue) {
        const hiddenInput = document.querySelector(`input[name="${fieldKey}"]`);
        const tagsContainer = document.querySelector(`[data-tags="${fieldKey}"]`);

        if (!hiddenInput || !tagsContainer) return;

        let tags = [];
        try {
            tags = JSON.parse(hiddenInput.value || '[]');
        } catch (e) {
            tags = [];
        }

        tags = tags.filter(t => t !== tagValue);
        hiddenInput.value = JSON.stringify(tags);

        // 移除标签元素
        const tagElements = tagsContainer.querySelectorAll('span');
        tagElements.forEach(el => {
            if (el.textContent.trim() === tagValue) {
                el.remove();
            }
        });
    }

    /**
     * 添加多选项
     */
    function addMultiSelectItem(fieldKey, value, label) {
        const hiddenInput = document.querySelector(`input[name="${fieldKey}"]`);
        if (!hiddenInput) return;

        let selected = [];
        try {
            selected = JSON.parse(hiddenInput.value || '[]');
        } catch (e) {
            selected = [];
        }

        if (selected.includes(value)) return;

        selected.push(value);
        hiddenInput.value = JSON.stringify(selected);

        // 触发重新渲染（简化实现，实际应该只更新必要的 DOM）
        const form = hiddenInput.closest('form');
        if (form && window.refreshPublishForm) {
            window.refreshPublishForm();
        }
    }

    /**
     * 移除多选项
     */
    function removeMultiSelectItem(fieldKey, value) {
        const hiddenInput = document.querySelector(`input[name="${fieldKey}"]`);
        if (!hiddenInput) return;

        let selected = [];
        try {
            selected = JSON.parse(hiddenInput.value || '[]');
        } catch (e) {
            selected = [];
        }

        selected = selected.filter(v => v !== value);
        hiddenInput.value = JSON.stringify(selected);

        // 触发重新渲染
        const form = hiddenInput.closest('form');
        if (form && window.refreshPublishForm) {
            window.refreshPublishForm();
        }
    }

    /**
     * 收集表单数据
     */
    function collectFormData(formElement) {
        const formData = new FormData(formElement);
        const data = {};

        for (const [key, value] of formData.entries()) {
            // 处理 JSON 格式的值
            if (value.startsWith('[') || value.startsWith('{')) {
                try {
                    data[key] = JSON.parse(value);
                } catch (e) {
                    data[key] = value;
                }
            } else if (value === 'true') {
                data[key] = true;
            } else if (value === 'false') {
                data[key] = false;
            } else {
                data[key] = value;
            }
        }

        return data;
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
    // 导出
    // ============================================================

    return {
        // 渲染函数
        renderField,
        renderFields,
        renderStandardFields,
        renderPlatformExtensions,

        // 交互函数
        toggleSwitch,
        selectImage,
        clearImage,
        handleTagInput,
        removeTag,
        addMultiSelectItem,
        removeMultiSelectItem,
        collectFormData,

        // 工具函数
        escapeHtml,

        // 直接访问渲染器
        templateRenderers
    };
})();

// 导出到全局
window.PublishTemplates = PublishTemplates;
