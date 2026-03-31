// 侧边栏展开/收缩功能
const sidebar = document.getElementById('sidebar');
const toggleBtn = document.getElementById('toggleSidebar');
const sidebarTexts = document.querySelectorAll('.sidebar-text');
const sidebarBadges = document.querySelectorAll('.sidebar-badge');
const sidebarDivider = document.querySelector('aside .sidebar-divider');
const SIDEBAR_STORAGE_KEY = 'obsidian_publisher_sidebar_expanded';

function getMainContent() {
    return document.querySelector('main');
}

function loadSidebarState() {
    try {
        const storedValue = window.localStorage.getItem(SIDEBAR_STORAGE_KEY);
        if (storedValue === null) {
            return true;
        }
        return storedValue === 'true';
    } catch (error) {
        return true;
    }
}

function saveSidebarState(expanded) {
    try {
        window.localStorage.setItem(SIDEBAR_STORAGE_KEY, String(expanded));
    } catch (error) {
        // 浏览器禁用存储时静默降级
    }
}

function applySidebarState(expanded) {
    const mainContent = getMainContent();
    if (!sidebar || !mainContent) {
        return;
    }

    if (expanded) {
        sidebar.classList.remove('w-20');
        sidebar.classList.add('w-64');
        sidebarTexts.forEach(text => text.style.opacity = '1');
        sidebarBadges.forEach(badge => badge.style.opacity = '1');
        if (sidebarDivider) {
            sidebarDivider.style.borderColor = 'rgba(37, 37, 53, 1)';
        }
        mainContent.classList.remove('ml-20');
        mainContent.classList.add('ml-64');
    } else {
        sidebar.classList.remove('w-64');
        sidebar.classList.add('w-20');
        sidebarTexts.forEach(text => text.style.opacity = '0');
        sidebarBadges.forEach(badge => badge.style.opacity = '0');
        if (sidebarDivider) {
            sidebarDivider.style.borderColor = 'transparent';
        }
        mainContent.classList.remove('ml-64');
        mainContent.classList.add('ml-20');
    }
}

let isExpanded = loadSidebarState();

if (toggleBtn && sidebar) {
    applySidebarState(isExpanded);

    toggleBtn.addEventListener('click', () => {
        isExpanded = !isExpanded;
        applySidebarState(isExpanded);
        saveSidebarState(isExpanded);
    });
}

if (sidebar) {
    const observer = new MutationObserver(() => {
        const mainContent = getMainContent();
        if (mainContent) {
            applySidebarState(isExpanded);
        }
    });

    observer.observe(document.body, {
        childList: true,
        subtree: true,
    });
}

// 模拟实时数据更新
setInterval(() => {
    const dots = document.querySelectorAll('.status-dot');
    dots.forEach(dot => {
        dot.style.opacity = Math.random() > 0.5 ? '1' : '0.5';
    });
}, 3000);
