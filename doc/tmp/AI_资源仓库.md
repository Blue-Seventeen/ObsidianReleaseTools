# 资源仓库模块信息

> 更新时间：2026-03-31

## 一、模块概述

资源仓库模块用于管理本地 Markdown 文件，支持快速发布到多平台。

### 关键文件

| 类别 | 文件路径 |
|------|---------|
| 路由 | `src/main/web/routes/articles.py`, `routes/article_metadata.py`, `routes/fs_monitor.py` |
| 模型 | `src/main/parser/metadata.py`, `src/main/articles/models.py`, `src/main/articles/metadata_repository.py` |
| 服务 | `src/main/articles/article_metadata_service.py`, `src/main/config/service.py` |
| 前端 | `src/main/web/static/js/resource_repository_workspace.js` |
| HTML | `src/main/web/templates/resource_repository_workspace.html` |
| 配置 | `res/config/resource_repository.json` |

---

## 二、路径配置

### 配置文件位置
`res/config/resource_repository.json`

```json
{
  "repository": {
    "repository_directory": "仓库根路径",
    "default_open_directory": "上次打开的目录",
    "asset_directory": "附件资源目录",
    "auto_sync_enabled": false,
    "passive_sync_interval_seconds": 15
  }
}
```

### 读取优先级 (`fs_monitor.py:17-43`)
1. `repository.repository_directory`
2. `repository.default_open_directory`
3. 兼容 `settings.json` 中的 `storage.repository_directory`

---

## 三、数据存储规则（双重存储策略）

| 文件类型 | 存储方式 | 位置 |
|---------|---------|------|
| Markdown文件 | 内嵌标识块 | 文件末尾 `%%Hack3rxReleaseTools\n{json}\n%%` |
| 非Markdown文件 | SQLite数据库 | `{仓库根}/.Hack3rxReleaseTools/runtime.db` |

### 核心数据模型 (`MetadataBlock`)

```python
@dataclass
class MetadataBlock:
    marker_name: str = "Hack3rxReleaseTools"
    marker_version: int = 1
    article_id: str | None = None
    content_md5: str | None = None
    tags: list[TagRecord]           # 用户标签
    resource_type: str = "local"    # private/local/public/paid
    paid_price: float | None = None
    published_platforms: list[PublishedPlatformRecord]
```

---

## 四、标签存储规则

### 标签模型 (`TagRecord`)

```python
@dataclass
class TagRecord:
    name: str              # 标签名
    tone: str = "purple"   # 颜色: purple/cyan/pink/default
```

### 内置资源类型标签（单选）

| 类型 | 显示名 | 颜色 |
|------|-------|------|
| `private` | 私密资源 | red |
| `local` | 本地资源 | cyan |
| `public` | 公开资源 | green |
| `paid` | 付费资源 | orange |

---

## 五、当前任务进度

### 已完成：内容预览功能

**后端 API**：`/api/fs/file/preview` (GET)
- 文件：`src/main/web/routes/fs_monitor.py`
- 支持文件类型：`.md`, `.txt`, `.json`, 代码文件等
- 参数：`path`(必填), `max_lines`(默认50), `max_chars`(默认3000)
- 返回：`content`, `total_lines`, `total_chars`, `preview_type`, `file_type`

**前端改动**：`src/main/web/static/js/resource_repository_workspace.js`
- 新增 `loadFileContentPreview(fileId)` 函数
- 修改 `selectFileById()` 调用预览加载
- 修改 `hydratePreview()` 内容预览改为独立加载

### 待验证

- [ ] **重启后端服务**（必须，因为添加了新 API 端点 `/api/fs/file/preview`）
- [ ] **强制刷新前端页面**（Ctrl+Shift+R 清除缓存）
- [ ] 打开浏览器控制台（F12），点击文件查看是否有 `[预览]` 开头的日志输出
- [ ] 检查网络请求是否发送到 `/api/fs/file/preview`

### 调试方法

1. 打开浏览器开发者工具（F12）
2. 切换到 Console 标签
3. 点击任意文件，查看日志：
   - `[预览] 加载文件内容预览, fileId: xxx, file: {...}`
   - `[预览] 请求 URL: /api/fs/file/preview?path=...`
   - `[预览] 响应结果: {...}`
4. 如果没有日志输出，说明 `loadFileContentPreview` 没有被调用
5. 如果有 `未找到文件对象` 或 `文件路径为空` 警告，说明文件对象结构有问题

---

## 六、快速对接指南

1. 资源仓库前端是 IIFE 结构，状态在 `state` 对象中
2. DOM 元素缓存在 `els` 对象中，通过 `cacheElements()` 初始化
3. 文件列表数据在 `state.payload.files`
4. 当前选中文件 ID 在 `state.activeFileId`
5. 文件元数据通过 `/api/articles/metadata` API 获取
6. 文件预览容器：`#previewContentContainer`

### 常用 API

| 端点 | 方法 | 功能 |
|------|------|------|
| `/api/fs/directory/status` | GET | 获取目录状态（含文件列表+元数据） |
| `/api/articles/metadata` | GET | 获取文件元数据 |
| `/api/articles/metadata/tags/add` | POST | 添加标签 |
| `/api/articles/metadata/resource-type` | POST | 更新资源类型 |
| `/api/fs/file/preview` | GET | 获取文件内容预览（新增） |
| `/api/resource-repository/config` | GET/POST | 读取/保存配置 |
