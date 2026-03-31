# 前端共享壳与页面适配器文档

## 概述

本文档描述了 Obsidian Release Tools 前端的共享壳、页面挂载机制和统一适配器的实现。

## 架构

### 目录结构

```
src/main/web/
├── templates/
│   ├── shell.html          # 共享壳模板
│   ├── sidebar.html        # 侧边栏组件
│   ├── console.html        # 旧版单一页面壳（保留兼容）
│   └── workspace/          # 各页面工作区模板
│       ├── _base.html      # 工作区基础模板
│       ├── overview.html   # 全局概览
│       ├── plugins.html    # 插件中心
│       ├── accounts.html   # 账号管理
│       ├── articles.html   # 资源仓库
│       ├── publish.html    # 任务队列
│       ├── messages.html   # 消息中心
│       ├── analytics.html  # 数据分析
│       └── settings.html   # 系统设置
└── static/
    ├── app.js              # 主应用入口
    ├── shared/             # 共享模块
    │   ├── utils.js        # 工具函数
    │   ├── page-adapter.js # 页面适配器
    │   ├── shell-ui.js     # Shell UI 交互
    │   └── app-helpers.js  # 应用辅助函数
    └── pages/              # 页面渲染器
        └── renderers.js    # 各页面渲染逻辑
```

## 核心组件

### 1. 共享壳 (shell.html)

共享壳包含：
- 侧边栏导航 (sidebar.html)
- 顶部工作区头部
- 侧边洞察面板
- Toast 通知层
- Modal 弹层
- Drawer 侧边栏
- Command Palette 命令面板

### 2. 页面适配器 (page-adapter.js)

页面适配器提供：
- 统一的页面注册机制
- API 数据归一化（兼容两种返回形态）
- 页面生命周期管理
- 加载状态和错误处理

#### 注册页面示例

```javascript
PageAdapter.registerPage('overview', {
  endpoint: '/api/overview',
  async render(pageData, routeParams) {
    // 渲染逻辑
  },
  async init(pageData, routeParams) {
    // 初始化逻辑（可选）
  },
  async cleanup() {
    // 清理逻辑（可选）
  },
});
```

### 3. 共享工具函数 (utils.js)

提供：
- HTML 转义函数
- 格式化函数（数字、时间、百分比等）
- UI 渲染辅助函数（表格、摘要条等）
- DOM 操作辅助函数

### 4. Shell UI (shell-ui.js)

提供：
- Toast 通知
- Modal 弹层管理
- Drawer 侧边栏管理
- Command Palette 命令面板
- Context Panel 侧边洞察
- Shell 状态更新

## 数据契约

### 后端 API 返回形态兼容

适配器自动兼容两种后端返回形态：

#### 形态 A: 直接返回 pageData
```json
{
  "page": {
    "title": "全局概览",
    "description": "..."
  },
  "metrics": [...],
  "stats": {...}
}
```

#### 形态 B: 包装返回
```json
{
  "ok": true,
  "data": {
    "page": {
      "title": "全局概览"
    },
    "metrics": [...]
  }
}
```

### 页面数据契约

各页面应返回以下基础结构：

```typescript
interface PageData {
  page?: {
    title: string;
    description?: string;
  };
  [key: string]: any;
}
```

## 使用指南

### 添加新页面

1. 创建工作区模板 `templates/workspace/newpage.html`
2. 在 `pages/renderers.js` 添加渲染函数
3. 在 `app.js` 注册页面适配器
4. 在 `routes/console.py` 添加路由

### 迁移现有页面

1. 将渲染逻辑从 app.js 提取到 `pages/renderers.js`
2. 使用 `PageAdapter.getPageContent(pageKey)` 获取内容容器
3. 使用 `SharedUtils` 工具函数替代内联实现
4. 使用 `ShellUI` 替代直接的 DOM 操作
