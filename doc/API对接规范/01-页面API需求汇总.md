# 页面 API 需求汇总

> 版本：v1.0
> 更新时间：2026-03-29

---

## 页面对接清单

| 页面 | 优先级 | API 端点 | 复杂度 | 状态 |
|-----|-------|----------|--------|------|
| 全局概览 | P0 | `/api/mock/overview/page-data` | ⭐ | 待对接 |
| 插件管理 | P0 | `/api/plugins/page-data` | ⭐⭐ | 待对接 |
| 账号管理 | P0 | `/api/accounts/page-data` | ⭐⭐⭐ | 待对接 |
| 资源仓库 | P0 | `/api/mock/resource-repository/page-data` | ⭐⭐ | 待对接 |
| 任务队列 | P0 | `/api/publish/tasks` | ⭐⭐ | 待对接 |
| 消息中心 | P1 | `/api/messages` | ⭐ | 待对接 |
| 数据分析 | P1 | `/api/mock/data-analysis` | ⭐ | 待对接 |
| 系统设置 | P1 | `/api/settings/page-data` | ⭐⭐ | 待对接 |
| 配额管理 | P2 | `/api/quotas/page-data` | ⭐⭐ | 待对接 |

---

## 1. 全局概览 (Overview)

### 前端期望

**文件**: `global_overview_workspace.js`
**API 端点**: `/api/mock/overview/page-data`
**HTTP 方法**: GET

### 响应格式

```json
{
  "ok": true,
  "data": {
    "page": {
      "title": "全局概览",
      "description": "系统运行状态与核心指标一览",
      "systemStatus": {
        "label": "系统正常运行",
        "tone": "success",
        "version": "v1.0.0"
      }
    },
    "metrics": [
      {
        "id": "published",
        "label": "已发布文章",
        "value": "128",
        "suffix": "篇",
        "tag": "本月",
        "icon": "document",
        "accent": "purple",
        "trend": {
          "type": "up",
          "label": "较上月 +18%"
        }
      }
    ],
    "platformSection": {
      "title": "平台状态",
      "actionText": "查看全部",
      "items": [...]
    },
    "activitySection": {
      "title": "最近动态",
      "actionText": "查看消息",
      "items": [...]
    },
    "sidebar": {
      "unreadMessageCount": 0
    },
    "meta": {
      "refreshIntervalMs": 30000,
      "frozenAt": "P4-L3",
      "schemaVersion": "1.0.0"
    }
  }
}
```

### 后端实现位置

- **路由文件**: `src/main/web/routes/console.py`
- **函数**: `api_overview_page_data()`
- **当前状态**: ✅ 已实现，返回 mock 数据

### 对接任务

- [ ] 验证响应格式符合 V1 Contract
- [ ] 确认 metrics 数据来源（AnalyticsService）
- [ ] 测试前端渲染正确

---

## 2. 插件管理 (Plugins)

### 前端期望

**文件**: `plugin_management_workspace.html`
**API 端点**: `/api/plugins/page-data`
**HTTP 方法**: GET

### 响应格式

```json
{
  "ok": true,
  "data": {
    "page": {
      "title": "插件管理",
      "subtitle": "安装、配置和管理发布插件",
      "installLocalLabel": "安装本地插件",
      "checkUpdateLabel": "检查更新",
      "emptyText": "未找到匹配的插件",
      "loadMoreLabel": "加载更多"
    },
    "summary": {
      "runningCount": 5,
      "pendingUpdateCount": 2,
      "issueCount": 0
    },
    "installedSection": {
      "title": "已安装插件",
      "issueLabelTemplate": "{count} 个问题",
      "cards": [...]
    },
    "marketplaceSection": {
      "title": "插件市场",
      "searchPlaceholder": "搜索插件名称、标签...",
      "sortOptions": [...],
      "categories": [...],
      "initialVisibleCount": 6,
      "cards": [...]
    },
    "pluginConfigs": {...}
  }
}
```

### 附加 API 端点

| 端点 | 方法 | 说明 |
|-----|------|------|
| `/api/plugins/refresh` | POST | 刷新插件列表 |
| `/api/plugins/<id>/enable` | POST | 启用插件 |
| `/api/plugins/<id>/disable` | POST | 禁用插件 |
| `/api/plugins/install` | POST | 安装插件 |
| `/api/plugins/uninstall` | POST | 卸载插件 |

### 后端实现位置

- **路由文件**: `src/main/web/routes/plugins.py`
- **服务**: `PluginManagerService`
- **当前状态**: ✅ 已实现

### 对接任务

- [ ] 验证 `/api/plugins/page-data` 返回格式
- [ ] 确认安装/卸载 API 可用性
- [ ] 测试插件切换功能

---

## 3. 账号管理 (Accounts)

### 前端期望

**文件**: `account_management_workspace.js`
**API 端点**: `/api/accounts/page-data`
**HTTP 方法**: GET

### 响应格式

```json
{
  "ok": true,
  "data": {
    "page": {
      "title": "账号管理",
      "subtitle": "管理各平台的发布账号",
      "addAccountLabel": "添加账号",
      "testConnectionLabel": "测试连接",
      "emptyText": "暂无账号"
    },
    "accounts": [
      {
        "pluginId": "plugin-wechat-mp",
        "accountId": "wechat-account-1",
        "displayName": "我的公众号",
        "platformName": "微信公众号",
        "platformIcon": "wechat",
        "status": "active",
        "statusLabel": "正常",
        "statusTone": "success",
        "isDefault": true,
        "lastUsedAt": "2024-01-15T10:30:00Z",
        "stats": {
          "publishCount": 45,
          "successRate": 95.5
        }
      }
    ],
    "platforms": [...]
  }
}
```

### 附加 API 端点

| 端点 | 方法 | 说明 |
|-----|------|------|
| `/api/accounts` | POST | 创建账号 |
| `/api/accounts/<plugin_id>/<account_id>` | GET | 获取账号详情 |
| `/api/accounts/<plugin_id>/<account_id>/activate` | POST | 激活账号 |
| `/api/accounts/<plugin_id>/<account_id>/default` | POST | 设为默认 |
| `/api/accounts/<plugin_id>/<account_id>` | DELETE | 删除账号 |
| `/api/accounts/<plugin_id>/<account_id>/session-refresh` | POST | 刷新会话 |

### 前端 JS API 对象

前端使用 `API` 对象调用接口：

```javascript
const API = {
    pageData: '/api/accounts/page-data',
    create: '/api/accounts',
    testConnection: '/api/accounts/test-connection',
    activate: '/api/accounts/<plugin_id>/<account_id>/activate',
    setDefault: '/api/accounts/<plugin_id>/<account_id>/default',
    delete: '/api/accounts/<plugin_id>/<account_id>',
    refreshSession: '/api/accounts/<plugin_id>/<account_id>/session-refresh'
};
```

### 后端实现位置

- **路由文件**: `src/main/web/routes/accounts.py`
- **服务**: `AccountService`
- **当前状态**: ✅ 已实现

### 对接任务

- [ ] 验证 `/api/accounts/page-data` 返回格式
- [ ] 确认测试连接 API 存在并可用
- [ ] 检查账号 CRUD 功能

---

## 4. 资源仓库 (Articles)

### 前端期望

**文件**: `resource_repository_workspace.js`
**API 端点**: `/api/mock/resource-repository/page-data`
**HTTP 方法**: GET

### 响应格式

```json
{
  "ok": true,
  "data": {
    "page": {
      "title": "资源仓库",
      "subtitle": "浏览和管理文章资源",
      "scanLabel": "扫描仓库",
      "filterPlaceholder": "筛选文章...",
      "emptyText": "未找到文章"
    },
    "summary": {
      "totalCount": 1520,
      "publishedCount": 1280,
      "draftCount": 240
    },
    "articles": [
      {
        "articleId": "article-001",
        "title": "文章标题",
        "path": "/docs/article-001.md",
        "status": "published",
        "statusLabel": "已发布",
        "statusTone": "success",
        "wordCount": 2500,
        "publishedAt": "2024-01-15T10:30:00Z",
        "platforms": ["wechat", "zhihu"]
      }
    ],
    "filters": {...},
    "sortOptions": [...]
  }
}
```

### 附加 API 端点

| 端点 | 方法 | 说明 |
|-----|------|------|
| `/api/articles` | GET | 获取文章列表 |
| `/api/articles/<article_id>` | GET | 获取文章详情 |
| `/api/articles/scan` | POST | 扫描仓库 |
| `/api/articles/metadata/write` | POST | 写入元数据 |

### 后端实现位置

- **路由文件**: `src/main/web/routes/articles.py`
- **服务**: `ArticleService`
- **当前状态**: ✅ 已实现

### 对接任务

- [ ] 将前端 `/api/mock/resource-repository/page-data` 改为真实 API
- [ ] 验证文章列表数据格式
- [ ] 测试扫描功能

---

## 5. 任务队列 (Publish)

### 前端期望

**文件**: `task_queue_workspace.js`
**API 端点**: `/api/publish/tasks`
**HTTP 方法**: GET

### 响应格式

```json
{
  "ok": true,
  "data": {
    "page": {
      "title": "任务队列",
      "subtitle": "管理发布任务和执行记录",
      "createTaskLabel": "创建任务",
      "emptyText": "暂无任务"
    },
    "summary": {
      "totalCount": 25,
      "pendingCount": 5,
      "runningCount": 2,
      "completedCount": 18,
      "failedCount": 0
    },
    "tasks": [
      {
        "taskId": "task-001",
        "pluginId": "plugin-wechat-mp",
        "pluginName": "微信公众号",
        "accountId": "wechat-account-1",
        "accountName": "我的公众号",
        "articleId": "article-001",
        "articleTitle": "文章标题",
        "status": "running",
        "statusLabel": "执行中",
        "statusTone": "blue",
        "progress": 65,
        "createdAt": "2024-01-15T10:30:00Z",
        "updatedAt": "2024-01-15T10:35:00Z"
      }
    ]
  }
}
```

### 附加 API 端点

| 端点 | 方法 | 说明 |
|-----|------|------|
| `/api/publish/tasks` | POST | 创建发布任务 |
| `/api/publish/tasks/<task_id>` | GET | 获取任务详情 |
| `/api/publish/tasks/<task_id>/continue` | POST | 继续任务（处理挑战） |
| `/api/publish/records` | GET | 获取发布记录 |

### 后端实现位置

- **路由文件**: `src/main/web/routes/publish.py`
- **服务**: `PublishService`
- **当前状态**: ✅ 已实现

### 对接任务

- [ ] 验证 `/api/publish/tasks` 列表返回格式
- [ ] 确认任务创建 API 可用
- [ ] 测试任务状态更新

---

## 6. 消息中心 (Messages)

### 前端期望

**文件**: `message_center_workspace.js`
**API 端点**: `/api/messages`
**HTTP 方法**: GET

### 响应格式

```json
{
  "ok": true,
  "data": {
    "page": {
      "title": "消息中心",
      "subtitle": "查看和处理系统消息",
      "markAllReadLabel": "全部已读",
      "clearLabel": "清空消息",
      "emptyText": "暂无消息"
    },
    "summary": {
      "totalCount": 15,
      "unreadCount": 3,
      "urgentCount": 1
    },
    "messages": [
      {
        "messageId": "msg-001",
        "level": "error",
        "levelLabel": "错误",
        "levelTone": "red",
        "category": "publish",
        "title": "发布失败",
        "summary": "文章《xxx》发布失败：网络超时",
        "detail": "...",
        "createdAt": "2024-01-15T10:30:00Z",
        "isRead": false,
        "actions": [...]
      }
    ]
  }
}
```

### 附加 API 端点

| 端点 | 方法 | 说明 |
|-----|------|------|
| `/api/messages/poll` | POST | 轮询新消息 |
| `/api/messages/ack` | POST | 确认消息已读 |
| `/api/mock/messages/mark-all-read` | POST | 全部标记已读 |
| `/api/mock/messages/clear` | POST | 清空消息 |

### 后端实现位置

- **路由文件**: `src/main/web/routes/messages.py`
- **服务**: `PublishService` (消息桥接)
- **当前状态**: ✅ 已实现

### 对接任务

- [ ] 验证 `/api/messages` 列表返回格式
- [ ] 确认消息轮询 API 可用
- [ ] 测试消息操作功能

---

## 7. 数据分析 (Analytics)

### 前端期望

**文件**: `data_analysis_workspace.js`
**API 端点**: `/api/mock/data-analysis`
**HTTP 方法**: GET

### 响应格式

```json
{
  "ok": true,
  "data": {
    "page": {
      "title": "数据分析",
      "subtitle": "查看发布数据与统计报表",
      "exportLabel": "导出报表",
      "periodSelector": {...}
    },
    "overview": {
      "totalPublish": 1280,
      "totalRead": 156000,
      "totalLike": 4200,
      "totalShare": 890
    },
    "charts": {
      "platformComparison": [...],
      "timeTrend": [...],
      "topContent": [...],
      "tagAnalysis": [...]
    }
  }
}
```

### 附加 API 端点

| 端点 | 方法 | 说明 |
|-----|------|------|
| `/api/analytics/dashboard` | GET | 获取完整仪表盘数据 |
| `/api/analytics/period/<period>` | GET | 获取时段数据 |
| `/api/analytics/platform-performance` | GET | 平台性能对比 |
| `/api/analytics/top-content` | GET | 热门内容 |
| `/api/analytics/tags` | GET | 标签分析 |
| `/api/analytics/heatmap` | GET | 发布热力图 |

### 后端实现位置

- **路由文件**: `src/main/web/routes/analytics.py`
- **服务**: `AnalyticsService`
- **当前状态**: ✅ 已实现

### 对接任务

- [ ] 验证 `/api/mock/data-analysis` 返回格式
- [ ] 确认图表数据结构正确
- [ ] 测试时间筛选功能

---

## 8. 系统设置 (Settings)

### 前端期望

**文件**: `system_settings_workspace.js`
**API 端点**: `/api/settings/page-data`
**HTTP 方法**: GET

### 响应格式

```json
{
  "ok": true,
  "data": {
    "page": {
      "title": "系统设置",
      "subtitle": "配置系统参数和偏好选项",
      "saveLabel": "保存设置",
      "resetLabel": "重置默认",
      "exportLabel": "导出配置"
    },
    "sections": [
      {
        "id": "general",
        "title": "基本设置",
        "items": [...]
      },
      {
        "id": "publish",
        "title": "发布设置",
        "items": [...]
      }
    ]
  }
}
```

### 附加 API 端点

| 端点 | 方法 | 说明 |
|-----|------|------|
| `/api/settings/global` | GET/PATCH | 获取/更新全局设置 |
| `/api/settings/check-update` | POST | 检查更新 |
| `/api/settings/save` | POST | 保存设置 |
| `/api/settings/reset` | POST | 重置设置 |
| `/api/settings/clear-cache` | POST | 清空缓存 |
| `/api/settings/clear-all` | POST | 清空所有数据 |
| `/api/settings/export` | POST | 导出配置 |

### 后端实现位置

- **路由文件**: `src/main/web/routes/settings.py`
- **服务**: `ConfigService`
- **当前状态**: ✅ 已实现

### 对接任务

- [ ] 验证 `/api/settings/page-data` 返回格式
- [ ] 确认设置保存/读取功能
- [ ] 测试各个设置项的持久化

---

## 9. 配额管理 (Quotas)

### 前端期望

**文件**: `quota_management_workspace.js`
**API 端点**: `/api/quotas/page-data`
**HTTP 方法**: GET

### 响应格式

```json
{
  "ok": true,
  "data": {
    "page": {
      "title": "配额管理",
      "subtitle": "配置发布配额和使用统计",
      "createGroupLabel": "创建分组",
      "renewLabel": "续费配额",
      "emptyText": "暂无配额分组"
    },
    "overview": {
      "totalGroups": 5,
      "activeGroups": 4,
      "totalQuota": 10000,
      "usedQuota": 6500
    },
    "groups": [
      {
        "groupId": "quota-group-001",
        "groupName": "微信公众号配额",
        "quotaType": "count",
        "totalLimit": 1000,
        "usedCount": 650,
        "remainingCount": 350,
        "validUntil": "2024-12-31T23:59:59Z",
        "status": "active"
      }
    ]
  }
}
```

### 附加 API 端点

| 端点 | 方法 | 说明 |
|-----|------|------|
| `/api/quotas/groups` | GET | 获取配额分组列表 |
| `/api/quotas/groups/<id>` | GET | 获取分组详情 |
| `/api/quotas/groups` | POST | 创建配额分组 |
| `/api/quotas/groups/<id>` | DELETE | 删除配额分组 |
| `/api/quotas/renew` | POST | 续费配额 |
| `/api/quotas/subscriptions` | GET | 获取订阅列表 |
| `/api/quotas/usage` | GET | 获取使用统计 |

### 后端实现位置

- **路由文件**: `src/main/web/routes/quotas.py`
- **服务**: `QuotaService` (需要注册)
- **当前状态**: ⚠️ API 存在但 QuotaService 未完全集成

### 对接任务

- [ ] 将 QuotaService 注册到 PlatformServices
- [ ] 验证 `/api/quotas/page-data` 返回格式
- [ ] 测试配额 CRUD 功能

---

## 10. 对接检查清单模板

每个页面完成后，使用以下检查清单验证：

### 数据格式验证

- [ ] API 返回包含 `ok: true/false`
- [ ] 成功时包含 `data` 对象
- [ ] 失败时包含 `error.message` 和 `error.code`
- [ ] 日期时间使用 ISO 8601 格式
- [ ] 枚举值使用预定义常量
- [ ] 空值处理正确（空字符串/空数组/空对象）

### 功能验证

- [ ] 页面能正常加载并显示数据
- [ ] 列表数据正确显示
- [ ] 详情数据正确显示
- [ ] 创建/编辑/删除功能正常
- [ ] 错误处理正确显示
- [ ] 加载状态正确显示

### Contract 测试

- [ ] 对应的 V1 snapshot 测试通过
- [ ] 对应的 schema 测试通过
- [ ] Contract smoke 测试通过
