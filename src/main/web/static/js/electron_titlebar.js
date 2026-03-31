/**
 * Electron Custom Title Bar
 * A custom title bar that matches the app's dark theme
 */

(() => {
    // Only run in Electron environment
    if (!window.electronAPI || !window.electronAPI.isElectron) {
        return;
    }

    // Inject title bar HTML
    function injectTitleBar() {
        const titleBar = document.createElement('div');
        titleBar.id = 'electron-titlebar';
        titleBar.className = 'electron-titlebar';
        titleBar.innerHTML = `
            <div class="titlebar-drag-region">
                <div class="titlebar-icon">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
                        <path d="M12 2L2 7l10 5 10-5-10-5z"/>
                        <path d="M2 17l10 5 10-5"/>
                        <path d="M2 12l10 5 10-5"/>
                    </svg>
                </div>
                <span class="titlebar-title">Obsidian Publisher</span>
            </div>
            <div class="titlebar-controls">
                <button class="titlebar-button minimize-btn" data-action="minimize" title="最小化">
                    <svg width="12" height="12" viewBox="0 0 12 12">
                        <rect x="0" y="5" width="12" height="2" fill="currentColor"/>
                    </svg>
                </button>
                <button class="titlebar-button maximize-btn" data-action="maximize" title="最大化">
                    <svg width="12" height="12" viewBox="0 0 12 12">
                        <rect x="1" y="1" width="10" height="10" fill="none" stroke="currentColor" stroke-width="1.5"/>
                    </svg>
                </button>
                <button class="titlebar-button close-btn" data-action="close" title="关闭">
                    <svg width="12" height="12" viewBox="0 0 12 12">
                        <path d="M1 1L11 11M11 1L1 11" stroke="currentColor" stroke-width="1.5"/>
                    </svg>
                </button>
            </div>
        `;

        // Add CSS
        const style = document.createElement('style');
        style.textContent = `
            /* Title bar */
            .electron-titlebar {
                position: fixed;
                top: 0;
                left: 0;
                right: 0;
                height: 27px;
                background: linear-gradient(to bottom, #1a1a2e 0%, #0d0d14 100%);
                border-bottom: 1px solid rgba(139, 92, 246, 0.1);
                display: flex;
                align-items: center;
                justify-content: space-between;
                z-index: 10000;
                -webkit-app-region: drag;
                user-select: none;
            }

            .titlebar-drag-region {
                display: flex;
                align-items: center;
                gap: 8px;
                padding-left: 12px;
                flex: 1;
                -webkit-app-region: drag;
            }

            .titlebar-icon {
                display: flex;
                align-items: center;
                justify-content: center;
                width: 24px;
                height: 24px;
                color: #8b5cf6;
            }

            .titlebar-title {
                font-size: 13px;
                font-weight: 500;
                color: #e5e7eb;
                letter-spacing: 0.01em;
            }

            .titlebar-controls {
                display: flex;
                height: 100%;
                -webkit-app-region: no-drag;
            }

            .titlebar-button {
                width: 46px;
                height: 100%;
                border: none;
                background: transparent;
                cursor: pointer;
                display: flex;
                align-items: center;
                justify-content: center;
                color: #9ca3af;
                transition: all 0.15s ease;
            }

            .titlebar-button:hover {
                background: rgba(255, 255, 255, 0.05);
                color: #e5e7eb;
            }

            .titlebar-button:active {
                background: rgba(255, 255, 255, 0.08);
            }

            .close-btn:hover {
                background: #ef4444;
                color: white;
            }

            .close-btn:active {
                background: #dc2626;
            }

            /* Update maximize button icon when maximized */
            .maximize-btn.maximized svg {
                display: none;
            }

            .maximize-btn.maximized {
                position: relative;
            }

            .maximize-btn.maximized::after {
                content: '';
                position: absolute;
                width: 10px;
                height: 10px;
                border: 1.5px solid currentColor;
                border-top-width: 3px;
                border-left-width: 3px;
            }
        `;

        document.head.appendChild(style);
        document.body.classList.add('electron-app');
        document.body.insertBefore(titleBar, document.body.firstChild);

        // Wait for DOM to settle, then adjust layout
        requestAnimationFrame(() => {
            // Adjust sidebar - it has id="sidebar" and is fixed positioned
            const sidebar = document.getElementById('sidebar');
            if (sidebar) {
                sidebar.style.paddingTop = '27px';
            }

            // Adjust main content area - it has class "ml-64" (margin-left for sidebar)
            const mainContent = document.querySelector('main.ml-64, main[class*="ml-"]');
            if (mainContent) {
                mainContent.style.paddingTop = '27px';
            }
        });
    }

    // Handle window controls
    function setupWindowControls() {
        const minimizeBtn = document.querySelector('.minimize-btn');
        const maximizeBtn = document.querySelector('.maximize-btn');
        const closeBtn = document.querySelector('.close-btn');

        minimizeBtn?.addEventListener('click', () => {
            window.electronAPI.windowMinimize();
        });

        maximizeBtn?.addEventListener('click', async () => {
            await window.electronAPI.windowMaximize();
            updateMaximizeButton();
        });

        closeBtn?.addEventListener('click', () => {
            window.electronAPI.windowClose();
        });
    }

    // Update maximize button state
    async function updateMaximizeButton() {
        const maximizeBtn = document.querySelector('.maximize-btn');
        if (maximizeBtn) {
            const isMaximized = await window.electronAPI.windowIsMaximized();
            maximizeBtn.classList.toggle('maximized', isMaximized);
        }
    }

    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => {
            injectTitleBar();
            setupWindowControls();
            updateMaximizeButton();
        });
    } else {
        injectTitleBar();
        setupWindowControls();
        updateMaximizeButton();
    }
})();
