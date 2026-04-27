const TASK_QUEUE_API = '/api/publish/tasks'

const refs = {
    title: document.getElementById('taskQueuePageTitle'),
    subtitle: document.getElementById('taskQueuePageSubtitle'),
    status: document.getElementById('queueStatusBadge'),
    pause: document.getElementById('pauseBtn'),
    clear: document.getElementById('clearCompletedBtn'),
    refresh: document.getElementById('refreshQueueBtn'),
    filter: document.getElementById('taskFilterSelect'),
    cards: document.getElementById('queueSummaryCards'),
    queue: document.getElementById('taskQueueList'),
    loads: document.getElementById('platformLoadList'),
    recent: document.getElementById('recentCompletedList'),
    drawer: document.getElementById('taskDrawer'),
    drawerClose: document.getElementById('closeDrawerBtn'),
    drawerBody: document.getElementById('taskDrawerContent'),
}

const state = {
    data: null,
    paused: false,
    filter: 'all',
    selectedId: null,
    drawerOpen: false,
    timer: null,
}

const accents = {
    purple: { dot: 'bg-accent-purple', icon: 'bg-accent-purple/20 text-accent-purple', badge: 'text-accent-purple bg-accent-purple/10', text: 'text-accent-purple', glow: 'bg-accent-purple/5', bar: 'from-accent-purple to-accent-cyan' },
    cyan: { dot: 'bg-accent-cyan', icon: 'bg-accent-cyan/20 text-accent-cyan', badge: 'text-accent-cyan bg-accent-cyan/10', text: 'text-accent-cyan', glow: 'bg-accent-cyan/5', bar: 'from-accent-cyan to-accent-purple' },
    yellow: { dot: 'bg-accent-yellow', icon: 'bg-accent-yellow/20 text-accent-yellow', badge: 'text-accent-yellow bg-accent-yellow/10', text: 'text-accent-yellow', glow: 'bg-accent-yellow/5', bar: 'from-accent-yellow to-accent-orange' },
    green: { dot: 'bg-accent-green', icon: 'bg-accent-green/20 text-accent-green', badge: 'text-accent-green bg-accent-green/10', text: 'text-accent-green', glow: 'bg-accent-green/5', bar: 'from-accent-green to-accent-cyan' },
    red: { dot: 'bg-accent-red', icon: 'bg-accent-red/20 text-accent-red', badge: 'text-accent-red bg-accent-red/10', text: 'text-accent-red', glow: 'bg-accent-red/5', bar: 'from-accent-red to-accent-orange' },
    blue: { dot: 'bg-blue-500', icon: 'bg-blue-500/20 text-blue-400', badge: 'text-blue-400 bg-blue-500/10', text: 'text-blue-400', glow: 'bg-blue-500/5', bar: 'from-blue-500 to-accent-cyan' },
    gray: { dot: 'bg-gray-600', icon: 'bg-dark-700 text-gray-400', badge: 'text-gray-400 bg-dark-700', text: 'text-gray-400', glow: 'bg-dark-700/30', bar: 'from-gray-600 to-gray-500' },
}

const priorities = {
    high: { row: 'priority-high', badge: 'text-accent-red bg-accent-red/10 border-accent-red/30' },
    normal: { row: 'priority-normal', badge: 'text-accent-yellow bg-accent-yellow/10 border-accent-yellow/30' },
    low: { row: 'priority-low', badge: 'text-accent-green bg-accent-green/10 border-accent-green/30' },
}

const icons = {
    clock: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4l3 3m6-3a9 9 0 11-18 0 9 9 0 0118 0z"></path>',
    queue: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"></path>',
    success: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"></path>',
    retry: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>',
    document: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>',
    sync: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"></path>',
    warning: '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M10.29 3.86l-7.5 13A1 1 0 003.66 18h16.68a1 1 0 00.87-1.5l-7.5-13a1 1 0 00-1.74 0z"></path>',
}

const h = value => String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;')

const accent = key => accents[key] || accents.gray
const priority = key => priorities[key] || priorities.normal
const icon = key => icons[key] || icons.document

function allTasks() {
    if (!state.data) return []
    return [
        ...(state.data.tasks?.running || []),
        ...(state.data.tasks?.pending || []),
        ...(state.data.recentCompleted || []),
    ]
}

function findTask(id) {
    return allTasks().find(task => task.id === id) || null
}

function syncSelected() {
    const ids = allTasks().map(task => task.id)
    const fallback = state.data?.page?.drawerDefaultTaskId
    if (state.selectedId && ids.includes(state.selectedId)) return
    state.selectedId = ids.includes(fallback) ? fallback : (ids[0] || null)
}

function setLoading() {
    refs.subtitle.textContent = '正在加载任务队列数据...'
    refs.cards.innerHTML = Array.from({ length: 4 }).map(() => `
        <div class="glass-panel rounded-2xl p-5 glow-border animate-pulse">
            <div class="h-10 w-10 rounded-xl bg-dark-600 mb-4"></div>
            <div class="h-8 w-16 bg-dark-600 rounded mb-2"></div>
            <div class="h-4 w-24 bg-dark-600 rounded"></div>
        </div>
    `).join('')
    refs.queue.innerHTML = '<div class="text-sm text-gray-500">正在加载任务列表...</div>'
    refs.loads.innerHTML = '<div class="text-sm text-gray-500">正在加载平台负载...</div>'
    refs.recent.innerHTML = '<div class="text-sm text-gray-500">正在加载最近完成记录...</div>'
}

async function loadData() {
    setLoading()
    try {
        const response = await fetch(TASK_QUEUE_API, { cache: 'no-store' })
        if (!response.ok) throw new Error(`HTTP ${response.status}`)
        const json = await response.json()
        // Handle both wrapped and direct response formats
        state.data = json.data || json
        state.paused = Boolean(state.data.queueOverview?.status?.isPaused)
        state.filter = state.data.page?.filters?.defaultValue || 'all'
        syncSelected()
        render()
        startTick()
    } catch (error) {
        refs.subtitle.textContent = '任务队列数据加载失败'
        refs.cards.innerHTML = `<div class="glass-panel rounded-2xl p-6 lg:col-span-4 border border-accent-red/30"><div class="text-accent-red text-sm font-medium mb-2">加载失败</div><div class="text-gray-400 text-sm">${h(error.message || '未知错误')}</div></div>`
        refs.queue.innerHTML = '<div class="text-sm text-gray-500">当前没有可展示的任务数据。</div>'
        refs.loads.innerHTML = '<div class="text-sm text-gray-500">暂无平台负载信息。</div>'
        refs.recent.innerHTML = '<div class="text-sm text-gray-500">暂无最近完成记录。</div>'
    }
}

function render() {
    if (!state.data) return
    renderPage()
    renderStatus()
    renderPause()
    renderFilter()
    renderCards()
    renderQueue()
    renderLoads()
    renderRecent()
    renderDrawer()
}

function renderPage() {
    const page = state.data.page || {}
    refs.title.textContent = page.title || '任务队列'
    refs.subtitle.textContent = page.subtitle || '实时监控任务队列状态'
    document.title = page.documentTitle || 'Obsidian Publisher - 任务队列'
}

function renderStatus() {
    const status = state.data.queueOverview?.status || {}
    const key = state.paused ? 'yellow' : (status.accent || 'cyan')
    refs.status.innerHTML = `
        <div class="w-2 h-2 ${accent(key).dot} rounded-full status-dot ${state.paused ? '' : 'animate-pulse'}"></div>
        <span class="text-sm font-medium text-gray-300">${h(state.paused ? '队列已暂停' : (status.text || '队列运行中'))}</span>
        <span class="text-xs text-gray-600 font-mono">${h(status.parallelLabel || '并发')}: ${h(status.activeWorkers ?? '--')}/${h(status.maxWorkers ?? '--')}</span>
    `
}

function renderPause() {
    refs.pause.classList.remove('bg-accent-green/20', 'hover:bg-accent-green/30', 'text-accent-green', 'border-accent-green/30', 'bg-accent-yellow/20', 'hover:bg-accent-yellow/30', 'text-accent-yellow', 'border-accent-yellow/30')
    if (state.paused) {
        refs.pause.classList.add('bg-accent-green/20', 'hover:bg-accent-green/30', 'text-accent-green', 'border-accent-green/30')
        refs.pause.innerHTML = `<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"></path><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg><span>恢复队列</span>`
        return
    }
    refs.pause.classList.add('bg-accent-yellow/20', 'hover:bg-accent-yellow/30', 'text-accent-yellow', 'border-accent-yellow/30')
    refs.pause.innerHTML = `<svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 9v6m4-6v6m7-3a9 9 0 11-18 0 9 9 0 0118 0z"></path></svg><span>暂停队列</span>`
}

function renderFilter() {
    const items = state.data.page?.filters?.items || [{ value: 'all', label: '全部任务' }]
    refs.filter.innerHTML = items.map(item => `<option value="${h(item.value)}">${h(item.label)}</option>`).join('')
    refs.filter.value = state.filter
}

function renderCards() {
    const cards = state.data.queueOverview?.summaryCards || []
    refs.cards.innerHTML = cards.map(card => `
        <div class="glass-panel rounded-2xl p-5 glow-border relative overflow-hidden">
            <div class="absolute top-0 right-0 w-32 h-32 ${accent(card.accent).glow} rounded-full -mr-16 -mt-16 blur-2xl"></div>
            <div class="relative">
                <div class="flex justify-between items-start mb-4 gap-3">
                    <div class="w-10 h-10 rounded-xl ${accent(card.accent).icon} flex items-center justify-center">
                        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">${icon(card.icon)}</svg>
                    </div>
                    <span class="text-xs ${accent(card.accent).badge} px-2 py-1 rounded-full ${card.pulse ? 'animate-pulse' : ''}">${h(card.badge)}</span>
                </div>
                <div class="text-3xl font-bold text-white mb-1 font-mono">${h(card.value)}</div>
                <div class="text-sm text-gray-500">${h(card.label)}</div>
                ${Array.isArray(card.helperBadges) ? `<div class="mt-3 flex -space-x-2">${card.helperBadges.map(item => `<div class="w-6 h-6 rounded-full ${accent(item.accent).icon} border border-dark-800 flex items-center justify-center text-[10px] ${accent(item.accent).text}">${h(item.label)}</div>`).join('')}</div>` : `<div class="mt-3 text-xs ${card.helperAccent ? accent(card.helperAccent).text : 'text-gray-500'}">${h(card.helperText || '')}</div>`}
            </div>
        </div>
    `).join('')
}

function filteredGroups() {
    const match = task => state.filter === 'all' || task.taskType?.value === state.filter
    return {
        running: (state.data.tasks?.running || []).filter(match),
        pending: (state.data.tasks?.pending || []).filter(match),
    }
}

function renderQueue() {
    const groups = filteredGroups()
    const running = groups.running.map(task => {
        const p = priority(task.priority)
        const a = accent(task.platform?.accent)
        return `
            <div class="task-row ${p.row} bg-dark-700/30 rounded-xl p-4 border border-dark-600 cursor-pointer" data-task-id="${h(task.id)}">
                <div class="flex items-center gap-4 mb-3">
                    <div class="w-5 h-5 rounded-full border-2 border-accent-cyan border-t-transparent animate-spin flex-shrink-0"></div>
                    <div class="flex-1 min-w-0">
                        <div class="flex items-center gap-2 mb-1">
                            <h4 class="text-white font-medium truncate">${h(task.title)}</h4>
                            <span class="text-[10px] ${p.badge} px-1.5 py-0.5 rounded border">${h(task.priorityLabel)}</span>
                        </div>
                        <div class="flex flex-wrap items-center gap-3 text-xs text-gray-500">
                            <span class="flex items-center gap-1"><div class="w-2 h-2 rounded-full ${a.dot}"></div>${h(task.platform?.name)}</span>
                            <span>•</span>
                            <span>${h(task.taskType?.label)}</span>
                            <span>•</span>
                            <span class="font-mono text-accent-cyan">${h(task.elapsed)}</span>
                        </div>
                    </div>
                    <button class="p-2 rounded-lg hover:bg-accent-red/20 text-gray-400 hover:text-accent-red transition-all" data-action="cancel" data-task-id="${h(task.id)}" title="取消">
                        <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path></svg>
                    </button>
                </div>
                <div class="flex items-center gap-3">
                    <div class="flex-1 bg-dark-600 rounded-full h-2 overflow-hidden"><div class="progress-bar-animated h-full rounded-full" style="width: ${h(task.progress)}%"></div></div>
                    <span class="text-xs text-accent-cyan font-mono w-10 text-right">${h(task.progress)}%</span>
                </div>
                <div class="mt-2 text-xs text-gray-500">${h(task.currentStep)}</div>
            </div>
        `
    }).join('')
    const pending = groups.pending.map((task, index) => {
        const p = priority(task.priority)
        const a = accent(task.platform?.accent)
        return `
            <div class="task-row ${p.row} bg-dark-700/20 rounded-xl p-4 border border-dark-600/50 opacity-70 cursor-pointer" data-task-id="${h(task.id)}">
                <div class="flex items-center gap-4">
                    <div class="w-5 h-5 rounded-full border-2 border-dark-500 flex-shrink-0"></div>
                    <div class="flex-1 min-w-0">
                        <div class="flex items-center gap-2 mb-1">
                            <h4 class="text-gray-300 font-medium truncate">${h(task.title)}</h4>
                            <span class="text-[10px] ${p.badge} px-1.5 py-0.5 rounded border">${h(task.priorityLabel)}</span>
                        </div>
                        <div class="flex flex-wrap items-center gap-3 text-xs text-gray-500">
                            <span class="flex items-center gap-1"><div class="w-2 h-2 rounded-full ${a.dot}"></div>${h(task.platform?.name)}</span>
                            <span>•</span>
                            <span>${h(task.taskType?.label)}</span>
                            <span>•</span>
                            <span>队列位置 #${h(task.queuePosition || index + 1)}</span>
                        </div>
                    </div>
                </div>
            </div>
        `
    }).join('')
    refs.queue.innerHTML = running || pending ? `${running}${pending ? `<div class="relative pl-6 border-l-2 border-dashed border-dark-600 ml-4 space-y-3"><div class="absolute -left-[5px] top-0 w-2 h-2 rounded-full bg-accent-yellow"></div>${pending}</div>` : ''}` : '<div class="rounded-xl border border-dark-600 bg-dark-700/20 px-4 py-8 text-center text-sm text-gray-500">当前筛选条件下没有任务。</div>'
}

function renderLoads() {
    const items = state.data.platformLoads || []
    refs.loads.innerHTML = items.length ? items.map(item => `
        <div>
            <div class="flex justify-between text-xs mb-1">
                <span class="text-gray-400 flex items-center gap-1"><div class="w-2 h-2 rounded-full ${accent(item.accent).dot}"></div>${h(item.name)}</span>
                <span class="${accent(item.accent).text} font-mono">${h(item.statusText)}</span>
            </div>
            <div class="w-full bg-dark-600 rounded-full h-1.5"><div class="bg-gradient-to-r ${accent(item.accent).bar} h-1.5 rounded-full" style="width: ${h(item.usagePercent)}%"></div></div>
        </div>
    `).join('') : '<div class="text-sm text-gray-500">暂无平台负载信息。</div>'
}

function renderRecent() {
    const items = state.data.recentCompleted || []
    refs.recent.innerHTML = items.length ? items.map(item => `
        <div class="flex items-center gap-3 p-2 rounded-lg hover:bg-dark-700/50 transition-colors cursor-pointer" data-task-id="${h(item.id)}">
            <div class="w-8 h-8 rounded-full ${accent(item.result === 'failed' ? 'red' : 'green').icon} flex items-center justify-center ${accent(item.result === 'failed' ? 'red' : 'green').text} flex-shrink-0">
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">${item.result === 'failed' ? '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>' : '<path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>'}</svg>
            </div>
            <div class="flex-1 min-w-0">
                <div class="text-sm text-gray-300 truncate">${h(item.title)}</div>
                <div class="text-xs text-gray-500 flex items-center gap-2">
                    <span class="flex items-center gap-1"><div class="w-1.5 h-1.5 rounded-full ${accent(item.platform?.accent).dot}"></div>${h(item.platform?.name)}</span>
                    <span>•</span>
                    <span class="${item.result === 'failed' ? 'text-accent-red' : ''}">${h(item.resultText)}</span>
                    <span>•</span>
                    <span>${h(item.relativeTime)}</span>
                </div>
            </div>
        </div>
    `).join('') : '<div class="text-sm text-gray-500">暂无最近完成记录。</div>'
}

function renderDrawer() {
    if (!state.drawerOpen) {
        refs.drawer.classList.add('translate-x-full')
        return
    }
    const task = findTask(state.selectedId)
    if (!task) {
        refs.drawerBody.innerHTML = '<div class="text-sm text-gray-500">当前任务已不存在，请重新选择一个任务。</div>'
        refs.drawer.classList.remove('translate-x-full')
        return
    }
    const detail = task.detail || {}
    refs.drawerBody.innerHTML = `
        <div class="mb-6">
            <div class="w-12 h-12 rounded-xl ${accent(detail.accent || task.platform?.accent).icon} flex items-center justify-center ${accent(detail.accent || task.platform?.accent).text} mb-4">
                <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24" aria-hidden="true">${icon(detail.icon)}</svg>
            </div>
            <h4 class="text-lg font-medium text-white mb-2">${h(task.title)}</h4>
            <div class="flex flex-wrap items-center gap-2 text-sm">
                <span class="${accent(task.statusAccent || task.platform?.accent).badge} px-2 py-0.5 rounded">${h(task.statusText)}</span>
                <span class="text-gray-500">•</span>
                <span class="text-gray-400">ID: ${h(task.id)}</span>
            </div>
        </div>
        <div class="mb-6">
            <h5 class="text-sm font-medium text-gray-400 mb-4 uppercase tracking-wider">执行日志</h5>
            <div class="space-y-4 relative pl-4 border-l border-dark-600">${(detail.logs || []).map(log => `<div class="timeline-item relative"><div class="text-xs ${log.highlight ? 'text-accent-cyan' : 'text-gray-500'} mb-1">${h(log.time)}</div><div class="text-sm ${log.highlight ? 'text-accent-cyan' : 'text-white'} flex items-center gap-2">${log.highlight ? '<div class="w-1.5 h-1.5 rounded-full bg-accent-cyan animate-pulse"></div>' : ''}${h(log.message)}</div></div>`).join('') || '<div class="text-sm text-gray-500">暂无执行日志。</div>'}</div>
        </div>
        <div class="mb-6">
            <h5 class="text-sm font-medium text-gray-400 mb-4 uppercase tracking-wider">平台分发</h5>
            <div class="space-y-3">${(detail.dispatches || []).map(item => `<div class="flex items-center justify-between p-3 bg-dark-700/30 rounded-lg ${item.dimmed ? 'opacity-50' : ''}"><div class="flex items-center gap-2"><div class="w-2 h-2 rounded-full ${accent(item.accent).dot} ${item.pulse ? 'animate-pulse' : ''}"></div><span class="text-sm ${item.dimmed ? 'text-gray-500' : 'text-gray-300'}">${h(item.platform)}</span></div><span class="text-xs ${accent(item.accent).text}">${h(item.statusText)}</span></div>`).join('') || '<div class="text-sm text-gray-500">暂无平台分发信息。</div>'}</div>
        </div>
        <div class="flex gap-3">${(detail.actions || []).map((action, index) => `<button class="flex-1 py-2.5 rounded-lg ${action.variant === 'danger' ? 'bg-accent-red/20 text-accent-red hover:bg-accent-red/30' : action.variant === 'primary' ? 'bg-accent-cyan/20 text-accent-cyan hover:bg-accent-cyan/30' : 'bg-dark-700 text-gray-300 hover:bg-dark-600'} transition-all text-sm font-medium" data-drawer-action-index="${h(index)}">${h(action.label)}</button>`).join('')}</div>
    `
    refs.drawer.classList.remove('translate-x-full')
}

async function invokeTaskAction(task, action) {
    if (!task || !action) return
    const payload = {
        action: action.callbackName || action.callback_name || '',
        callback_name: action.callbackName || action.callback_name || '',
        ...(action.callbackPayload || action.callback_payload || {}),
    }
    try {
        const response = await fetch(`/api/publish/tasks/${encodeURIComponent(task.id)}/continue`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        })
        if (!response.ok) throw new Error(`HTTP ${response.status}`)
        await loadData()
        state.selectedId = task.id
        state.drawerOpen = true
        renderDrawer()
    } catch (error) {
        refs.drawerBody.insertAdjacentHTML('afterbegin', `<div class="mb-4 rounded-lg border border-accent-red/30 bg-accent-red/10 px-3 py-2 text-sm text-accent-red">动作执行失败：${h(error.message || 'unknown error')}</div>`)
    }
}

function startTick() {
    if (state.timer) window.clearInterval(state.timer)
    state.timer = window.setInterval(() => {
        if (!state.data || state.paused) return
        let changed = false
        state.data.tasks.running = (state.data.tasks.running || []).map(task => {
            if (task.progress >= 96) return task
            changed = true
            return { ...task, progress: Math.min(task.progress + (task.progress >= 80 ? 1 : 3), 96) }
        })
        if (changed) {
            renderQueue()
            if (state.drawerOpen) renderDrawer()
        }
    }, 2500)
}

refs.pause.addEventListener('click', () => {
    state.paused = !state.paused
    renderStatus()
    renderPause()
})

refs.clear.addEventListener('click', () => {
    if (!state.data) return
    state.data.recentCompleted = []
    syncSelected()
    renderRecent()
    renderDrawer()
})

refs.refresh.addEventListener('click', loadData)
refs.filter.addEventListener('change', event => {
    state.filter = event.target.value
    renderQueue()
})

refs.queue.addEventListener('click', event => {
    const cancelBtn = event.target.closest('[data-action="cancel"]')
    if (cancelBtn) {
        const id = cancelBtn.dataset.taskId
        if (!state.data) return
        state.data.tasks.running = (state.data.tasks.running || []).filter(task => task.id !== id)
        renderQueue()
        return
    }
    const row = event.target.closest('[data-task-id]')
    if (!row) return
    state.selectedId = row.dataset.taskId
    state.drawerOpen = true
    renderDrawer()
})

refs.recent.addEventListener('click', event => {
    const row = event.target.closest('[data-task-id]')
    if (!row) return
    state.selectedId = row.dataset.taskId
    state.drawerOpen = true
    renderDrawer()
})

refs.drawerClose.addEventListener('click', () => {
    state.drawerOpen = false
    renderDrawer()
})

refs.drawerBody.addEventListener('click', event => {
    const button = event.target.closest('[data-drawer-action-index]')
    if (!button) return
    const task = findTask(state.selectedId)
    const index = Number(button.dataset.drawerActionIndex)
    const action = task?.detail?.actions?.[index]
    invokeTaskAction(task, action)
})

document.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
        state.drawerOpen = false
        renderDrawer()
    }
})

loadData()
