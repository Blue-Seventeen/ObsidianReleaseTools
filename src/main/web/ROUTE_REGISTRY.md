# 平台 Web 路由清单

本文档提供平台侧所有 HTTP 路由的完整清单，包括页面路由和 API 端点。

## 当前模板架构

- **基础模板**：`shell.html` - 包含共享脚本和 UI 组件
- **页面模板**：`workspace/*.html` - 继承自 `shell.html`，各页面的内容区域
- **组件模板**：`sidebar.html` - 共享侧边栏组件
- **统一渲染**：`console.py::_render_workspace()` - 所有页面路由使用此函数渲染

> **2026-03-29 更新**：旧模板 `console.html` 已移除，所有页面统一使用新架构。

## 路由注册模块

| 模块 | 文件 | 主要前缀 |
|-----|------|---------|
| Health | `health.py` | `/health` |
| Console | `console.py` | 页面路由 |
| Plugins | `plugins.py` | `/api/plugins` |
| Settings | `settings.py` | `/api/settings` |
| Accounts | `accounts.py` | `/api/accounts` |
| Articles | `articles.py` | `/api/articles` |
| Publish | `publish.py` | `/api/publish` |
| Messages | `messages.py` | `/api/messages` |
| Analytics | `analytics.py` | `/api/analytics`, `/api/overview` |
| Quotas | `quotas.py` | `/api/quotas` (预留) |

---

## 健康检查路由

| 方法 | 端点 | 描述 | 状态 |
|-----|-----|-----|-----|
| GET | `/health` | 服务健康检查 | ✅ 已实现 |

---

## 页面路由

所有页面路由使用 `console.html` 模板渲染，提供统一的平台控制台界面。

### 主导航

| 路由 | 标题 | 图标 |
|-----|-----|-----|
| `/`, `/overview` | 全局概览 | dashboard |
| `/articles` | 资源仓库 | archive |
| `/accounts` | 账号管理 | users |
| `/analytics` | 数据分析 | chart-bar |
| `/publish` | 任务队列 | clipboard-list |
| `/plugins` | 插件中心 | puzzle |
| `/settings` | 系统设置 | cog |

### 实用导航

| 路由 | 标题 | 图标 |
|-----|-----|-----|
| `/messages` | 消息中心 | bell |

### 详情页路由

| 路由 | 参数 |
|-----|-----|
| `/plugins/<plugin_id>` | 插件 ID |
| `/accounts/<plugin_id>/<account_id>` | 插件 ID, 账号 ID |
| `/articles/<article_id>` | 文章 ID |
| `/publish/<task_id>` | 任务 ID |
| `/messages/<message_id>` | 消息 ID |

---

## API 路由

### 插件管理 (`/api/plugins`)

| 方法 | 端点 | 描述 | 状态 |
|-----|-----|-----|-----|
| GET | `/api/plugins` | 列出所有已加载插件 | ✅ 已实现 |
| GET | `/api/plugins/<plugin_id>` | 获取单个插件详情 | ✅ 已实现 |

### 全局设置 (`/api/settings`)

| 方法 | 端点 | 描述 | 状态 |
|-----|-----|-----|-----|
| POST | `/api/settings/global` | 更新全局设置 | ✅ 已实现 |

### 账号管理 (`/api/accounts`)

| 方法 | 端点 | 描述 | 状态 |
|-----|-----|-----|-----|
| GET | `/api/accounts` | 列出所有账号 | ✅ 已实现 |
| POST | `/api/accounts` | 创建新账号 | ✅ 已实现 |
| GET | `/api/accounts/<plugin_id>/<account_id>` | 获取账号详情 | ✅ 已实现 |
| POST | `/api/accounts/<plugin_id>/<account_id>/activate` | 激活账号 | ✅ 已实现 |
| DELETE | `/api/accounts/<plugin_id>/<account_id>` | 删除账号 | ✅ 已实现 |

### 文章管理 (`/api/articles`)

| 方法 | 端点 | 描述 | 状态 |
|-----|-----|-----|-----|
| GET | `/api/articles` | 列出所有文章 | ✅ 已实现 |
| GET | `/api/articles/<article_id>` | 获取文章详情 | ✅ 已实现 |
| POST | `/api/articles/scan` | 扫描仓库中的文章 | ✅ 已实现 |
| POST | `/api/articles/metadata/write` | 写入文章元数据 | ✅ 已实现 |

### 发布管理 (`/api/publish`)

| 方法 | 端点 | 描述 | 状态 |
|-----|-----|-----|-----|
| GET | `/api/publish/tasks` | 列出发布任务 | ✅ 已实现 |
| POST | `/api/publish/tasks` | 创建发布任务 | ✅ 已实现 |
| GET | `/api/publish/tasks/<task_id>` | 获取任务详情 | ✅ 已实现 |
| POST | `/api/publish/tasks/<task_id>/challenge` | 处理挑战响应 | ✅ 已实现 |
| GET | `/api/publish/records` | 列出发布记录 | ✅ 已实现 |

### 消息管理 (`/api/messages`)

| 方法 | 端点 | 描述 | 状态 |
|-----|-----|-----|-----|
| GET | `/api/messages` | 列出所有消息 | ✅ 已实现 |
| POST | `/api/messages/poll` | 轮询插件消息 | ✅ 已实现 |
| POST | `/api/messages/ack` | 确认消息已处理 | ✅ 已实现 |
| POST | `/api/messages/action` | 触发动作回调 | ✅ 已实现 |

### 数据分析 (`/api/analytics`)

| 方法 | 端点 | 描述 | 状态 |
|-----|-----|-----|-----|
| GET | `/api/analytics/dashboard` | 获取完整仪表盘数据 | ✅ 已实现 |
| GET | `/api/analytics/period/<period>` | 获取时段分析数据 | ✅ 已实现 |
| GET | `/api/analytics/platform-performance` | 获取平台性能对比 | ✅ 已实现 |
| GET | `/api/analytics/top-content` | 获取热门内容排行 | ✅ 已实现 |
| GET | `/api/analytics/tags` | 获取标签分析 | ✅ 已实现 |
| GET | `/api/analytics/heatmap` | 获取发布热力图 | ✅ 已实现 |
| GET | `/api/overview` | 获取概览页汇总卡片 | ✅ 已实现 |

### 配额管理 (`/api/quotas`) - 预留

| 方法 | 端点 | 描述 | 状态 |
|-----|-----|-----|-----|
| GET | `/api/quotas` | 列出所有配额配置 | 🚧 预留 (501) |
| GET | `/api/quotas/<quota_id>` | 获取配额详情 | 🚧 预留 (501) |
| POST | `/api/quotas` | 创建配额配置 | 🚧 预留 (501) |
| PUT | `/api/quotas/<quota_id>` | 更新配额配置 | 🚧 预留 (501) |
| DELETE | `/api/quotas/<quota_id>` | 删除配额配置 | 🚧 预留 (501) |
| GET | `/api/quotas/usage` | 获取使用统计 | 🚧 预留 (501) |

---

## 统一响应格式

### 成功响应

```json
{
  "ok": true,
  "data": <响应数据>,
  "...": "额外字段"
}
```

### 错误响应

```json
{
  "ok": false,
  "error": {
    "message": "错误描述",
    "code": "error_code",
    "details": <额外详情>
  }
}
```

---

## HTTP 状态码使用

| 状态码 | 含义 | 使用场景 |
|-------|------|---------|
| 200 | OK | 成功 GET/PATCH 请求 |
| 201 | Created | 成功 POST 创建请求 |
| 400 | Bad Request | 请求参数错误 |
| 404 | Not Found | 资源不存在 |
| 500 | Internal Server Error | 服务器内部错误 |
| 501 | Not Implemented | 功能未实现（预留端点） |
