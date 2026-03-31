# 共享壳与页面适配器契约

## 1. 页面适配器接口契约

### PageAdapter.registerPage()

```typescript
interface PageAdapterConfig {
  // API 端点，可以是字符串或函数
  endpoint?: string | ((params: RouteParams) => string);

  // 渲染函数（必需）
  render: (pageData: PageData, routeParams: RouteParams) => Promise<void> | void;

  // 初始化函数（可选）
  init?: (pageData: PageData, routeParams: RouteParams) => Promise<void> | void;

  // 清理函数（可选）
  cleanup?: () => void;

  // 刷新函数（可选，默认重新加载）
  refresh?: () => Promise<void>;

  // 初始状态（可选）
  initialState?: Record<string, unknown>;
}

function registerPage(pageKey: string, adapter: PageAdapterConfig): void;
```

### PageAdapter.loadPage()

```typescript
interface RouteParams {
  [key: string]: string;
}

function loadPage(pageKey: string, routeParams?: RouteParams): Promise<void>;
```

## 2. 共享工具函数契约

### SharedUtils

```typescript
interface SharedUtils {
  // 安全函数
  escapeHtml(value: unknown): string;
  escapeAttr(value: unknown): string;
  pretty(value: unknown): string;

  // 格式化函数
  formatNumber(value: number): string;
  formatPercent(value: number, decimals?: number): string;
  formatRelativeTime(value: string | Date): string;
  formatFileSize(bytes: number): string;

  // UI 渲染
  pill(status: string): string;
  linkButton(href: string, label: string, variant?: string): string;
  renderTable(headers: string[], rows: TableRow[], clickable?: boolean): string;
  renderSummaryStrip(items: SummaryItem[]): string;

  // DOM 操作
  parseJsonSafe(text: string): Record<string, unknown>;
  cloneData<T>(value: T): T;
  debounce<T extends (...args: unknown[]) => void>(func: T, wait: number): T;
  throttle<T extends (...args: unknown[]) => void>(func: T, limit: number): T;
}
```

## 3. Shell UI 契约

### ShellUI

```typescript
interface ShellUI {
  // Toast
  showToast(title: string, body: string, level?: 'info' | 'error'): void;

  // Modal
  openModal(title: string, html: string): void;
  closeModal(): void;

  // Drawer
  openDrawer(title: string, html: string): void;
  closeDrawer(): void;

  // Command Palette
  registerCommands(commands: Command[]): void;
  openCommandPalette(): void;
  closeCommandPalette(): void;

  // Context
  setContext(title: string, html: string): void;
  clearContext(): void;

  // Shell Status
  updateShellStatus(status: {
    runningCount?: number;
    messageCount?: number;
  }): void;

  // 初始化
  bindEvents(): void;
}

interface Command {
  name: string;
  meta?: string;
  run: () => Promise<void> | void;
}
```

## 4. 应用辅助函数契约

### AppHelpers

```typescript
interface AppHelpers {
  api(url: string, options?: RequestInit): Promise<unknown>;
  setActions(buttons: ActionButton[]): void;
}

interface ActionButton {
  label: string;
  variant?: string;
  onClick: () => void;
}
```

## 5. DOM 结构契约

### 工作区模板必须包含

```html
<section data-page-adapter="{pageKey}">
  <div data-page-loading>...</div>
  <div data-page-error class="hidden">...</div>
  <div data-page-content></div>
</section>
```

### Shell 模板必须包含

```html
<div id="toast-layer"></div>
<div id="modal-root">...</div>
<div id="drawer-root">...</div>
<div id="command-root">...</div>
<div id="context-title"></div>
<div id="context-content"></div>
<div id="page-actions"></div>
<div id="shell-running-count"></div>
<div id="shell-message-count"></div>
```

## 6. 加载顺序契约

脚本必须按以下顺序加载：

1. shared/utils.js
2. shared/page-adapter.js
3. shared/shell-ui.js
4. shared/app-helpers.js
5. pages/renderers.js
6. app.js
