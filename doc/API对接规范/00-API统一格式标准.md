# API 统一格式标准

> 版本：v1.0
> 冻结时间：P4-L3
> 负责人：平台架构组

---

## 1. 响应格式规范

### 1.1 成功响应

所有 API 端点必须使用统一的成功响应格式：

```json
{
  "ok": true,
  "data": <实际响应数据>
}
```

**示例**：
```json
{
  "ok": true,
  "data": {
    "title": "插件管理",
    "plugins": [...]
  }
}
```

### 1.2 错误响应

所有 API 端点必须使用统一的错误响应格式：

```json
{
  "ok": false,
  "error": {
    "message": "错误描述信息",
    "code": "ERROR_CODE",
    "details": <额外详情，可选>
  }
}
```

**示例**：
```json
{
  "ok": false,
  "error": {
    "message": "插件未找到",
    "code": "PLUGIN_NOT_FOUND",
    "details": {
      "pluginId": "non-existent"
    }
  }
}
```

### 1.3 HTTP 状态码规范

| 状态码 | 含义 | 使用场景 |
|-------|------|---------|
| 200 | OK | 成功的 GET/PATCH 请求 |
| 201 | Created | 成功的 POST 创建请求 |
| 400 | Bad Request | 请求参数错误或验证失败 |
| 404 | Not Found | 资源不存在 |
| 500 | Internal Server Error | 服务器内部错误 |

---

## 2. 页面数据响应规范

### 2.1 顶层结构

所有页面数据 API 必须包含以下顶层字段：

```json
{
  "ok": true,
  "data": {
    "page": {
      "title": "页面标题",
      "subtitle": "页面副标题",
      "description": "页面描述",
      ...其他页面级配置
    },
    <页面特定数据>
  }
}
```

### 2.2 page 字段规范

| 字段 | 类型 | 必填 | 说明 |
|-----|------|------|------|
| title | string | ✅ | 页面主标题 |
| subtitle | string | ❌ | 页面副标题 |
| description | string | ❌ | 页面描述 |

---

## 3. 数据类型规范

### 3.1 日期时间

所有日期时间字段使用 ISO 8601 格式（UTC）：

```json
"createdAt": "2024-01-15T10:30:00Z"
```

### 3.2 布尔值

使用 `true`/`false`（小写）：

```json
"enabled": true,
"deleted": false
```

### 3.3 枚举值

使用字符串常量，定义在文档中：

```json
"status": "pending",  // 可选值: pending, running, completed, failed
"tone": "success"     // 可选值: success, warning, error, info
```

### 3.4 空值处理

- 字符串空值使用空字符串 `""` 而非 `null`
- 数组空值使用空数组 `[]`
- 对象空值使用空对象 `{}`

---

## 4. 分页响应规范

列表类 API 使用统一分页格式：

```json
{
  "ok": true,
  "data": {
    "items": [...],
    "pagination": {
      "page": 1,
      "pageSize": 20,
      "totalCount": 100,
      "totalPages": 5,
      "hasNext": true,
      "hasPrev": false
    }
  }
}
```

---

## 5. 状态与色调规范

### 5.1 tone 枚举值

| 值 | 含义 | 使用场景 |
|---|------|---------|
| success | 成功 | 操作成功、状态正常 |
| warning | 警告 | 需要关注但不影响功能 |
| error | 错误 | 错误状态、功能异常 |
| info | 信息 | 一般信息提示 |
| muted | 禁用/静默 | 禁用状态、非活跃 |

### 5.2 常用 accent 颜色

| 值 | 含义 | 适用场景 |
|---|------|---------|
| purple | 紫色 | 默认主色 |
| cyan | 青色 | 信息、链接 |
| green | 绿色 | 成功、正常 |
| red | 红色 | 错误、危险 |
| orange | 橙色 | 警告、待处理 |
| blue | 蓝色 | 信息 |
| emerald | 翠绿 | 成功变体 |
| pink | 粉色 | 提示、通知 |

---

## 6. Mock API vs Real API 规范

### 6.1 命名规范

- **Mock API**: `/api/mock/{module}/{action}`
- **Real API**: `/api/{module}/{action}`

### 6.2 行为规范

Mock API 和 Real API 必须返回**完全相同的数据格式**。

Mock API 用于：
- 前端开发阶段
- 集成测试
- 演示环境

Real API 用于：
- 生产环境
- 真实数据处理

---

## 7. 版本控制与冻结

### 7.1 V1 Contract

当前页面数据 API 遵循 **V1 Contract**，冻结于 **P4-L3**。

变更 V1 Contract 需要经过以下流程：
1. 提交变更申请
2. 架构组评审
3. 更新 snapshot 文件
4. 通知所有前端开发者

### 7.2 Snapshot 文件位置

V1 Contract snapshot 存储于：
```
src/test/fixtures/web_v1/
├── overview.snapshot.json
├── plugins.snapshot.json
├── accounts.snapshot.json
├── resource_repository.snapshot.json
├── task_queue.snapshot.json
├── message_center.snapshot.json
├── analytics.snapshot.json
├── settings.snapshot.json
└── quotas.snapshot.json
```

---

## 8. 开发检查清单

在实现或修改 API 时，必须完成以下检查：

- [ ] 响应包含 `ok` 字段
- [ ] 成功时包含 `data` 字段
- [ ] 失败时包含 `error.message` 和 `error.code`
- [ ] 日期时间使用 ISO 8601 格式
- [ ] 枚举值使用预定义常量
- [ ] 更新对应的 V1 snapshot 文件
- [ ] 运行 contract 测试验证
- [ ] 更新 API 文档

---

## 9. 常见错误示例

### ❌ 错误示例

```json
{
  "success": true,  // 应使用 "ok"
  "result": {...}   // 应使用 "data"
}
```

```json
{
  "ok": true,
  "data": {
    "createdAt": "2024-01-15 10:30:00"  // 不是 ISO 8601 格式
  }
}
```

### ✅ 正确示例

```json
{
  "ok": true,
  "data": {
    "createdAt": "2024-01-15T10:30:00Z"
  }
}
```

---

## 10. 参考文档

- [V1 Contract Schema](../../src/test/contracts/web_v1/)
- [API 路由注册表](../../src/main/web/ROUTE_REGISTRY.md)
- [错误码定义](../../src/main/common/errors.py)
