(function () {
  const root = document.getElementById('quota-management-page');
  const renderer = window.quotaManagementRenderer;
  if (!root || !renderer) return;

  const { esc, tone, svg } = renderer;
  const state = {
    data: null,
    initialData: null,
    loading: true,
    filters: { search: '', type: 'all', status: 'all' },
    pagination: { currentPage: 1, pageSize: 5 },
    dropdownGroupId: null,
    subscriptionSelectorGroupId: null,
    subscriptionSelectorSearch: '',
    createModalOpen: false,
    editModalOpen: false,
    editGroupId: '',
    editForm: null,
    renewModalOpen: false,
    renewType: 'time',
    renewTargetId: '',
    selectedRenewOptionId: '',
    form: null,
    // Detail modal state
    detailModalOpen: false,
    detailSubscriptionId: '',
    detailData: null,
    detailLoading: false,
    detailEditingName: '',
  };

  const clone = (value) => JSON.parse(JSON.stringify(value));

  function toast(message, level) {
    const toneMap = {
      success: 'bg-accent-green/90',
      warning: 'bg-accent-yellow/90 text-dark-900',
      error: 'bg-accent-red/90',
    };
    const node = document.createElement('div');
    node.className = `fixed top-4 right-4 z-[70] px-4 py-3 rounded-lg shadow-lg transform transition-all duration-300 translate-x-full ${toneMap[level] || toneMap.success} text-white max-w-sm`;
    node.innerHTML = `<div class="flex items-center gap-2">${svg(level === 'success' ? 'edit' : 'info', 'w-5 h-5')}<span class="text-sm font-medium">${esc(message)}</span></div>`;
    document.body.appendChild(node);
    setTimeout(() => node.classList.remove('translate-x-full'), 50);
    setTimeout(() => {
      node.classList.add('translate-x-full');
      setTimeout(() => node.remove(), 300);
    }, 2600);
  }

  async function requestJson(url, options = {}) {
    const response = await fetch(url, {
      headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
      ...options,
    });
    if (!response.ok) throw new Error(`请求失败: ${response.status}`);
    return response.json();
  }

  function resetForm() {
    if (!state.data) return;
    const quotaDefaults = state.data.createModal.defaultQuotaLimit;
    const validityDefaults = state.data.createModal.defaultValidity || { enabled: false, value: 30 };
    state.form = {
      groupName: '',
      groupDesc: '',
      subscriptionId: '',
      accountSearch: '',
      selectedAccountIds: [],
      quotaLimitEnabled: quotaDefaults.enabled || false,
      daily: quotaDefaults.daily || 0,
      weekly: quotaDefaults.weekly || 0,
      monthly: quotaDefaults.monthly || 0,
      validityEnabled: validityDefaults.enabled || false,
      validity: validityDefaults.value || 30,
      customExpiryDate: '',
    };
  }

  function filteredGroups() {
    if (!state.data) return [];
    const query = state.filters.search.trim().toLowerCase();
    return state.data.quotaGroups.filter((group) => {
      const searchMatched = !query || [group.name, group.description, group.remainingValue, group.remainingHint]
        .some((text) => String(text).toLowerCase().includes(query));
      const typeMatched = state.filters.type === 'all' || group.quotaType === state.filters.type;
      const statusMatched = state.filters.status === 'all' || group.status === state.filters.status;
      return searchMatched && typeMatched && statusMatched;
    });
  }

  function paginateGroups(groups) {
    const pageSize = state.pagination.pageSize;
    const total = groups.length;
    const totalPages = Math.max(1, Math.ceil(total / pageSize));
    if (state.pagination.currentPage > totalPages) {
      state.pagination.currentPage = totalPages;
    }
    const currentPage = state.pagination.currentPage;
    const startIndex = (currentPage - 1) * pageSize;
    const endIndex = Math.min(startIndex + pageSize, total);
    return {
      total,
      totalPages,
      currentPage,
      startIndex,
      endIndex,
      items: groups.slice(startIndex, endIndex),
    };
  }

  function recalcSummary() {
    if (!state.data) return;
    const groups = state.data.quotaGroups;
    const timeCount = groups.filter((item) => item.quotaType === 'time').length;
    const balanceCount = groups.filter((item) => item.quotaType === 'balance').length;
    const warningCount = groups.filter((item) => item.status !== 'active').length;
    const linkedCount = groups.reduce((total, item) => total + item.accounts.length + item.extraAccountCount, 0);
    state.data.headerSummary.items = [
      { tone: 'cyan', label: `${timeCount} 个时长卡分组`, pulse: true },
      { tone: 'green', label: `${balanceCount} 个余额卡分组`, pulse: true },
      { tone: 'yellow', label: `${warningCount} 个预警`, pulse: true },
    ];
    const totalCard = state.data.overviewCards.find((card) => card.id === 'group_total');
    if (totalCard) {
      totalCard.value = String(groups.length);
      totalCard.sideValue = String(linkedCount);
      totalCard.details = [
        { label: '时长卡', value: `${timeCount} 组`, tone: 'cyan' },
        { label: '余额卡', value: `${balanceCount} 组`, tone: 'green' },
      ];
    }
  }

  function renderSearchResults() {
    const query = state.form.accountSearch.trim().toLowerCase();
    if (!query) return '';
    const results = state.data.createModal.accountOptions.filter((account) => {
      const notSelected = !state.form.selectedAccountIds.includes(account.id);
      const matched = [account.name, account.platform].some((text) => text.toLowerCase().includes(query));
      return notSelected && matched;
    });
    if (!results.length) {
      return '<div class="px-3 py-2 text-xs text-gray-500">未找到匹配账号</div>';
    }
    return results.map((account) => `<button type="button" data-act="add-account" data-account-id="${account.id}" class="w-full flex items-center gap-2 px-3 py-2 hover:bg-dark-600 transition-colors text-left"><div class="w-6 h-6 rounded-full ${tone(account.tone).dot} flex items-center justify-center text-white text-xs">${esc(account.avatar)}</div><div class="flex-1 min-w-0"><div class="text-sm text-white truncate">${esc(account.name)}</div><div class="text-xs text-gray-500">${esc(account.platform)}</div></div><span class="text-gray-500">${svg('plus', 'w-4 h-4')}</span></button>`).join('');
  }

  function renderSubscriptionSelectorPopup() {
    if (!state.subscriptionSelectorGroupId || !state.data) return '';

    const group = state.data.quotaGroups.find((g) => g.id === state.subscriptionSelectorGroupId);
    if (!group) return '';

    // Get all available subscriptions
    const subscriptions = state.data.subscriptions.items || [];
    return renderer.renderSubscriptionSelector(group, subscriptions, state.subscriptionSelectorSearch);
  }

  function renderEditModal() {
    if (!state.editModalOpen || !state.editGroupId || !state.data) return '';

    const group = state.data.quotaGroups.find((g) => g.id === state.editGroupId);
    if (!group) return '';

    const modal = state.data.createModal;

    // 订阅选项
    const subscriptionOptions = modal.subscriptionOptions.map((option) => {
      const itemTone = tone(option.tone);
      const active = state.editForm.subscriptionId === option.id;
      return `<button type="button" data-act="edit-select-sub" data-edit-subscription-option="${option.id}" data-subscription-id="${option.id}" class="rounded-lg border-2 ${active ? `${itemTone.border} bg-dark-600` : 'border-dark-600 bg-dark-700/50'} p-3 hover:${itemTone.border} transition-all text-left"><div class="flex items-center gap-3"><div class="w-8 h-8 rounded-lg ${itemTone.solid} flex items-center justify-center ${itemTone.text}">${svg(option.type === 'time' ? 'clock' : 'document', 'w-4 h-4')}</div><div class="flex-1 min-w-0"><div class="flex items-center justify-between gap-2"><span class="text-white font-medium text-sm">${esc(option.name)}</span><span class="text-xs ${itemTone.soft} px-1.5 py-0.5 rounded">${esc(option.typeLabel)}</span></div><div class="text-xs text-gray-500 mt-0.5">${esc(option.description)}</div></div></div></button>`;
    }).join('');

    // 配额限制
    const quotaLimitRows = [{ key: 'daily', label: '每日限制' }, { key: 'weekly', label: '每周限制' }, { key: 'monthly', label: '每月限制' }]
      .map((item) => `<div class="flex items-center justify-between gap-3"><label class="text-xs text-gray-400 w-16">${item.label}</label><div class="relative flex-1"><input type="number" min="0" data-field="edit-${item.key}-limit" value="${state.editForm[item.key]}" class="w-full bg-dark-600 border border-dark-500 rounded-lg px-2 py-1.5 text-sm text-white focus:outline-none focus:border-accent-purple transition-all" placeholder="0 = 无限制"><span class="absolute right-2 top-1/2 -translate-y-1/2 text-xs text-gray-500">篇</span></div></div>`)
      .join('');

    // 有效期选项
    const validityOptions = modal.validityOptions.map((option) => {
      const active = state.editForm.validity === option.value;
      return `<button type="button" data-act="edit-select-validity" data-edit-validity-option="${option.value}" data-validity="${option.value}" class="rounded-lg border-2 ${active ? 'border-accent-purple bg-accent-purple/20' : 'border-dark-600 bg-dark-700/50'} p-2 text-center hover:border-accent-purple/50 transition-all"><div class="text-white font-medium text-sm">${esc(option.label)}</div><div class="text-xs text-gray-400 mt-0.5">${esc(option.description)}</div></button>`;
    }).join('');

    return `<div id="editModal" class="fixed inset-0 bg-black/80 backdrop-blur-sm z-[100] flex items-center justify-center">
      <div class="glass-panel rounded-2xl w-full max-w-lg m-4 modal-enter max-h-[90vh] overflow-y-auto">
        <div class="flex justify-between items-center p-5 border-b border-dark-600/50 sticky top-0 bg-dark-800/95 backdrop-blur z-10">
          <div><h3 class="text-lg font-bold text-white">编辑配额分组</h3><p class="text-xs text-gray-500 mt-0.5">修改分组信息</p></div>
          <button type="button" data-act="close-edit" class="text-gray-400 hover:text-white transition-colors p-1 rounded-lg hover:bg-dark-700">${svg('close', 'w-5 h-5')}</button>
        </div>
        <div class="p-5 space-y-4">
          <div class="space-y-3">
            <label class="block text-sm font-medium text-gray-300">分组名称</label>
            <input type="text" data-field="edit-group-name" value="${esc(state.editForm.groupName)}" class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-purple transition-all" placeholder="例如：公众号日常发布组">
          </div>
          <div class="space-y-3">
            <label class="block text-sm font-medium text-gray-300">分组描述</label>
            <input type="text" data-field="edit-group-desc" value="${esc(state.editForm.groupDesc)}" class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-purple transition-all" placeholder="简要描述该分组的用途">
          </div>
          <div class="space-y-3">
            <label class="block text-sm font-medium text-gray-300">订阅</label>
            <div class="grid grid-cols-1 gap-2 max-h-40 overflow-y-auto pr-1">${subscriptionOptions}</div>
          </div>
          <div class="space-y-3">
            <label class="block text-sm font-medium text-gray-300">配额限制</label>
            <div class="flex items-center gap-2"><span class="text-xs text-gray-500">启用限制</span><button type="button" data-act="edit-toggle-limit" data-edit-toggle-limit class="toggle-switch ${state.editForm.quotaLimitEnabled ? 'active' : ''}"></button></div>
            <div data-edit-quota-limit-config="" class="overflow-hidden transition-all duration-300 ease-in-out ${state.editForm.quotaLimitEnabled ? 'max-h-96 opacity-100' : 'max-h-0 opacity-0'}"><div class="pt-3 space-y-3">${quotaLimitRows}</div></div>
          </div>
          <div class="space-y-3">
            <label class="block text-sm font-medium text-gray-300">有效期</label>
            <div class="flex items-center gap-2"><span class="text-xs text-gray-500">设置有效期</span><button type="button" data-act="edit-toggle-validity" data-edit-toggle-validity class="toggle-switch ${state.editForm.validityEnabled ? 'active' : ''}"></button></div>
            <div data-edit-validity-config="" class="overflow-hidden transition-all duration-300 ease-in-out ${state.editForm.validityEnabled ? 'max-h-96 opacity-100' : 'max-h-0 opacity-0'}"><div class="pt-3 grid grid-cols-3 gap-3">${validityOptions}</div><div data-edit-custom-expiry-container class="mt-3 ${state.editForm.validity === 'custom' ? '' : 'hidden'}"><input type="date" data-field="edit-custom-expiry" value="${esc(state.editForm.customExpiryDate)}" class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-purple transition-all"></div></div>
          </div>
        </div>
        <div class="flex gap-3 p-5 border-t border-dark-600/50 sticky bottom-0 bg-dark-800/95 backdrop-blur z-10">
          <button type="button" data-act="close-edit" class="flex-1 px-4 py-2 rounded-lg border border-dark-600 text-gray-400 hover:text-white hover:border-gray-500 transition-all text-sm font-medium">取消</button>
          <button type="button" data-act="submit-edit" class="flex-1 px-4 py-2 rounded-lg bg-accent-purple hover:bg-accent-purple/80 text-white transition-all text-sm font-medium shadow-lg shadow-accent-purple/20 flex items-center justify-center gap-2">${svg('check', 'w-4 h-4')}保存</button>
        </div>
      </div>
    </div>`;
  }

  function renderCreateModal() {
    const modal = state.data.createModal;
    const selectedAccounts = state.data.createModal.accountOptions.filter((account) => state.form.selectedAccountIds.includes(account.id));

    const subscriptionOptions = modal.subscriptionOptions.map((option) => {
      const itemTone = tone(option.tone);
      const active = state.form.subscriptionId === option.id;
      return `<button type="button" data-act="select-sub" data-create-subscription-option="${option.id}" data-subscription-id="${option.id}" class="rounded-lg border-2 ${active ? `${itemTone.border} bg-dark-600` : 'border-dark-600 bg-dark-700/50'} p-3 hover:${itemTone.border} transition-all text-left"><div class="flex items-center gap-3"><div class="w-8 h-8 rounded-lg ${itemTone.solid} flex items-center justify-center ${itemTone.text}">${svg(option.type === 'time' ? 'clock' : 'document', 'w-4 h-4')}</div><div class="flex-1 min-w-0"><div class="flex items-center justify-between gap-2"><span class="text-white font-medium text-sm">${esc(option.name)}</span><span class="text-xs ${itemTone.soft} px-1.5 py-0.5 rounded">${esc(option.typeLabel)}</span></div><div class="text-xs text-gray-500 mt-0.5">${esc(option.description)}</div></div></div></button>`;
    }).join('');

    const quotaLimitRows = [{ key: 'daily', label: '每日限制' }, { key: 'weekly', label: '每周限制' }, { key: 'monthly', label: '每月限制' }]
      .map((item) => `<div class="flex items-center justify-between gap-3"><label class="text-xs text-gray-400 w-16">${item.label}</label><div class="relative flex-1"><input type="number" min="0" data-field="${item.key}-limit" value="${state.form[item.key]}" class="w-full bg-dark-600 border border-dark-500 rounded-lg px-2 py-1.5 text-sm text-white focus:outline-none focus:border-accent-purple transition-all" placeholder="0 = 无限制"><span class="absolute right-2 top-1/2 -translate-y-1/2 text-xs text-gray-500">篇</span></div></div>`)
      .join('');

    const validityOptions = modal.validityOptions.map((option) => {
      const active = state.form.validity === option.value;
      return `<button type="button" data-act="select-validity" data-create-validity-option="${option.value}" data-validity="${option.value}" class="rounded-lg border-2 ${active ? 'border-accent-purple bg-accent-purple/20' : 'border-dark-600 bg-dark-700/50'} p-2 text-center hover:border-accent-purple/50 transition-all"><div class="text-white font-medium text-sm">${esc(option.label)}</div><div class="text-xs text-gray-400 mt-0.5">${esc(option.description)}</div></button>`;
    }).join('');

    return `<div id="createModal" class="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 ${state.createModalOpen ? 'flex' : 'hidden'} items-center justify-center"><div class="glass-panel rounded-2xl w-full max-w-lg m-4 modal-enter max-h-[90vh] overflow-y-auto"><div class="flex justify-between items-center p-5 border-b border-dark-600/50 sticky top-0 bg-dark-800/95 backdrop-blur z-10"><div><h3 class="text-lg font-bold text-white">${esc(modal.title)}</h3><p class="text-xs text-gray-500 mt-0.5">${esc(modal.subtitle)}</p></div><button type="button" data-act="close-create" class="text-gray-400 hover:text-white transition-colors p-1 rounded-lg hover:bg-dark-700">${svg('close', 'w-5 h-5')}</button></div><div class="p-5 space-y-4"><div class="space-y-3"><div class="space-y-1.5"><label class="block text-sm font-medium text-gray-300">${esc(modal.groupNameLabel)} <span class="text-accent-red">*</span></label><input type="text" data-field="group-name" value="${esc(state.form.groupName)}" class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-purple transition-all" placeholder="${esc(modal.groupNamePlaceholder)}"></div><div class="space-y-1.5"><label class="block text-sm font-medium text-gray-300">${esc(modal.groupDescLabel)}</label><textarea data-field="group-desc" rows="2" class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-purple transition-all resize-none" placeholder="${esc(modal.groupDescPlaceholder)}">${esc(state.form.groupDesc)}</textarea></div></div><div class="space-y-2"><label class="block text-sm font-medium text-gray-300">${esc(modal.subscriptionLabel)} <span class="text-accent-red">*</span></label><div class="grid grid-cols-1 gap-2 max-h-40 overflow-y-auto pr-1">${subscriptionOptions}</div></div><div class="space-y-2"><label class="block text-sm font-medium text-gray-300">${esc(modal.accountLabel)}</label><div class="relative"><span class="w-4 h-4 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500">${svg('search', 'w-4 h-4')}</span><input type="text" data-field="account-search" value="${esc(state.form.accountSearch)}" class="w-full search-input rounded-lg pl-9 pr-3 py-2 text-sm text-white placeholder-gray-500 focus:outline-none" placeholder="${esc(modal.accountSearchPlaceholder)}"></div><div data-create-search-results class="${state.form.accountSearch.trim() ? '' : 'hidden'} bg-dark-700 border border-dark-600 rounded-lg max-h-32 overflow-y-auto">${renderSearchResults()}</div><div class="selected-accounts bg-dark-700/30 rounded-lg p-3 border border-dark-600/50"><div class="text-xs text-gray-500 mb-2">${esc(modal.selectedAccountsLabel)} <span data-create-selected-count class="text-accent-purple font-mono">${state.form.selectedAccountIds.length}</span> 个账号</div><div data-create-selected-accounts class="flex flex-wrap gap-2">${renderer.renderSelectedAccounts(modal, selectedAccounts)}</div></div></div><div class="space-y-3"><div class="flex items-center justify-between"><label class="block text-sm font-medium text-gray-300">${esc(modal.quotaLimitLabel)}</label><div class="flex items-center gap-2"><span class="text-xs text-gray-500">${esc(modal.quotaLimitEnabledLabel)}</span><button type="button" data-act="toggle-limit" data-create-toggle-limit class="toggle-switch ${state.form.quotaLimitEnabled ? 'active' : ''}"></button></div></div><div data-create-quota-limit-config class="overflow-hidden transition-all duration-300 ${state.form.quotaLimitEnabled ? 'space-y-2 bg-dark-700/30 rounded-lg p-3 border border-dark-600 max-h-96 opacity-100' : 'max-h-0 opacity-0'}">${quotaLimitRows}<div class="text-xs text-gray-500 bg-dark-600/30 rounded-lg p-2"><span class="text-accent-yellow">提示：</span>${esc(modal.quotaLimitHint)}</div></div></div><div class="space-y-3"><div class="flex items-center justify-between"><label class="block text-sm font-medium text-gray-300">${esc(modal.validityLabel)}</label><div class="flex items-center gap-2"><span class="text-xs text-gray-500">${esc(modal.validityEnabledLabel || '设置有效期')}</span><button type="button" data-act="toggle-validity" data-create-toggle-validity class="toggle-switch ${state.form.validityEnabled ? 'active' : ''}"></button></div></div><div data-create-validity-config class="overflow-hidden transition-all duration-300 ${state.form.validityEnabled ? 'space-y-2 max-h-96 opacity-100' : 'max-h-0 opacity-0'}"><div class="grid grid-cols-4 gap-2">${validityOptions}</div><div data-create-custom-expiry class="${state.form.validity === 'custom' ? '' : 'hidden'}"><input type="date" data-field="custom-expiry" value="${esc(state.form.customExpiryDate)}" class="w-full bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-purple transition-all"></div><div class="text-xs text-gray-500 bg-dark-700/30 rounded-lg p-2.5 border border-dark-600/50"><div class="flex items-start gap-2"><span class="w-4 h-4 text-accent-red mt-0.5">${svg('info', 'w-4 h-4')}</span><div><span class="text-gray-300 font-medium">${esc(modal.expiryNoticeTitle)}</span><span class="text-gray-400">${esc(modal.expiryNoticeBody)}</span></div></div></div></div></div></div><div class="flex gap-3 p-5 border-t border-dark-600/50 sticky bottom-0 bg-dark-800/95 backdrop-blur z-10"><button type="button" data-act="close-create" class="flex-1 px-4 py-2 rounded-lg border border-dark-600 text-gray-400 hover:text-white hover:border-gray-500 transition-all text-sm font-medium">${esc(modal.cancelLabel)}</button><button type="button" data-act="submit-create" class="flex-1 px-4 py-2 rounded-lg bg-accent-purple hover:bg-accent-purple/80 text-white transition-all text-sm font-medium shadow-lg shadow-accent-purple/20 flex items-center justify-center gap-2">${svg('edit', 'w-4 h-4')}${esc(modal.submitLabel)}</button></div></div></div>`;
  }

  function renderRenewModal() {
    const renew = state.data.renewModal[state.renewType];
    return `<div class="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 ${state.renewModalOpen ? 'flex' : 'hidden'} items-center justify-center"><div class="glass-panel rounded-2xl w-full max-w-md m-4 modal-enter"><div class="flex justify-between items-center p-6 border-b border-dark-600/50"><div><h3 class="text-xl font-bold text-white">${esc(renew.title)}</h3><p class="text-sm text-gray-500 mt-1">${esc(renew.description)}</p></div><button type="button" data-act="close-renew" class="text-gray-400 hover:text-white transition-colors">${svg('close', 'w-6 h-6')}</button></div><div class="p-6 space-y-4"><div class="grid grid-cols-2 gap-3">${renew.options.map((option) => { const itemTone = tone(state.renewType === 'time' ? 'cyan' : 'green'); const active = state.selectedRenewOptionId === option.id; return `<button type="button" data-act="select-renew-option" data-option-id="${option.id}" class="rounded-lg border-2 ${active ? `${itemTone.border} ${itemTone.solid}` : 'border-dark-600 bg-dark-700/50'} p-3 text-center hover:${itemTone.border}"><div class="text-white font-bold">${esc(option.label)}</div><div class="text-xs text-gray-400 mt-1">${esc(option.price)}</div></button>`; }).join('')}</div></div><div class="flex justify-end gap-3 p-6 border-t border-dark-600/50"><button type="button" data-act="close-renew" class="px-5 py-2.5 rounded-lg border border-dark-600 text-gray-400 hover:text-white transition-all text-sm font-medium">${esc(state.data.renewModal.cancelLabel)}</button><button type="button" data-act="confirm-renew" class="px-5 py-2.5 rounded-lg bg-accent-purple hover:bg-accent-purple/80 text-white transition-all text-sm font-medium shadow-lg shadow-accent-purple/20">${esc(state.data.renewModal.confirmLabel)}</button></div></div></div>`;
  }

  function renderDetailModal() {
    if (!state.detailModalOpen || !state.detailData) return '';
    const d = state.detailData;
    const basic = d.basicInfo || {};

    // 按组统计
    const groupRows = (d.groupStats || []).map((g) => `
      <div class="bg-dark-700/50 rounded-lg p-3 border border-dark-600">
        <div class="flex justify-between items-center">
          <div>
            <div class="text-white font-medium">${esc(g.name)}</div>
            <div class="text-xs text-gray-500">${esc(g.description || '无描述')}</div>
          </div>
          <div class="text-right">
            <div class="text-sm ${tone(g.quotaType === 'time' ? 'cyan' : 'green').text}">${esc(g.usedQuota)} / ${esc(basic.totalQuota)}</div>
            <div class="text-xs text-gray-500">已用 ${esc(g.accountsCount)} 个账号</div>
          </div>
        </div>
      </div>
    `).join('') || '<div class="text-center text-gray-500 py-4">暂无关联配额组</div>';

    // 使用记录
    const usageRows = (d.usageRecords || []).slice(0, 10).map((r) => `
      <tr class="hover:bg-dark-700/30">
        <td class="px-3 py-2 text-sm text-white">${esc(r.articleTitle)}</td>
        <td class="px-3 py-2 text-sm text-gray-400">${esc(r.platform)}</td>
        <td class="px-3 py-2 text-sm text-gray-400">${esc(r.accountName)}</td>
        <td class="px-3 py-2 text-sm">${r.targetUrl ? `<a href="${esc(r.targetUrl)}" target="_blank" class="text-accent-cyan hover:underline">查看</a>` : '<span class="text-gray-500">-</span>'}</td>
        <td class="px-3 py-2 text-sm text-gray-500">${esc(r.occurredAt ? r.occurredAt.split('T')[0] : '-')}</td>
      </tr>
    `).join('') || '<tr><td colspan="5" class="text-center text-gray-500 py-4">暂无使用记录</td></tr>';

    return `<div id="detailModal" class="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center"><div class="glass-panel rounded-2xl w-full max-w-3xl m-4 modal-enter max-h-[90vh] overflow-y-auto"><div class="flex justify-between items-center p-5 border-b border-dark-600/50 sticky top-0 bg-dark-800/95 backdrop-blur z-10"><div><h3 class="text-lg font-bold text-white">订阅卡详情</h3><p class="text-xs text-gray-500 mt-0.5">ID: ${esc(basic.id)}</p></div><button type="button" data-act="close-detail" class="text-gray-400 hover:text-white transition-colors p-1 rounded-lg hover:bg-dark-700">${svg('close', 'w-5 h-5')}</button></div><div class="p-5 space-y-6"><div class="space-y-3"><label class="block text-sm font-medium text-gray-300">卡片名称</label><div class="flex gap-3"><input type="text" id="detail-name-input" value="${esc(basic.name)}" class="flex-1 bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-accent-purple transition-all"><button type="button" data-act="save-detail-name" data-subscription-id="${esc(basic.id)}" class="px-4 py-2 rounded-lg bg-accent-purple hover:bg-accent-purple/80 text-white text-sm font-medium transition-all">保存</button></div></div><div class="grid grid-cols-3 gap-4"><div class="bg-dark-700/50 rounded-lg p-3 border border-dark-600"><div class="text-xs text-gray-500">总量</div><div class="text-xl font-bold text-white font-mono">${esc(basic.totalQuota)} 篇</div></div><div class="bg-dark-700/50 rounded-lg p-3 border border-dark-600"><div class="text-xs text-gray-500">已用</div><div class="text-xl font-bold ${tone('yellow').text} font-mono">${esc(basic.usedQuota)} 篇</div></div><div class="bg-dark-700/50 rounded-lg p-3 border border-dark-600"><div class="text-xs text-gray-500">剩余</div><div class="text-xl font-bold ${tone('green').text} font-mono">${esc(basic.remainingQuota)} 篇</div></div></div><div><div class="flex justify-between items-center mb-3"><h4 class="text-sm font-medium text-gray-300">关联配额组</h4><span class="text-xs text-gray-500">${(d.groupStats || []).length} 个</span></div><div class="space-y-2 max-h-40 overflow-y-auto">${groupRows}</div></div><div><div class="flex justify-between items-center mb-3"><h4 class="text-sm font-medium text-gray-300">使用记录</h4><span class="text-xs text-gray-500">最近 10 条</span></div><div class="overflow-x-auto"><table class="w-full text-sm"><thead class="bg-dark-700/50 text-gray-400"><tr><th class="px-3 py-2 text-left">文章</th><th class="px-3 py-2 text-left">平台</th><th class="px-3 py-2 text-left">账号</th><th class="px-3 py-2 text-left">链接</th><th class="px-3 py-2 text-left">时间</th></tr></thead><tbody class="divide-y divide-dark-600/50">${usageRows}</tbody></table></div></div></div></div></div>`;
  }

  async function loadDetailData(subscriptionId) {
    try {
      const data = await requestJson(`/api/quotas/subscriptions/${subscriptionId}/details`);
      state.detailData = data.data || data;
      state.detailLoading = false;
      render();
    } catch (error) {
      toast('加载详情失败', 'error');
      state.detailModalOpen = false;
      render();
    }
  }

  async function saveSubscriptionName(subscriptionId) {
    const input = document.getElementById('detail-name-input');
    if (!input) return;
    const newName = input.value.trim();
    if (!newName) {
      toast('名称不能为空', 'warning');
      return;
    }
    try {
      await requestJson(`/api/quotas/subscriptions/${subscriptionId}/name`, {
        method: 'PUT',
        body: JSON.stringify({ name: newName })
      });
      toast('名称已保存', 'success');
      // Update local detail state
      if (state.detailData && state.detailData.basicInfo) {
        state.detailData.basicInfo.name = newName;
      }
      // Update main subscriptions list data without re-rendering
      if (state.data && state.data.subscriptions && state.data.subscriptions.items) {
        const sub = state.data.subscriptions.items.find(s => s.id === subscriptionId);
        if (sub) {
          sub.name = newName;
        }
      }
    } catch (error) {
      toast('保存失败', 'error');
    }
  }

  function syncCreateModalDom() {
    const modal = document.getElementById('createModal');
    if (!modal || !state.createModalOpen || !state.data) {
      return;
    }

    modal.querySelectorAll('[data-create-subscription-option]').forEach((node) => {
      const option = state.data.createModal.subscriptionOptions.find((item) => item.id === node.dataset.createSubscriptionOption);
      if (!option) return;
      const itemTone = tone(option.tone);
      const active = state.form.subscriptionId === option.id;
      node.className = `rounded-lg border-2 ${active ? `${itemTone.border} bg-dark-600` : 'border-dark-600 bg-dark-700/50'} p-3 hover:${itemTone.border} transition-all text-left`;
    });

    const searchResults = modal.querySelector('[data-create-search-results]');
    if (searchResults) {
      const hasQuery = Boolean(state.form.accountSearch.trim());
      searchResults.classList.toggle('hidden', !hasQuery);
      searchResults.innerHTML = renderSearchResults();
    }

    const selectedCount = modal.querySelector('[data-create-selected-count]');
    if (selectedCount) {
      selectedCount.textContent = String(state.form.selectedAccountIds.length);
    }

    const selectedAccounts = modal.querySelector('[data-create-selected-accounts]');
    if (selectedAccounts) {
      const accounts = state.data.createModal.accountOptions.filter((account) => state.form.selectedAccountIds.includes(account.id));
      selectedAccounts.innerHTML = renderer.renderSelectedAccounts(state.data.createModal, accounts);
    }

    const quotaToggle = modal.querySelector('[data-create-toggle-limit]');
    if (quotaToggle) {
      quotaToggle.classList.toggle('active', state.form.quotaLimitEnabled);
    }

    const quotaConfig = modal.querySelector('[data-create-quota-limit-config]');
    if (quotaConfig) {
      if (state.form.quotaLimitEnabled) {
        quotaConfig.classList.remove('max-h-0', 'opacity-0');
        quotaConfig.classList.add('max-h-96', 'opacity-100', 'space-y-2', 'bg-dark-700/30', 'rounded-lg', 'p-3', 'border', 'border-dark-600');
      } else {
        quotaConfig.classList.add('max-h-0', 'opacity-0');
        quotaConfig.classList.remove('max-h-96', 'opacity-100', 'space-y-2', 'bg-dark-700/30', 'rounded-lg', 'p-3', 'border', 'border-dark-600');
      }
    }

    modal.querySelectorAll('[data-create-validity-option]').forEach((node) => {
      const active = String(state.form.validity) === node.dataset.createValidityOption;
      node.className = `rounded-lg border-2 ${active ? 'border-accent-purple bg-accent-purple/20' : 'border-dark-600 bg-dark-700/50'} p-2 text-center hover:border-accent-purple/50 transition-all`;
    });

    const customExpiry = modal.querySelector('[data-create-custom-expiry]');
    if (customExpiry) {
      customExpiry.classList.toggle('hidden', state.form.validity !== 'custom');
    }

    // Validity toggle switch
    const validityToggle = modal.querySelector('[data-create-toggle-validity]');
    if (validityToggle) {
      validityToggle.classList.toggle('active', state.form.validityEnabled);
    }

    // Validity config section
    const validityConfig = modal.querySelector('[data-create-validity-config]');
    if (validityConfig) {
      if (state.form.validityEnabled) {
        validityConfig.classList.remove('max-h-0', 'opacity-0');
        validityConfig.classList.add('max-h-96', 'opacity-100', 'space-y-2');
      } else {
        validityConfig.classList.add('max-h-0', 'opacity-0');
        validityConfig.classList.remove('max-h-96', 'opacity-100', 'space-y-2');
      }
    }
  }

  function syncEditModalDom() {
    const modal = document.getElementById('editModal');
    if (!modal || !state.editModalOpen || !state.editForm || !state.data) {
      return;
    }

    // 同步订阅选项的选中状态
    modal.querySelectorAll('[data-edit-subscription-option]').forEach((node) => {
      const option = state.data.createModal.subscriptionOptions.find((item) => item.id === node.dataset.editSubscriptionOption);
      if (!option) return;
      const itemTone = tone(option.tone);
      const active = state.editForm.subscriptionId === option.id;
      node.className = `rounded-lg border-2 ${active ? `${itemTone.border} bg-dark-600` : 'border-dark-600 bg-dark-700/50'} p-3 hover:${itemTone.border} transition-all text-left`;
    });

    // 同步配额限制开关和折叠区域
    const quotaToggle = modal.querySelector('[data-edit-toggle-limit]');
    if (quotaToggle) {
      quotaToggle.classList.toggle('active', state.editForm.quotaLimitEnabled);
    }

    const quotaConfig = modal.querySelector('[data-edit-quota-limit-config]');
    if (quotaConfig) {
      if (state.editForm.quotaLimitEnabled) {
        quotaConfig.classList.remove('max-h-0', 'opacity-0');
        quotaConfig.classList.add('max-h-96', 'opacity-100');
      } else {
        quotaConfig.classList.add('max-h-0', 'opacity-0');
        quotaConfig.classList.remove('max-h-96', 'opacity-100');
      }
    }

    // 同步有效期开关和折叠区域
    const validityToggle = modal.querySelector('[data-edit-toggle-validity]');
    if (validityToggle) {
      validityToggle.classList.toggle('active', state.editForm.validityEnabled);
    }

    const validityConfig = modal.querySelector('[data-edit-validity-config]');
    if (validityConfig) {
      if (state.editForm.validityEnabled) {
        validityConfig.classList.remove('max-h-0', 'opacity-0');
        validityConfig.classList.add('max-h-96', 'opacity-100');
      } else {
        validityConfig.classList.add('max-h-0', 'opacity-0');
        validityConfig.classList.remove('max-h-96', 'opacity-100');
      }
    }

    // 同步有效期选项的选中状态
    modal.querySelectorAll('[data-edit-validity-option]').forEach((node) => {
      const active = String(state.editForm.validity) === node.dataset.editValidityOption;
      node.className = `rounded-lg border-2 ${active ? 'border-accent-purple bg-accent-purple/20' : 'border-dark-600 bg-dark-700/50'} p-2 text-center hover:border-accent-purple/50 transition-all`;
    });

    // 同步自定义日期输入框的显示/隐藏
    const customExpiryContainer = modal.querySelector('[data-edit-custom-expiry-container]');
    if (customExpiryContainer) {
      customExpiryContainer.classList.toggle('hidden', state.editForm.validity !== 'custom');
    }
  }

  function render() {
    if (state.loading) {
      root.innerHTML = '<div class="glass-panel rounded-2xl p-6"><div class="flex items-center gap-3 text-sm text-gray-400"><div class="w-2 h-2 rounded-full bg-accent-cyan animate-pulse"></div>正在从伪后端加载配额管理数据...</div></div>';
      return;
    }
    if (!state.data) {
      root.innerHTML = '<div class="glass-panel rounded-2xl p-6 border-l-4 border-accent-red"><div class="text-sm text-accent-red">配额管理伪后端不可用，请检查接口注册。</div></div>';
      return;
    }

    const filtered = filteredGroups();
    const pageMeta = paginateGroups(filtered);
    const groups = pageMeta.items;
    const page = state.data.page;
    const pagination = state.data.pagination;
    const warnings = state.data.strategyConfig.warnings;
    const allocation = state.data.strategyConfig.allocation;

    const groupRows = groups.length
      ? groups.map((group) => renderer.renderGroupRow(group, state.dropdownGroupId, state.subscriptionSelectorGroupId)).join('')
      : `<tr><td colspan="8" class="px-6 py-10 text-center text-sm text-gray-500">${esc(page.emptyText)}</td></tr>`;

    const subscriptionsSection = `<div class="glass-panel rounded-2xl p-4 mb-8 mt-8 border-l-4 border-accent-purple"><div class="flex items-center justify-between mb-6"><div class="flex items-center gap-3"><div class="w-10 h-10 rounded-full bg-accent-purple/20 flex items-center justify-center text-accent-purple">${svg('bell', 'w-5 h-5')}</div><div><h3 class="text-lg font-semibold text-white">${esc(state.data.subscriptions.title)}</h3><p class="text-sm text-gray-400">${esc(state.data.subscriptions.subtitle)}</p></div></div><div class="flex items-center gap-2"><button type="button" data-act="scroll-subs" data-dir="left" class="p-2 rounded-lg bg-dark-700 hover:bg-dark-600 text-gray-400 hover:text-white transition-all">${svg('arrowLeft', 'w-5 h-5')}</button><button type="button" data-act="scroll-subs" data-dir="right" class="p-2 rounded-lg bg-dark-700 hover:bg-dark-600 text-gray-400 hover:text-white transition-all">${svg('arrowRight', 'w-5 h-5')}</button></div></div><div id="subscriptionContainer" class="subscription-scroll flex gap-4 pb-4">${state.data.subscriptions.items.map(renderer.renderSubscriptionCard).join('')}<div class="subscription-card glass-panel rounded-xl p-4 glow-border opacity-60 hover:opacity-100 transition-opacity cursor-pointer flex items-center justify-center min-h-[200px]"><div class="text-center"><div class="w-12 h-12 rounded-full bg-dark-700 flex items-center justify-center text-gray-500 mx-auto mb-3">${svg('plus', 'w-6 h-6')}</div><span class="text-gray-500 text-sm">${esc(state.data.subscriptions.purchaseCard.label)}</span></div></div></div></div>`;

    const strategySection = `<div class="mt-8 grid grid-cols-1 lg:grid-cols-2 gap-6"><div class="glass-panel rounded-2xl p-6 glow-border"><div class="flex justify-between items-center mb-6"><h3 class="text-lg font-semibold text-white flex items-center gap-2"><span class="${tone(allocation.iconTone).text}">${svg('spark', 'w-5 h-5')}</span>${esc(allocation.title)}</h3><button type="button" data-act="toggle-allocation-root" class="toggle-switch ${allocation.enabled ? 'active' : ''}"></button></div><div class="space-y-4">${allocation.items.map((item, index) => item.mappings ? `<div class="bg-dark-700/30 rounded-xl p-4 border border-dark-600"><div class="flex items-center justify-between mb-3"><div><div class="text-sm font-medium text-white">${esc(item.title)}</div><div class="text-xs text-gray-500 mt-1">${esc(item.description)}</div></div><button type="button" data-act="toggle-allocation-item" data-index="${index}" class="toggle-switch ${item.enabled ? 'active' : ''}"></button></div><div class="space-y-2 mt-3">${item.mappings.map((mapping) => `<div class="flex items-center gap-2 text-xs"><span class="w-16 text-gray-500">${esc(mapping.label)}</span><div class="flex-1 bg-dark-600 rounded-full h-1.5"><div class="${tone(mapping.tone).dot} h-1.5 rounded-full" style="width: ${mapping.percent}%"></div></div><span class="${tone(mapping.tone).text}">${esc(mapping.value)}</span></div>`).join('')}</div></div>` : `<div class="flex items-center justify-between p-3 bg-dark-700/30 rounded-lg"><div><div class="text-sm text-gray-300">${esc(item.title)}</div><div class="text-xs text-gray-500">${esc(item.description)}</div></div><button type="button" data-act="toggle-allocation-item" data-index="${index}" class="toggle-switch ${item.enabled ? 'active' : ''}"></button></div>`).join('')}</div></div><div class="glass-panel rounded-2xl p-6 glow-border"><div class="flex justify-between items-center mb-6"><h3 class="text-lg font-semibold text-white flex items-center gap-2"><span class="${tone(warnings.iconTone).text}">${svg('bell', 'w-5 h-5')}</span>${esc(warnings.title)}</h3><button type="button" data-act="reset-warning-rules" class="text-xs text-gray-500 hover:text-white transition-colors">${esc(warnings.resetLabel)}</button></div><div class="space-y-4">${warnings.groups.map((group, groupIndex) => `<div class="bg-dark-700/30 rounded-xl p-4 border border-dark-600"><div class="flex items-center gap-2 mb-3"><div class="w-8 h-8 rounded-lg ${tone(group.tone).solid} flex items-center justify-center ${tone(group.tone).text}">${svg(group.tone === 'cyan' ? 'clock' : 'document', 'w-4 h-4')}</div><div class="text-sm font-medium text-white">${esc(group.title)}</div></div><div class="space-y-3">${group.rules.map((rule, ruleIndex) => `<div class="flex items-center justify-between"><span class="text-xs text-gray-400">${esc(rule.label)}</span><select data-field="warning-rule" data-group-index="${groupIndex}" data-rule-index="${ruleIndex}" class="bg-dark-600 border border-dark-500 rounded px-2 py-1 text-xs text-white">${rule.options.map((option) => `<option value="${esc(option)}" ${rule.selected === option ? 'selected' : ''}>${esc(option)}</option>`).join('')}</select></div>`).join('')}</div></div>`).join('')}${warnings.notifyChannels.map((channel, index) => `<div class="flex items-center justify-between p-3 bg-dark-700/30 rounded-lg"><div class="flex items-center gap-2"><span class="text-gray-400">${svg(channel.icon, 'w-4 h-4')}</span><span class="text-sm text-gray-300">${esc(channel.label)}</span></div><button type="button" data-act="toggle-channel" data-index="${index}" class="toggle-switch ${channel.enabled ? 'active' : ''}"></button></div>`).join('')}</div><button type="button" data-act="save-strategy" class="w-full mt-6 py-2.5 rounded-lg border border-accent-purple text-accent-purple hover:bg-accent-purple hover:text-white transition-all text-sm font-medium">${esc(warnings.saveLabel)}</button></div></div>`;

    root.innerHTML = `<header class="flex justify-between items-center mb-8"><div><h1 class="text-3xl font-bold text-white mb-1">${esc(page.title)}</h1><p class="text-gray-500 text-sm">${esc(page.subtitle)}</p></div><div class="flex items-center gap-4">${renderer.renderHeaderSummary(state.data.headerSummary.items)}<button type="button" data-act="open-create" class="bg-accent-purple hover:bg-accent-purple/80 text-white px-4 py-2 rounded-lg text-sm font-medium transition-all flex items-center gap-2 shadow-lg shadow-accent-purple/20">${svg('plus', 'w-4 h-4')}${esc(page.primaryActionLabel)}</button></div></header><div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">${state.data.overviewCards.map(renderer.renderOverviewCard).join('')}</div><div class="glass-panel rounded-2xl overflow-hidden glow-border"><div class="p-4 border-b border-dark-600/50 flex flex-wrap items-center justify-between gap-4"><div class="flex items-center gap-4 flex-wrap"><div class="relative"><span class="w-4 h-4 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-500">${svg('search', 'w-4 h-4')}</span><input type="text" data-field="search" value="${esc(state.filters.search)}" placeholder="${esc(page.searchPlaceholder)}" class="bg-dark-700 border border-dark-600 rounded-lg pl-10 pr-4 py-2 text-sm text-gray-300 placeholder-gray-500 focus:outline-none focus:border-accent-purple w-64 transition-all"></div><select data-field="type" class="bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-gray-300 focus:outline-none focus:border-accent-purple">${state.data.filters.typeOptions.map((option) => `<option value="${option.value}" ${state.filters.type === option.value ? 'selected' : ''}>${esc(option.label)}</option>`).join('')}</select><select data-field="status" class="bg-dark-700 border border-dark-600 rounded-lg px-3 py-2 text-sm text-gray-300 focus:outline-none focus:border-accent-purple">${state.data.filters.statusOptions.map((option) => `<option value="${option.value}" ${state.filters.status === option.value ? 'selected' : ''}>${esc(option.label)}</option>`).join('')}</select></div><div class="flex items-center gap-3"><button type="button" data-act="export" class="text-sm text-gray-400 hover:text-white flex items-center gap-2 transition-all">${svg('document', 'w-4 h-4')}${esc(page.exportLabel)}</button></div></div><div class="overflow-x-auto quota-table-viewport"><table class="w-full text-sm text-left"><thead class="bg-dark-700/50 text-gray-400"><tr><th class="px-6 py-4 font-medium w-12"><input type="checkbox" class="checkbox-custom"></th><th class="px-6 py-4 font-medium">分组信息</th><th class="px-6 py-4 font-medium">订阅类型</th><th class="px-6 py-4 font-medium">剩余额度</th><th class="px-6 py-4 font-medium">使用进度</th><th class="px-6 py-4 font-medium">关联账号</th><th class="px-6 py-4 font-medium">状态</th><th class="px-6 py-4 font-medium text-right">操作</th></tr></thead><tbody class="divide-y divide-dark-600/50">${groupRows}</tbody></table></div><div class="px-6 py-4 border-t border-dark-600/50 flex items-center justify-between bg-dark-800/30 backdrop-blur-sm"><div class="text-sm text-gray-500">显示 <span class="text-white">${pageMeta.total ? `${pageMeta.startIndex + 1}-${pageMeta.endIndex}` : '0-0'}</span> 条，共 <span class="text-white">${pageMeta.total}</span> 条</div><div class="flex items-center gap-2"><button type="button" data-act="prev-page" class="px-3 py-1.5 rounded-lg border border-dark-600 text-gray-400 disabled:opacity-50 transition-all" ${pageMeta.currentPage <= 1 ? 'disabled' : ''}>${esc(pagination.prevLabel)}</button>${Array.from({ length: pageMeta.totalPages }, (_, index) => { const pageNumber = index + 1; return `<button type="button" data-act="go-page" data-page="${pageNumber}" class="px-3 py-1.5 rounded-lg ${pageNumber === pageMeta.currentPage ? 'bg-accent-purple text-white' : 'border border-dark-600 text-gray-400 hover:text-white hover:border-accent-purple transition-all'}">${pageNumber}</button>`; }).join('')}<button type="button" data-act="next-page" class="px-3 py-1.5 rounded-lg border border-dark-600 text-gray-400 disabled:opacity-50 transition-all" ${pageMeta.currentPage >= pageMeta.totalPages ? 'disabled' : ''}>${esc(pagination.nextLabel)}</button></div></div></div>${renderSubscriptionSelectorPopup()}${subscriptionsSection}${strategySection}${renderCreateModal()}${renderEditModal()}${renderRenewModal()}${renderDetailModal()}`;

    const container = document.getElementById('subscriptionContainer');
    if (container && container.dataset.bound !== 'true') {
      container.dataset.bound = 'true';
      container.addEventListener('wheel', (event) => {
        event.preventDefault();
        const card = container.querySelector('.subscription-card');
        const step = card ? card.offsetWidth + 16 : 360;
        container.scrollBy({ left: event.deltaY > 0 ? step : -step, behavior: 'smooth' });
      });
    }
  }

  async function loadData() {
    state.loading = true;
    render();
    try {
      const data = await requestJson('/api/mock/quotas/page-data');
      // Handle wrapped response format: {data: {...}, ok: true}
      state.data = data.data || data;
      state.initialData = clone(state.data);
      recalcSummary();
      resetForm();
    } catch (error) {
      state.data = null;
      toast('伪后端数据加载失败，请检查 /api/mock/quotas/page-data', 'error');
    } finally {
      state.loading = false;
      render();
      // Update reset times after render
      setTimeout(updateResetTimes, 100);
    }
  }

  async function createGroup() {
    if (!state.form.groupName.trim() || !state.form.subscriptionId) {
      toast('请填写必填项：分组名称和选择订阅', 'error');
      return;
    }
    const response = await requestJson('/api/mock/quotas/groups', { method: 'POST', body: JSON.stringify({ groupName: state.form.groupName, groupDesc: state.form.groupDesc, subscriptionId: state.form.subscriptionId, selectedAccountIds: state.form.selectedAccountIds, quotaLimitEnabled: state.form.quotaLimitEnabled, daily: state.form.daily, weekly: state.form.weekly, monthly: state.form.monthly, validity: state.form.validity, customExpiryDate: state.form.customExpiryDate }) });
    const result = response.data || response;
    if (result.group) {
      state.data.quotaGroups.unshift(result.group);
      recalcSummary();
      state.pagination.currentPage = 1;
    }
    state.createModalOpen = false;
    resetForm();
    render();
    toast(result.message || '创建成功', 'success');
  }

  async function deleteGroup(groupId) {
    if (!confirm('确定要删除该配额分组吗？')) {
      return;
    }
    try {
      const response = await requestJson(`/api/quotas/groups/${groupId}`, { method: 'DELETE' });
      const result = response.data || response;
      // Remove from local state
      state.data.quotaGroups = state.data.quotaGroups.filter((g) => g.id !== groupId);
      recalcSummary();
      // Adjust page if needed
      const filtered = filteredGroups();
      const totalPages = Math.max(1, Math.ceil(filtered.length / state.pagination.pageSize));
      if (state.pagination.currentPage > totalPages) {
        state.pagination.currentPage = totalPages;
      }
      render();
      toast(result.message || '已删除配额分组', 'success');
    } catch (error) {
      toast('删除失败', 'error');
    }
  }

  async function confirmRenew() {
    if (!state.selectedRenewOptionId) {
      toast('请先选择一个续期/充值选项', 'warning');
      return;
    }
    const result = await requestJson('/api/mock/quotas/renew', { method: 'POST', body: JSON.stringify({ renewType: state.renewType, targetId: state.renewTargetId, optionId: state.selectedRenewOptionId }) });
    state.renewModalOpen = false;
    state.selectedRenewOptionId = '';
    render();
    toast(result.message, 'success');
  }

  root.addEventListener('click', (event) => {
    const target = event.target.closest('[data-act]');
    if (!target) return;
    const act = target.dataset.act;
    if (act === 'open-create') { state.createModalOpen = true; render(); syncCreateModalDom(); }
    if (act === 'close-create') { state.createModalOpen = false; resetForm(); render(); }
    if (act === 'prev-page' && state.pagination.currentPage > 1) { state.pagination.currentPage -= 1; render(); }
    if (act === 'next-page') { state.pagination.currentPage += 1; render(); }
    if (act === 'go-page') { state.pagination.currentPage = Number(target.dataset.page); render(); }
    if (act === 'toggle-group-menu') { state.dropdownGroupId = state.dropdownGroupId === target.dataset.groupId ? null : target.dataset.groupId; render(); }
    if (act === 'group-menu') { state.dropdownGroupId = null; render(); toast(`已触发”${target.dataset.menuLabel}”的测试动作`, 'success'); }
    if (act === 'delete-group') { const groupId = target.dataset.groupId; deleteGroup(groupId); }
    if (act === 'edit-group') {
      const groupId = target.dataset.groupId;
      const group = state.data.quotaGroups.find((g) => g.id === groupId);
      if (group) {
        state.editGroupId = groupId;
        state.editForm = {
          groupName: group.name,
          groupDesc: group.description,
          subscriptionId: group.subscriptionId,
          quotaLimitEnabled: false,
          daily: 0,
          weekly: 0,
          monthly: 0,
          validityEnabled: false,
          validity: 30,
          customExpiryDate: '',
        };
        state.editModalOpen = true;
        render();
      }
    }
    if (act === 'close-edit') { state.editModalOpen = false; state.editGroupId = ''; state.editForm = null; render(); }
    if (act === 'edit-select-sub') { state.editForm.subscriptionId = target.dataset.subscriptionId; syncEditModalDom(); }
    if (act === 'edit-toggle-limit') { state.editForm.quotaLimitEnabled = !state.editForm.quotaLimitEnabled; syncEditModalDom(); }
    if (act === 'edit-toggle-validity') { state.editForm.validityEnabled = !state.editForm.validityEnabled; syncEditModalDom(); }
    if (act === 'edit-select-validity') {
      state.editForm.validity = target.dataset.validity === 'custom' ? 'custom' : Number(target.dataset.validity);
      if (state.editForm.validity !== 'custom') state.editForm.customExpiryDate = '';
      syncEditModalDom();
    }
    if (act === 'submit-edit') submitEditGroup();
    if (act === 'open-renew') {
      const renewType = target.dataset.renewType;
      if (renewType === 'time') {
        // 时长卡：显示续期模态框
        state.renewType = 'time';
        state.renewTargetId = target.dataset.targetId;
        state.selectedRenewOptionId = state.data.renewModal[state.renewType].options[0]?.id || '';
        state.renewModalOpen = true;
        render();
      } else {
        // 余额卡：打开详情模态框
        state.detailSubscriptionId = target.dataset.targetId;
        state.detailModalOpen = true;
        state.detailLoading = true;
        render();
        loadDetailData(state.detailSubscriptionId);
      }
    }
    if (act === 'open-detail') {
      // 点击订阅卡打开详情模态框
      state.detailSubscriptionId = target.dataset.targetId;
      state.detailModalOpen = true;
      state.detailLoading = true;
      render();
      loadDetailData(state.detailSubscriptionId);
    }
    if (act === 'close-renew') { state.renewModalOpen = false; state.selectedRenewOptionId = ''; render(); }
    if (act === 'select-renew-option') { state.selectedRenewOptionId = target.dataset.optionId; render(); }
    if (act === 'confirm-renew') confirmRenew();
    if (act === 'scroll-subs') { const container = document.getElementById('subscriptionContainer'); const card = container?.querySelector('.subscription-card'); const step = card ? card.offsetWidth + 16 : 360; container?.scrollBy({ left: target.dataset.dir === 'left' ? -step : step, behavior: 'smooth' }); }
    if (act === 'toggle-allocation-root') { state.data.strategyConfig.allocation.enabled = !state.data.strategyConfig.allocation.enabled; render(); }
    if (act === 'toggle-allocation-item') { const item = state.data.strategyConfig.allocation.items[Number(target.dataset.index)]; item.enabled = !item.enabled; render(); }
    if (act === 'toggle-channel') { const channel = state.data.strategyConfig.warnings.notifyChannels[Number(target.dataset.index)]; channel.enabled = !channel.enabled; render(); }
    if (act === 'reset-warning-rules') { state.data.strategyConfig.warnings = clone(state.initialData.strategyConfig.warnings); render(); toast('已恢复默认预警规则', 'success'); }
    if (act === 'save-strategy') toast('策略配置已保存到前端测试状态', 'success');
    if (act === 'select-sub') { state.form.subscriptionId = target.dataset.subscriptionId; syncCreateModalDom(); }
    if (act === 'add-account') { if (!state.form.selectedAccountIds.includes(target.dataset.accountId)) { state.form.selectedAccountIds.push(target.dataset.accountId); syncCreateModalDom(); } }
    if (act === 'remove-account') { state.form.selectedAccountIds = state.form.selectedAccountIds.filter((id) => id !== target.dataset.accountId); syncCreateModalDom(); }
    if (act === 'toggle-limit') { state.form.quotaLimitEnabled = !state.form.quotaLimitEnabled; syncCreateModalDom(); }
    if (act === 'toggle-validity') { state.form.validityEnabled = !state.form.validityEnabled; syncCreateModalDom(); }
    if (act === 'select-validity') { state.form.validity = target.dataset.validity === 'custom' ? 'custom' : Number(target.dataset.validity); if (state.form.validity !== 'custom') state.form.customExpiryDate = ''; syncCreateModalDom(); }
    if (act === 'submit-create') createGroup();
    if (act === 'export') toast('伪后端演示环境中已模拟导出报表', 'success');
    if (act === 'close-detail') { state.detailModalOpen = false; state.detailData = null; render(); }
    if (act === 'save-detail-name') { saveSubscriptionName(target.dataset.subscriptionId); }
    // 订阅类型选择器
    if (act === 'toggle-subscription-selector') {
      const groupId = target.dataset.groupId;
      if (state.subscriptionSelectorGroupId === groupId) {
        // 关闭选择器
        state.subscriptionSelectorGroupId = null;
        state.subscriptionSelectorSearch = '';
        render();
      } else {
        // 打开选择器
        state.subscriptionSelectorGroupId = groupId;
        state.subscriptionSelectorSearch = '';
        // 先渲染，然后定位弹窗
        render();
        // 使用 requestAnimationFrame 确保 DOM 已更新
        requestAnimationFrame(() => {
          // 重新获取触发按钮
          const newTrigger = document.querySelector(`[data-act="toggle-subscription-selector"][data-group-id="${groupId}"]`);
          positionSubscriptionSelector(newTrigger);
        });
      }
    }
    if (act === 'select-subscription') {
      const groupId = target.dataset.groupId;
      const subscriptionId = target.dataset.subscriptionId;
      switchGroupSubscription(groupId, subscriptionId);
    }
  });

  const handleField = (event) => {
    const field = event.target.dataset.field;
    if (!field) return;
    const value = event.target.value;
    if (field === 'search') { state.filters.search = value; state.pagination.currentPage = 1; render(); }
    if (field === 'type') { state.filters.type = value; state.pagination.currentPage = 1; render(); }
    if (field === 'status') { state.filters.status = value; state.pagination.currentPage = 1; render(); }
    if (field === 'group-name') state.form.groupName = value;
    if (field === 'group-desc') state.form.groupDesc = value;
    if (field === 'account-search') { state.form.accountSearch = value; syncCreateModalDom(); }
    if (field === 'daily-limit') state.form.daily = Number(value || 0);
    if (field === 'weekly-limit') state.form.weekly = Number(value || 0);
    if (field === 'monthly-limit') state.form.monthly = Number(value || 0);
    if (field === 'custom-expiry') state.form.customExpiryDate = value;
    if (field === 'subscription-search') {
      state.subscriptionSelectorSearch = value;
      // 只更新列表，不重新渲染整个弹窗
      updateSubscriptionSelectorList();
    }
    if (field === 'warning-rule') { const groupIndex = Number(event.target.dataset.groupIndex); const ruleIndex = Number(event.target.dataset.ruleIndex); state.data.strategyConfig.warnings.groups[groupIndex].rules[ruleIndex].selected = value; }
    // Edit form fields
    if (field === 'edit-group-name' && state.editForm) state.editForm.groupName = value;
    if (field === 'edit-group-desc' && state.editForm) state.editForm.groupDesc = value;
    if (field === 'edit-daily-limit' && state.editForm) state.editForm.daily = Number(value || 0);
    if (field === 'edit-weekly-limit' && state.editForm) state.editForm.weekly = Number(value || 0);
    if (field === 'edit-monthly-limit' && state.editForm) state.editForm.monthly = Number(value || 0);
    if (field === 'edit-custom-expiry' && state.editForm) state.editForm.customExpiryDate = value;
  };

  root.addEventListener('input', handleField);
  root.addEventListener('change', handleField);

  document.addEventListener('click', (event) => {
    // Close dropdown menu
    if (state.dropdownGroupId && !event.target.closest('[data-dropdown]') && !event.target.closest('[data-act="toggle-group-menu"]')) {
      state.dropdownGroupId = null;
      render();
    }
    // Close subscription selector
    if (state.subscriptionSelectorGroupId && !event.target.closest('.subscription-selector') && !event.target.closest('[data-act="toggle-subscription-selector"]')) {
      state.subscriptionSelectorGroupId = null;
      state.subscriptionSelectorSearch = '';
      render();
    }
  });

  function positionSubscriptionSelector(triggerElement) {
    const selector = document.querySelector('.subscription-selector');
    if (!selector || !triggerElement) return;

    const rect = triggerElement.getBoundingClientRect();
    const selectorRect = selector.getBoundingClientRect();

    // Position below the trigger element
    let top = rect.bottom + 8;
    let left = rect.left;

    // Adjust if would go off screen
    if (left + selectorRect.width > window.innerWidth) {
      left = window.innerWidth - selectorRect.width - 16;
    }
    if (left < 0) {
      left = 16;
    }
    if (top + selectorRect.height > window.innerHeight) {
      top = rect.top - selectorRect.height - 8;
    }
    if (top < 0) {
      top = 16;
    }

    selector.style.top = `${top}px`;
    selector.style.left = `${left}px`;
    // Show the selector after positioning
    selector.classList.remove('opacity-0', 'invisible');
  }

  function updateSubscriptionSelectorList() {
    const selector = document.querySelector('.subscription-selector');
    if (!selector || !state.subscriptionSelectorGroupId) return;

    const group = state.data.quotaGroups.find((g) => g.id === state.subscriptionSelectorGroupId);
    if (!group) return;

    const subscriptions = state.data.subscriptions.items || [];
    const searchQuery = state.subscriptionSelectorSearch;

    const filteredSubscriptions = subscriptions.filter((sub) => {
      if (!searchQuery) return true;
      const query = searchQuery.toLowerCase();
      return sub.name.toLowerCase().includes(query) || sub.typeLabel.toLowerCase().includes(query);
    });

    const listContainer = selector.querySelector('.max-h-80');
    if (!listContainer) return;

    if (filteredSubscriptions.length === 0) {
      listContainer.innerHTML = '<div class="text-center text-gray-500 text-sm py-4">暂无匹配的订阅</div>';
      return;
    }

    const itemsHtml = filteredSubscriptions.map((sub) => {
      const subTone = tone(sub.tone);
      const isSelected = sub.id === group.subscriptionId;
      return `<button type="button" data-act="select-subscription" data-group-id="${group.id}" data-subscription-id="${sub.id}" class="flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-sm transition-colors border-b border-dark-700 last:border-0 hover:bg-dark-700 ${isSelected ? 'bg-accent-purple/10' : ''}"><div class="flex min-w-0 flex-1 items-start justify-between gap-3"><div class="flex min-w-0 flex-1 flex-col items-start"><span class="inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-xs font-medium ${subTone.soft}">${svg(sub.type === 'time' ? 'clock' : 'document', 'w-3.5 h-3.5')}<span class="truncate">${esc(sub.name)}</span></span><span class="mt-1.5 w-full text-left text-xs text-gray-400">${esc(sub.typeLabel)} · ${esc(sub.remainingValue)}</span></div><div class="flex shrink-0 items-center gap-2 pt-0.5">${isSelected ? svg('check', 'w-4 h-4 text-accent-purple') : ''}</div></div></button>`;
    }).join('');

    listContainer.innerHTML = itemsHtml;
  }

  async function switchGroupSubscription(groupId, subscriptionId) {
    try {
      const response = await requestJson(`/api/quotas/groups/${groupId}/subscription`, {
        method: 'PUT',
        body: JSON.stringify({ subscriptionId }),
      });

      const result = response.data || response;

      // Update local state with returned group data
      if (result.group) {
        const index = state.data.quotaGroups.findIndex((g) => g.id === groupId);
        if (index !== -1) {
          state.data.quotaGroups[index] = result.group;
        }
      }

      state.subscriptionSelectorGroupId = null;
      state.subscriptionSelectorSearch = '';
      render();
      toast('已切换订阅', 'success');
    } catch (error) {
      toast('切换订阅失败', 'error');
    }
  }

  async function submitEditGroup() {
    if (!state.editForm.groupName.trim()) {
      toast('请填写分组名称', 'error');
      return;
    }
    if (!state.editForm.subscriptionId) {
      toast('请选择订阅', 'error');
      return;
    }

    try {
      const response = await requestJson(`/api/quotas/groups/${state.editGroupId}`, {
        method: 'PUT',
        body: JSON.stringify({
          groupName: state.editForm.groupName,
          groupDesc: state.editForm.groupDesc,
          subscriptionId: state.editForm.subscriptionId,
          quotaLimitEnabled: state.editForm.quotaLimitEnabled,
          daily: state.editForm.daily,
          weekly: state.editForm.weekly,
          monthly: state.editForm.monthly,
          validityEnabled: state.editForm.validityEnabled,
          validity: state.editForm.validity,
          customExpiryDate: state.editForm.customExpiryDate,
        }),
      });

      const result = response.data || response;

      // Update local state with returned group
      if (result.group) {
        const index = state.data.quotaGroups.findIndex((g) => g.id === state.editGroupId);
        if (index !== -1) {
          state.data.quotaGroups[index] = result.group;
        }
        recalcSummary();
      }

      state.editModalOpen = false;
      state.editGroupId = '';
      state.editForm = null;
      render();
      toast(result.message || '已保存修改', 'success');
    } catch (error) {
      toast('保存失败', 'error');
    }
  }

  // Update reset times every minute
  function updateResetTimes() {
    const resetTimeElements = document.querySelectorAll('.subscription-reset-time[data-created-at]');
    resetTimeElements.forEach((el) => {
      const createdAtStr = el.dataset.createdAt;
      if (!createdAtStr) return;
      try {
        const createdAt = new Date(createdAtStr);
        const now = new Date();
        // Calculate next reset time
        const hoursSinceCreated = (now - createdAt) / (1000 * 60 * 60);
        const periodsPassed = Math.floor(hoursSinceCreated / 24);
        const nextReset = new Date(createdAt.getTime() + 24 * 60 * 60 * 1000 * (periodsPassed + 1));
        const timeToReset = nextReset - now;
        const hours = Math.floor(timeToReset / (1000 * 60 * 60));
        const minutes = Math.floor((timeToReset % (1000 * 60 * 60)) / (1000 * 60));
        el.textContent = `下次重置: ${hours}h ${minutes}m`;
      } catch (e) {
        // Keep existing text if parsing fails
      }
    });
  }

  // Start the interval for updating reset times
  setInterval(updateResetTimes, 60000); // Update every minute

  // Handle both cases: script loaded before DOM is ready and after
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', loadData);
  } else {
    // DOM is already ready, load data immediately
    loadData();
  }
})();
