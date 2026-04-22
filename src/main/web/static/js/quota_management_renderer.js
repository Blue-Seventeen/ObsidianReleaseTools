(function () {
  const icons = {
    plus: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"></path>',
    search: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z"></path>',
    bolt: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"></path>',
    clock: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path>',
    document: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>',
    edit: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"></path>',
    renew: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>',
    recharge: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6v6m0 0v6m0-6h6m-6 0H6"></path>',
    menu: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 5v.01M12 12v.01M12 19v.01M12 6a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2zm0 7a1 1 0 110-2 1 1 0 010 2z"></path>',
    bell: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"></path>',
    mail: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z"></path>',
    close: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>',
    arrowLeft: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 19l-7-7 7-7"></path>',
    arrowRight: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path>',
    info: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path>',
    spark: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"></path>',
    trash: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>',
    check: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>',
    chevronDown: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path>',
  };

  const tones = {
    purple: { text: 'text-accent-purple', soft: 'bg-accent-purple/10 text-accent-purple', solid: 'bg-accent-purple/20', border: 'border-accent-purple/30', dot: 'bg-accent-purple', gradient: 'from-accent-purple to-accent-cyan' },
    cyan: { text: 'text-accent-cyan', soft: 'bg-accent-cyan/10 text-accent-cyan', solid: 'bg-accent-cyan/20', border: 'border-accent-cyan/30', dot: 'bg-accent-cyan', gradient: 'from-accent-cyan to-accent-purple' },
    green: { text: 'text-accent-green', soft: 'bg-accent-green/10 text-accent-green', solid: 'bg-accent-green/20', border: 'border-accent-green/30', dot: 'bg-accent-green', gradient: 'from-accent-green to-accent-cyan' },
    yellow: { text: 'text-accent-yellow', soft: 'bg-accent-yellow/10 text-accent-yellow', solid: 'bg-accent-yellow/20', border: 'border-accent-yellow/30', dot: 'bg-accent-yellow', gradient: 'from-accent-yellow to-accent-orange' },
    red: { text: 'text-accent-red', soft: 'bg-accent-red/10 text-accent-red', solid: 'bg-accent-red/20', border: 'border-accent-red/30', dot: 'bg-accent-red', gradient: 'from-accent-red to-accent-orange' },
    orange: { text: 'text-accent-orange', soft: 'bg-accent-orange/10 text-accent-orange', solid: 'bg-accent-orange/20', border: 'border-accent-orange/30', dot: 'bg-accent-orange', gradient: 'from-accent-orange to-accent-yellow' },
    pink: { text: 'text-accent-pink', soft: 'bg-accent-pink/10 text-accent-pink', solid: 'bg-accent-pink/20', border: 'border-accent-pink/30', dot: 'bg-accent-pink', gradient: 'from-accent-pink to-accent-purple' },
    default: { text: 'text-gray-400', soft: 'bg-dark-600 text-gray-300', solid: 'bg-dark-700', border: 'border-dark-600', dot: 'bg-gray-500', gradient: 'from-dark-600 to-dark-500' },
  };

  function tone(key) {
    return tones[key] || tones.default;
  }

  function esc(value) {
    return String(value ?? '')
      .replaceAll('&', '&amp;')
      .replaceAll('<', '&lt;')
      .replaceAll('>', '&gt;')
      .replaceAll('"', '&quot;')
      .replaceAll("'", '&#39;');
  }

  function svg(iconName, klass = 'w-5 h-5') {
    return `<svg class="${klass}" fill="none" stroke="currentColor" viewBox="0 0 24 24">${icons[iconName] || icons.document}</svg>`;
  }

  function renderHeaderSummary(items) {
    return `<div class="glass-panel rounded-lg px-4 py-2 flex items-center gap-4">${items.map((item, index) => {
      const itemTone = tone(item.tone);
      return `<div class="flex items-center gap-2"><div class="w-2 h-2 ${itemTone.dot} rounded-full status-dot ${item.pulse ? 'animate-pulse' : ''} ${item.tone === 'yellow' ? 'warning-pulse' : ''}"></div><span class="text-sm font-medium ${item.tone === 'yellow' ? itemTone.text : 'text-gray-300'}">${esc(item.label)}</span></div>${index < items.length - 1 ? '<div class="h-4 w-px bg-dark-600"></div>' : ''}`;
    }).join('')}</div>`;
  }

  function renderOverviewCard(card) {
    const cardTone = tone(card.tone);
    const hasProgress = typeof card.progressPercent === 'number';
    const hasDetails = Array.isArray(card.details) && card.details.length > 0;

    let contentHtml = '';
    if (hasProgress) {
      contentHtml = `<div class="w-full bg-dark-700 rounded-full h-2 mb-2"><div class="bg-gradient-to-r ${cardTone.gradient} h-2 rounded-full progress-pulse" style="width: ${card.progressPercent}%"></div></div><div class="flex justify-between text-xs text-gray-500"><span>${esc(card.progressLeftText || '')}</span><span class="${cardTone.text}">${esc(card.progressRightText || '')}</span></div>`;
    } else if (hasDetails) {
      contentHtml = `<div class="space-y-2">${card.details.map((detail) => `<div class="flex justify-between text-sm"><span class="text-gray-400">${esc(detail.label)}</span><span class="${tone(detail.tone).text} font-mono">${esc(detail.value)}</span></div>`).join('')}</div>`;
    }

    return `<div class="glass-panel rounded-2xl p-6 glow-border quota-card"><div class="flex items-center justify-between mb-4"><div class="flex items-center gap-3"><div class="w-12 h-12 rounded-xl ${cardTone.solid} flex items-center justify-center ${cardTone.text}">${svg(card.icon, 'w-6 h-6')}</div><div><div class="text-sm text-gray-400">${esc(card.title)}</div><div class="text-2xl font-bold text-white font-mono">${esc(card.value)}</div></div></div><div class="text-right"><div class="text-xs text-gray-500">${esc(card.sideLabel || '')}</div><div class="text-lg font-mono ${cardTone.text}">${esc(card.sideValue || '')}</div></div></div>${contentHtml}</div>`;
  }

  function renderGroupRow(group, dropdownGroupId, subscriptionSelectorGroupId) {
    const itemTone = tone(group.tone);
    const statusTone = tone(group.statusTone);
    const menuOpen = dropdownGroupId === group.id;
    const selectorOpen = subscriptionSelectorGroupId === group.id;
    // 关联账号：如果没有账号或账号数据无效则显示 --
    const validAccounts = (group.accounts || []).filter((account) => account.id && account.name);
    const hasValidAccounts = validAccounts.length > 0;
    const accounts = hasValidAccounts
      ? `<div class="flex -space-x-2">${validAccounts.slice(0, 3).map((account) => `<div class="w-8 h-8 rounded-full ${tone(account.tone || 'green').dot} flex items-center justify-center text-white text-xs border-2 border-dark-800">${esc(account.avatar || account.name?.[0] || '?')}</div>`).join('')}${group.extraAccountCount > 0 ? `<div class="w-8 h-8 rounded-full bg-dark-600 flex items-center justify-center text-gray-400 text-xs border-2 border-dark-800">+${group.extraAccountCount}</div>` : ''}</div>`
      : '<span class="text-sm text-gray-500">--</span>';

    // 订阅类型列：显示订阅名称，点击可切换
    const subscriptionLabel = group.subscriptionName || group.quotaTypeLabel;
    const subscriptionCell = `<div class="relative"><button type="button" data-act="toggle-subscription-selector" data-group-id="${group.id}" class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium ${group.quotaType === 'time' ? 'quota-type-time' : 'quota-type-balance'} cursor-pointer hover:opacity-80 transition-opacity">${svg(group.icon, 'w-3 h-3 mr-1')}${esc(subscriptionLabel)}${svg('chevronDown', 'w-3 h-3 ml-0.5')}</button></div>`;

    return `<tr class="group hover:bg-dark-700/30 transition-all"><td class="px-6 py-4"><input type="checkbox" class="checkbox-custom"></td><td class="px-6 py-4"><div class="flex items-center gap-3"><div class="w-10 h-10 rounded-lg ${itemTone.solid} flex items-center justify-center ${itemTone.text}">${svg(group.icon, 'w-5 h-5')}</div><div><div class="text-white font-medium">${esc(group.name)}</div><div class="text-xs text-gray-500">${esc(group.description)}</div></div></div></td><td class="px-6 py-4">${subscriptionCell}</td><td class="px-6 py-4"><div class="text-white font-mono text-lg">${esc(group.remainingValue)}</div><div class="text-xs ${group.statusTone === 'yellow' || group.statusTone === 'red' ? statusTone.text : 'text-gray-500'}">${esc(group.remainingHint)}</div></td><td class="px-6 py-4"><div class="w-full bg-dark-700 rounded-full h-2 mb-1"><div class="${tone(group.progressTone).dot} h-2 rounded-full" style="width: ${group.progressPercent}%"></div></div><div class="text-xs ${tone(group.progressTone).text}">${esc(group.progressText)}</div></td><td class="px-6 py-4">${accounts}</td><td class="px-6 py-4"><span class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium ${statusTone.soft}"><span class="w-1.5 h-1.5 ${statusTone.dot} rounded-full ${group.status !== 'active' ? 'animate-pulse' : ''}"></span>${esc(group.statusLabel)}</span></td><td class="px-6 py-4 text-right"><div class="flex items-center justify-end gap-2 opacity-0 group-hover:opacity-100 transition-opacity"><button type="button" data-act="edit-group" data-group-id="${group.id}" class="p-2 rounded-lg hover:bg-dark-600 text-gray-400 hover:text-white transition-all" title="编辑">${svg('edit', 'w-4 h-4')}</button><button type="button" data-act="delete-group" data-group-id="${group.id}" class="p-2 rounded-lg hover:bg-accent-red/20 text-gray-400 hover:text-accent-red transition-all" title="删除">${svg('trash', 'w-4 h-4')}</button><div class="relative"><button type="button" data-act="toggle-group-menu" data-group-id="${group.id}" class="p-2 rounded-lg hover:bg-dark-600 text-gray-400 hover:text-white transition-all">${svg('menu', 'w-4 h-4')}</button><div class="dropdown-menu ${menuOpen ? '' : 'hidden'} absolute right-0 mt-2 w-48 bg-dark-700 border border-dark-600 rounded-lg shadow-xl z-50" data-dropdown="${group.id}">${group.menuActions.map((item) => `<button type="button" data-act="group-menu" data-group-id="${group.id}" data-menu-label="${esc(item.label)}" class="w-full text-left px-4 py-2 text-sm ${item.tone === 'red' ? 'text-accent-red hover:text-accent-red' : 'text-gray-300 hover:text-white'} hover:bg-dark-600">${esc(item.label)}</button>`).join('')}</div></div></div></td></tr>`;
  }

  function renderSubscriptionSelector(group, subscriptions, searchQuery) {
    const filteredSubscriptions = subscriptions.filter((sub) => {
      if (!searchQuery) return true;
      const query = searchQuery.toLowerCase();
      return sub.name.toLowerCase().includes(query) || sub.typeLabel.toLowerCase().includes(query);
    });

    const itemsHtml = filteredSubscriptions.map((sub) => {
      const subTone = tone(sub.tone);
      const isSelected = sub.id === group.subscriptionId;
      return `<button type="button" data-act="select-subscription" data-group-id="${group.id}" data-subscription-id="${sub.id}" class="flex w-full items-center justify-between rounded-lg px-3 py-2.5 text-sm transition-colors border-b border-dark-700 last:border-0 hover:bg-dark-700 ${isSelected ? 'bg-accent-purple/10' : ''}"><div class="flex min-w-0 flex-1 items-start justify-between gap-3"><div class="flex min-w-0 flex-1 flex-col items-start"><span class="inline-flex items-center gap-1.5 rounded-md px-2 py-0.5 text-xs font-medium ${subTone.soft}">${svg(sub.type === 'time' ? 'clock' : 'document', 'w-3.5 h-3.5')}<span class="truncate">${esc(sub.name)}</span></span><span class="mt-1.5 w-full text-left text-xs text-gray-400">${esc(sub.typeLabel)} · ${esc(sub.remainingValue)}</span></div><div class="flex shrink-0 items-center gap-2 pt-0.5">${isSelected ? svg('check', 'w-4 h-4 text-accent-purple') : ''}</div></div></button>`;
    }).join('');

    return `<div class="subscription-selector fixed z-[100000020] w-80 overflow-hidden rounded-xl bg-dark-800 border border-dark-600 shadow-xl opacity-0 invisible transition-opacity duration-150" style="pointer-events: auto; top: -9999px; left: -9999px;"><div class="border-b border-dark-700 p-2"><div class="relative">${svg('search', 'w-4 h-4 absolute left-2.5 top-1/2 -translate-y-1/2 text-gray-400')}<input type="text" data-field="subscription-search" value="${esc(searchQuery)}" class="w-full rounded-lg border border-dark-600 bg-dark-700 py-1.5 pl-8 pr-3 text-sm text-white placeholder-gray-500 outline-none focus:border-accent-purple" placeholder="搜索订阅..."></div></div><div class="max-h-80 overflow-y-auto p-1.5">${itemsHtml || '<div class="text-center text-gray-500 text-sm py-4">暂无匹配的订阅</div>'}</div></div>`;
  }

  function renderSubscriptionCard(item) {
    const itemTone = tone(item.tone);
    const statusTone = tone(item.statusTone);
    const progressTone = tone(item.progressTone);
    const createdAtAttr = item.createdAt ? `data-created-at="${esc(item.createdAt)}"` : '';
    // Make entire card clickable to open detail modal
    return `<div class="subscription-card glass-panel rounded-xl p-4 glow-border cursor-pointer hover:border-accent-purple/50 transition-all" data-act="open-detail" data-target-id="${item.id}"><div class="flex items-start justify-between mb-3"><div class="flex items-center gap-3"><div class="w-10 h-10 rounded-lg ${itemTone.solid} flex items-center justify-center ${itemTone.text}">${svg(item.type === 'time' ? 'clock' : 'document', 'w-5 h-5')}</div><div><div class="text-white font-medium text-sm">${esc(item.name)}</div><div class="text-xs ${itemTone.text}">${esc(item.typeLabel)}</div></div></div><span class="px-2 py-0.5 rounded-full ${statusTone.soft} text-xs font-medium">${esc(item.statusLabel)}</span></div><div class="space-y-4"><div class="flex justify-between items-center"><span class="text-sm text-gray-400">${esc(item.remainingLabel)}</span><span class="text-2xl font-bold text-white font-mono">${esc(item.remainingValue)}</span></div><div class="space-y-2"><div class="flex justify-between text-sm"><span class="text-gray-400">${esc(item.metricLabel)}</span><span class="${itemTone.text} font-mono">${esc(item.metricValue)}</span></div><div class="w-full bg-dark-700 rounded-full h-2.5"><div class="bg-gradient-to-r ${progressTone.gradient} h-2.5 rounded-full ${item.progressTone !== 'red' ? 'progress-pulse' : ''}" style="width: ${item.progressPercent}%"></div></div><div class="flex justify-between text-xs text-gray-500"><span class="${progressTone.text}">${esc(item.progressLeftText)}</span><span>${esc(item.progressRightText)}</span></div></div><div class="pt-2 border-t border-dark-600/50 flex justify-between items-center"><span class="text-xs text-gray-500 subscription-reset-time" ${createdAtAttr}>${esc(item.footerHint)}</span><button type="button" data-act="open-renew" data-renew-type="${item.type}" data-target-id="${item.id}" class="text-xs ${itemTone.text} hover:text-white transition-colors">${esc(item.footerActionLabel)}</button></div></div></div>`;
  }

  function renderSelectedAccounts(modal, selectedAccounts) {
    if (selectedAccounts.length === 0) {
      return `<span class="text-xs text-gray-500 italic">${esc(modal.selectedAccountsEmptyText)}</span>`;
    }
    return selectedAccounts.map((account) => `<div class="account-tag flex items-center gap-1.5 px-2 py-1 rounded-lg ${tone(account.tone).solid} ${tone(account.tone).text} text-xs border ${tone(account.tone).border}"><span class="w-5 h-5 rounded-full ${tone(account.tone).dot} flex items-center justify-center text-white text-xs">${esc(account.avatar)}</span><span class="truncate max-w-[80px]">${esc(account.name)}</span><button type="button" data-act="remove-account" data-account-id="${account.id}" class="hover:text-white ml-1">${svg('close', 'w-3 h-3')}</button></div>`).join('');
  }

  window.quotaManagementRenderer = {
    esc,
    tone,
    svg,
    icons,
    renderHeaderSummary,
    renderOverviewCard,
    renderGroupRow,
    renderSubscriptionCard,
    renderSelectedAccounts,
    renderSubscriptionSelector,
  };
})();
