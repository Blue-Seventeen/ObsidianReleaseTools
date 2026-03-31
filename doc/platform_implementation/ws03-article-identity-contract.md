# 文章身份与资源仓库 API 契约

## 概述

本文档定义文章身份与资源仓库领域对外暴露的 API 契约，包括服务接口、数据模型和错误处理。

---

## 1. ArticleService

文章服务门面，提供文章扫描、查询、元数据写入和内容更新检测功能。

### 1.1 创建实例

#### 构造函数（默认使用内存仓储）

```python
service = ArticleService()
# 或
service = ArticleService(repository=custom_repository, metadata_service=custom_service)
```

**特点:**
- 默认使用内存仓储 `ArticleRepository`
- 不需要激活的仓库上下文
- 适合测试和临时操作
- 数据不跨进程持久化

#### `with_db_context(accessor: ArticlesAccessor | None, metadata_service: MetadataBlockService | None) -> ArticleService`

创建使用数据库仓储的服务实例（工厂方法）。

**参数:**
- `accessor`: 可选的 `ArticlesAccessor`，用于访问仓库上下文
- `metadata_service`: 可选的自定义元数据服务

**返回:**
- `ArticleService`: 配置了数据库仓储的服务实例

**要求:**
- 必须有激活的仓库上下文
- 否则操作时抛出 `RuntimeError`

**用途:**
- 生产环境使用
- 数据持久化到 `{repo_root}/.hack3rxPublisher/runtime.db`
- 自动消费共享 repo context

**示例:**
```python
from src.main.repo_context.selector import get_selector
from src.main.repo_context.context import RepoContext
from src.main.articles import ArticleService

# 设置激活上下文
selector = get_selector()
context = RepoContext.from_explicit(vault_root)
selector.set_active_context(context)

# 创建使用数据库的服务
service = ArticleService.with_db_context()
```

#### `with_hybrid_repository(use_db: bool, accessor: ArticlesAccessor | None, metadata_service: MetadataBlockService | None) -> ArticleService`

创建使用混合仓储的服务实例（工厂方法）。

**参数:**
- `use_db`: True 使用数据库，False 使用内存
- `accessor`: 可选的 `ArticlesAccessor`
- `metadata_service`: 可选的自定义元数据服务

**返回:**
- `ArticleService`: 配置了混合仓储的服务实例

**用途:**
- 灵活切换存储模式
- 向后兼容（内存模式）
- 渐进式迁移（数据库模式）

### 1.2 设计原则

**ArticleService 不直接消费 repo context**，原因如下：

1. **单一职责原则**: 服务层专注业务逻辑，数据访问由仓储层负责
2. **依赖注入**: 通过构造函数注入仓储，保持灵活性
3. **测试友好**: 可注入内存仓储进行单元测试
4. **间接消费**: 通过 `DatabaseArticleRepository` 间接访问 repo context

**架构层次:**
```
ArticleService (业务逻辑)
    ↓ 注入
ArticleRepository / DatabaseArticleRepository (数据访问)
    ↓ 消费
ArticlesAccessor (上下文访问)
    ↓ 获取
RuntimeDBSelector (上下文选择器)
    ↓ 提供
RepoContext (仓库上下文)
```

### 1.3 扫描相关

#### `scan_vault(vault_root: Path | str) -> VaultScanReport`

扫描整个库，更新所有文章记录。

**参数:**
- `vault_root`: 仓库根路径

**返回:**
- `VaultScanReport`: 扫描报告
  - `articles: tuple[ArticleRecord, ...]`: 所有扫描到的文章
  - `scanned_count: int`: 扫描的文件总数
  - `tracked_count: int`: 有 article_id 的文章数
  - `untracked_count: int`: 无 article_id 的文章数

#### `scan_file(file_path: Path | str, vault_root: Path | str | None) -> ArticleRecord`

扫描单个文件并更新记录。

**参数:**
- `file_path`: 文件路径
- `vault_root`: 可选的仓库根路径

**返回:**
- `ArticleRecord`: 文章记录

### 1.2 查询相关

#### `get_article_by_id(article_id: str) -> ArticleRecord | None`

根据 article_id 获取文章。

**参数:**
- `article_id`: 文章 ID

**返回:**
- `ArticleRecord | None`: 文章记录，不存在时返回 None

#### `get_article_by_path(path: str) -> ArticleRecord | None`

根据当前路径获取文章。

**参数:**
- `path`: 相对路径

**返回:**
- `ArticleRecord | None`: 文章记录，不存在时返回 None

#### `list_article_paths(article_id: str) -> tuple[ArticlePathRecord, ...]`

列出文章的所有历史路径。

**参数:**
- `article_id`: 文章 ID

**返回:**
- `tuple[ArticlePathRecord, ...]`: 路径记录列表
  - `article_id: str`: 文章 ID
  - `path: str`: 路径
  - `is_current: bool`: 是否为当前路径
  - `is_deleted: bool`: 是否已删除

#### `list_articles() -> tuple[ArticleRecord, ...]`

列出所有文章。

**返回:**
- `tuple[ArticleRecord, ...]`: 所有文章记录

### 1.3 元数据相关

#### `write_metadata_block_back_to_file(...) -> MetadataBlock`

将元数据块写回文件。

**参数:**
- `file_path: Path | str`: 文件路径
- `vault_root: Path | str | None`: 可选的仓库根路径
- `article_id: str | None`: 可选的 article_id，默认使用现有值
- `published_platforms: tuple[PublishedPlatformRecord, ...] | None`: 可选的发布平台列表
- `marker_name: str | None`: 可选的标记名称

**返回:**
- `MetadataBlock`: 写入的元数据块
  - `article_id: str | None`: 文章 ID
  - `content_md5: str | None`: 内容 MD5
  - `marker_name: str`: 标记名称
  - `marker_version: int`: 标记版本
  - `published_platforms: list[PublishedPlatformRecord]`: 发布平台列表

#### `detect_content_updated(file_path: Path | str) -> bool`

检测文件内容是否已更新（与元数据块中的 content_md5 比较）。

**参数:**
- `file_path`: 文件路径

**返回:**
- `bool`: 内容是否已更新

---

## 2. ArticlePreviewService

文章预览服务，提供文件预览数据提取功能。

### 2.1 预览提取

#### `extract_preview(file_path: Path | str, vault_root: Path | str | None, metadata: dict | None) -> ArticlePreview`

提取文章预览数据。

**参数:**
- `file_path`: 文件路径
- `vault_root`: 可选的仓库根路径
- `metadata`: 可选的文章元数据

**返回:**
- `ArticlePreview`: 预览数据
  - `title: str`: 标题
  - `status_text: str`: 状态文本
  - `description: str`: 描述
  - `path: str`: 相对路径
  - `last_updated: str`: 最后更新时间（ISO 格式）
  - `estimated_read_time: str`: 预计阅读时间
  - `content_lines: tuple[str, ...]`: 内容行
  - `metadata: dict`: 元数据

#### `build_preview_response(...) -> dict[str, Any]`

构建完整的预览响应（用于 API）。

**参数:**
- 同 `extract_preview`

**返回:**
- `dict` 包含以下字段:
  - `title: str`
  - `statusText: str`
  - `description: str`
  - `path: str`
  - `lastUpdated: str`
  - `estimatedReadTime: str`
  - `contentLines: list[str]`
  - `quickActions: list[dict]`
  - `metadata: dict`

**quickActions 格式:**
```python
[
    {"id": "edit", "label": "编辑文件"},
    {"id": "copy", "label": "复制路径"},
    {"id": "publish", "label": "立即发布"},  # 根据状态变化
]
```

---

## 3. DirectoryRuleRegistry

目录规则注册表，提供目录规则匹配和继承功能。

### 3.1 规则查询

#### `match_path(relative_path: str) -> DirectoryRule | None`

查找匹配指定路径的目录规则（最具体的规则）。

**参数:**
- `relative_path`: 相对路径

**返回:**
- `DirectoryRule | None`: 匹配的规则，无匹配时返回 None

#### `get_inherited_settings(relative_path: str) -> dict[str, Any]`

获取路径继承的目录设置。

**参数:**
- `relative_path`: 相对路径

**返回:**
- `dict` 包含以下字段（如果有匹配规则）:
  - `cover: str`: 默认封面
  - `prefix: str`: 发布前缀
  - `suffix: str`: 发布后缀
  - `category_ids: tuple[str, ...]`: 默认分类 ID
  - `rule_key: str`: 规则键
  - `rule_name: str`: 规则名称

### 3.2 目录树构建

#### `build_folder_tree(base_path: str = "") -> list[dict[str, Any]]`

构建文件夹树结构。

**参数:**
- `base_path`: 基础路径（可选）

**返回:**
- `list[dict]` 文件夹树节点:
  ```python
  {
      "path": str,           # 路径
      "name": str,           # 显示名称
      "level": int,          # 层级
      "tone": str,           # 风格（default/accent/success/warning/danger）
      "icon": str,           # 图标（folder/draft/published）
      "badge": str,          # 徽章文本
      "settings_key": str,   # 设置键
      "count": int,          # 文章数（需外部填充）
      "child_folders": list  # 子文件夹列表
  }
  ```

### 3.3 内置规则键

```python
BuiltinDirectoryKeys.TECH = "folder-tech"
BuiltinDirectoryKeys.LIFE = "folder-life"
BuiltinDirectoryKeys.READING = "folder-reading"
BuiltinDirectoryKeys.DRAFTS = "folder-drafts"
BuiltinDirectoryKeys.PUBLISHED = "folder-published"
BuiltinDirectoryKeys.TECH_2024 = "folder-tech-2024"
BuiltinDirectoryKeys.TECH_2023 = "folder-tech-2023"
```

---

## 4. 数据模型

### 4.1 ArticleRecord

```python
@dataclass
class ArticleRecord:
    id: int                              # 内部 ID
    article_id: str | None               # 文章 ID（首次受管发布时生成）
    current_path: str                    # 当前相对路径
    title: str                           # 标题
    content_md5: str                     # 内容 MD5（剔除元数据块）
    status: str                          # 状态（tracked/untracked/content_updated/etc）
    updated_at: str                      # 更新时间（ISO 格式）
    tags: tuple[str, ...]                # 标签列表
    marker_name: str                     # 标记名称（默认 Hack3rxReleaseTools）
    marker_version: int                  # 标记版本（默认 1）
    metadata_content_md5: str | None     # 元数据块中存储的 content_md5
    published_platforms: tuple[PublishedPlatformRecord, ...]  # 发布平台列表
    has_metadata_block: bool             # 是否有元数据块
    content_updated: bool                # 内容是否已更新
```

**状态说明:**
- `untracked`: 无元数据块，无 article_id
- `tracked`: 有元数据块，有 article_id，内容未变化
- `content_updated`: 有元数据块，有 article_id，内容已变化
- `missing`: 有 article_id，文件不存在
- `deleted`: 无 article_id，文件不存在

### 4.2 VaultScanReport

```python
@dataclass
class VaultScanReport:
    articles: tuple[ArticleRecord, ...]  # 所有文章记录
    scanned_count: int                   # 扫描的文件总数
    tracked_count: int                   # 有 article_id 的文章数
    untracked_count: int                 # 无 article_id 的文章数
```

### 4.3 ArticlePathRecord

```python
@dataclass
class ArticlePathRecord:
    article_id: str      # 文章 ID
    path: str            # 路径
    is_current: bool     # 是否为当前路径
    is_deleted: bool     # 是否已删除
```

---

## 5. 错误处理

### 5.1 PreviewExtractionError

预览提取错误，在文件不存在或无法读取时抛出。

```python
class PreviewExtractionError(Exception):
    pass
```

### 5.2 RuntimeError

仓库上下文相关错误，在没有激活的仓库上下文时抛出。

```python
# 当没有激活的仓库上下文时
RuntimeError: "No valid active repository context available"
```

---

## 6. 共享 Repo Context 消费

### 6.1 ArticlesAccessor

通过 `ArticlesAccessor` 访问当前激活的仓库上下文。

```python
from src.main.repo_context.accessor import ArticlesAccessor

accessor = ArticlesAccessor()
repo_root = accessor.get_repository_id()
runtime_db_path = accessor.get_runtime_db_path()
```

### 6.2 使用模式

#### 模式 1: 默认模式（内存仓储，无需上下文）

```python
from src.main.articles import ArticleService

# 创建服务（使用内存仓储）
service = ArticleService()

# 扫描文章
record = service.scan_file(article_file, vault_root=vault_root)

# 列出文章
articles = service.list_articles()
```

**适用场景:**
- 单元测试
- 临时操作
- 不需要持久化的场景

#### 模式 2: 数据库模式（需要激活上下文）

```python
from src.main.articles import ArticleService
from src.main.repo_context.selector import get_selector
from src.main.repo_context.context import RepoContext

# 1. 设置激活上下文
selector = get_selector()
context = RepoContext.from_explicit(vault_root)
selector.set_active_context(context)

# 2. 创建使用数据库的服务
service = ArticleService.with_db_context()

# 3. 使用服务（数据持久化到 runtime.db）
service.scan_vault(vault_root)
articles = service.list_articles()

# 4. 清理上下文
selector.clear_active_context()
```

**适用场景:**
- 生产环境
- 需要数据持久化
- 多进程访问

#### 模式 3: 混合模式（灵活切换）

```python
from src.main.articles import ArticleService

# 使用数据库
service = ArticleService.with_hybrid_repository(use_db=True)

# 使用内存（兼容旧代码）
service = ArticleService.with_hybrid_repository(use_db=False)
```

**适用场景:**
- 渐进式迁移
- 配置驱动的存储选择

#### 模式 4: 临时上下文切换

```python
from src.main.articles import ArticleService
from src.main.repo_context.selector import get_selector
from src.main.repo_context.context import RepoContext

selector = get_selector()

# 在临时上下文中操作
context = RepoContext.from_explicit(other_vault_root)
with selector.override_context(context):
    service = ArticleService.with_db_context()
    service.scan_vault(other_vault_root)
    # 退出 with 块后自动恢复原上下文
```

**适用场景:**
- 处理多个仓库
- 批量操作
- 临时访问其他仓库数据

#### 模式 5: 完整工作流示例

```python
from pathlib import Path
from src.main.articles import ArticleService
from src.main.repo_context.selector import get_selector
from src.main.repo_context.context import RepoContext

# 1. 初始化
vault_root = Path("/path/to/vault")
selector = get_selector()
context = RepoContext.from_explicit(vault_root)
selector.set_active_context(context)

# 2. 创建服务
service = ArticleService.with_db_context()

# 3. 扫描库
report = service.scan_vault(vault_root)
print(f"扫描了 {report.scanned_count} 个文件")
print(f"已跟踪 {report.tracked_count} 篇文章")
print(f"未跟踪 {report.untracked_count} 篇文章")

# 4. 处理未跟踪的文章
for article in report.articles:
    if article.article_id is None:
        # 写入元数据块
        service.write_metadata_block_back_to_file(
            vault_root / article.current_path,
            vault_root=vault_root,
        )

# 5. 重新扫描以获取 article_id
report = service.scan_vault(vault_root)

# 6. 查询文章
article = service.get_article_by_id(article_id)
if article:
    print(f"标题: {article.title}")
    print(f"状态: {article.status}")
    print(f"路径: {article.current_path}")

# 7. 检测内容更新
if service.detect_content_updated(vault_root / article.current_path):
    print("内容已更新，需要重新发布")

# 8. 获取预览数据
preview_service = ArticlePreviewService()
preview = preview_service.build_preview_response(
    vault_root / article.current_path,
    vault_root=vault_root,
    metadata={
        "status": article.status,
        "article_id": article.article_id,
    },
)

# 9. 清理
selector.clear_active_context()
```

---

## 7. 下游接口字段说明

### 7.1 对发布模块

**字段:** `article_id`

**含义:** 稳定的文章标识符，在首次受管发布时生成，文件移动后保持不变。

**用途:** 发布任务、发布记录的关联字段。

**字段:** `content_md5`

**含义:** 文件内容的 MD5 哈希（剔除元数据块后计算）。

**用途:** 检测内容是否变化，判断是否需要重新发布。

**字段:** `published_platforms`

**含义:** 已发布的平台记录列表。

**用途:**
- 检查是否已发布到指定平台
- 获取平台端的 article_id
- 显示发布状态

**格式:**
```python
[
    PublishedPlatformRecord(
        plugin_id="mp.weixin.qq.com",
        account_id="account-123",
        platform_article_id="wx-456",  # 平台端文章 ID
        status="success"                # 发布状态
    )
]
```

### 7.2 对前端界面

**目录树结构:** `build_folder_tree()` 返回值

**预览数据:** `build_preview_response()` 返回值

**文章列表:** `list_articles()` 返回的 `ArticleRecord` 列表

**字段映射:**
- `ArticleRecord.title` → 文章标题
- `ArticleRecord.status` → 发布状态
- `ArticleRecord.tags` → 标签列表
- `ArticleRecord.current_path` → 文件路径
- `ArticleRecord.updated_at` → 更新时间

---

## 8. 虚拟目录

虚拟目录用于特殊功能，不对应实际文件系统路径。

### 8.1 草稿箱

- **路径:** `__drafts__`
- **用途:** 显示所有草稿状态的文章
- **规则键:** `folder-drafts`
- **风格:** accent
- **图标:** draft

### 8.2 已发布

- **路径:** `__published__`
- **用途:** 显示所有已发布的文章
- **规则键:** `folder-published`
- **风格:** success
- **图标:** published

---

## 9. 运行时数据库模式

### 9.1 articles 表

```sql
CREATE TABLE articles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id TEXT UNIQUE,              -- 文章 ID
    current_path TEXT NOT NULL,          -- 当前路径
    title TEXT NOT NULL,                 -- 标题
    content_md5 TEXT NOT NULL,           -- 内容 MD5
    status TEXT NOT NULL,                -- 状态
    updated_at TEXT NOT NULL,            -- 更新时间
    tags_json TEXT,                      -- 标签 JSON
    marker_name TEXT,                    -- 标记名称
    marker_version INTEGER,              -- 标记版本
    metadata_content_md5 TEXT,           -- 元数据中的 content_md5
    published_platforms_json TEXT,       -- 发布平台 JSON
    has_metadata_block INTEGER DEFAULT 0, -- 是否有元数据块
    content_updated INTEGER DEFAULT 0,    -- 内容是否更新
    created_at TEXT NOT NULL,            -- 创建时间
    repo_id TEXT NOT NULL,               -- 仓库 ID
    UNIQUE(article_id, repo_id),
    UNIQUE(current_path, repo_id)
)
```

### 9.2 article_path_history 表

```sql
CREATE TABLE article_path_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    article_id TEXT NOT NULL,            -- 文章 ID
    path TEXT NOT NULL,                  -- 路径
    is_current INTEGER DEFAULT 0,        -- 是否当前
    is_deleted INTEGER DEFAULT 0,        -- 是否删除
    first_seen_at TEXT NOT NULL,         -- 首次发现时间
    last_seen_at TEXT NOT NULL,          -- 最后发现时间
    repo_id TEXT NOT NULL,               -- 仓库 ID
    UNIQUE(article_id, path, repo_id),
    FOREIGN KEY (article_id) REFERENCES articles(article_id) ON DELETE CASCADE
)
```

---

## 10. 验收检查清单

- [ ] 含元数据块的文件可被正确解析
- [ ] 仅元数据块变化时，`content_md5` 保持稳定
- [ ] 文件移动后仍可解析为同一 `article_id`
- [ ] 正文变化会更新 `content_md5`，但不改变 `article_id`
- [ ] 目录规则正确匹配文章路径
- [ ] 预览服务正确提取文章信息
- [ ] 数据库仓储正确隔离不同仓库的数据
- [ ] 上下文切换正确更新激活仓库
- [ ] 所有 smoke 测试通过
