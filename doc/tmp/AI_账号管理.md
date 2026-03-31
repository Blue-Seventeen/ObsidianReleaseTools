# 账号管理模块 - 任务交接文档

> 文档创建时间：2026-03-31
> 目的：供后续 AI 快速了解账号管理模块架构及当前任务进度

---

## 一、模块架构概览

### 1. 核心文件

| 模块 | 路径 | 职责 |
|------|------|------|
| 账号服务 | `src/main/accounts/service.py` | 账号 CRUD 业务逻辑 |
| 数据存储 | `src/main/accounts/repository.py` | JSON 文件存储 |
| 隐私存储 | `src/main/accounts/privacy_repository.py` | SQLite 数据库存储（加密凭证） |
| API 路由 | `src/main/web/routes/accounts.py` | HTTP 接口 |
| 前端 JS | `src/main/web/static/js/account_management_workspace.js` | 账号管理页面交互 |
| 数据模型 | `src/main/accounts/models.py` | `AccountRecord` 数据类 |
| 配置合并 | `src/main/config/merger.py` | 多层配置合并逻辑 |

### 2. 数据存储

- **JSON 文件**：`res/runtime/accounts.json`（主存储）
- **SQLite 数据库**：`res/db/privacy.db`（隐私数据，含加密凭证）
- Schema 定义：`res/schema/privacy_db_schema.sql`

### 3. 关键数据结构

```python
@dataclass
class AccountRecord:
    account_id: str        # 系统内唯一标识（如 acct_8f3a2b1c4d5e）
    plugin_id: str         # 所属插件ID（如 plugin-mp.weixin.qq.com）
    display_name: str      # 显示名称（如"我的公众号"）
    is_default: bool       # 是否默认账号
    config: dict           # 配置（含 author_name、account_handle 等）
    credentials: dict      # 凭证（加密存储）
    session_summary: dict  # 会话摘要
```

### 4. API 端点

| 方法 | 路径 | 功能 |
|------|------|------|
| `GET` | `/api/accounts/page-data` | 获取页面完整数据 |
| `POST` | `/api/accounts` | 创建/更新账号 |
| `GET` | `/api/accounts` | 列出账号 |
| `DELETE` | `/api/accounts/<plugin_id>/<account_id>` | 删除账号 |
| `POST` | `/api/accounts/<plugin_id>/<account_id>/activate` | 激活账号 |

---

## 二、已完成的修改

### 任务 1：移除前端账号标识输入，改为系统自动生成

**背景**：
- 原设计要求用户填写 `account_handle`（第三方平台账号标识，如微信 `gh_xxx`）
- 用户反馈：大多数用户不知道自己的平台账号标识，填写麻烦

**解决方案**：
- 前端移除 `accountHandle` 输入框
- 后端自动生成 `account_id`（格式：`acct_xxxxxxxxxxxx`）
- `account_handle` 字段保留在数据库，待用户登录后通过接口填充

**已修改文件**：

1. `src/main/web/static/js/account_management_workspace.js`
   - 移除 `accountHandle` 表单字段
   - 移除输入框 HTML
   - 移除必填验证
   - 移除提交数据中的该字段

2. `src/main/web/routes/accounts.py`
   - 添加 `uuid` 导入
   - 修改 `api_upsert_account` 自动生成 `account_id`
   - 兼容前端字段名（`platformId` → `plugin_id`，`accountName` → `display_name`）
   - 移除 modal 配置中的 `accountHandleLabel/Placeholder`

### 任务 2：配额分组关联（新增）

**背景**：
- 添加账号时需要选择配额分组
- 原设计是硬编码的"默认分组"选项
- 需要动态加载用户的实际配额分组

**解决方案**：
- 后端从 `privacy.db` 数据库读取配额分组列表
- 前端动态渲染分组选项
- 创建账号时自动关联到选中的配额分组

**已修改文件**：

1. `src/main/web/routes/accounts.py`
   - 添加 `QuotaService` 导入
   - `api_accounts_page_data` 中获取配额分组列表
   - `_build_add_modal_config` 接收分组数据，动态构建 `groupOptions`
   - `api_upsert_account` 处理 `quotaGroup` 字段，调用 `quotas.add_account_to_group()`

**配额分组存储**：
- 数据库：`res/db/privacy.db`
- 表：`quota_groups`（分组）、`quota_group_accounts`（账号关联）

**数据流**：
```
前端选择分组 → POST /api/accounts { quotaGroup: "quota_xxx" }
→ QuotaService.add_account_to_group(group_id, account_id)
→ 写入 quota_group_accounts 表
```

---

## 三、待完成事项

### 1. 账号标识后续填充机制（未实现）

用户登录第三方平台后，需要：
- 通过插件接口获取真实的平台账号标识（如微信 `gh_xxx`）
- 调用更新接口填入 `config.account_handle`

**可能需要的接口**：
```
PATCH /api/accounts/<plugin_id>/<account_id>
Body: { "config": { "account_handle": "gh_xxx" } }
```

### 2. 前端兼容性检查

确认其他引用 `accountHandle` 的地方已处理：
- `src/test/fixtures/web_v1/accounts.snapshot.json`（测试数据，可能需更新）
- `doc/前台界面参考/` 下的参考文件（可选更新）

### 3. 插件账号激活流程

激活账号时的数据流：
```
前端请求 → AccountService.activate_account() → merge_runtime_config() → plugin.activate_account()
```

插件通过 `runtime_config` 获取完整配置，包含 `account_handle`。

---

## 四、代码变更摘要

### 前端变更点

```javascript
// 之前
form: {
    platformId: '',
    accountName: '',
    accountHandle: '',  // 已移除
    authorName: '',
    ...
}

// 之后
form: {
    platformId: '',
    accountName: '',
    authorName: '',
    ...
}
```

### 后端变更点

```python
# api_upsert_account 核心逻辑
plugin_id = payload.get("plugin_id") or payload.get("platformId", "")
account_id = payload.get("account_id") or payload.get("accountId") or ""

# 自动生成 account_id
if not account_id:
    account_id = f"acct_{uuid.uuid4().hex[:12]}"
```

---

## 五、相关文档

- 迁移清单：`doc/项目开发流程/04-现状到目标态迁移与切换清单.md`
- 数据库 Schema：`res/schema/privacy_db_schema.sql`
- 微信插件账号模块：`plugins/plugin-mp.weixin.qq.com/src/account/`

---

## 六、Git 状态

当前有未提交的修改：
```
M src/main/web/routes/accounts.py
M src/main/web/static/js/account_management_workspace.js
```

建议提交信息：
```
feat: 移除前端账号标识输入，改为系统自动生成 account_id

- 移除前端 accountHandle 表单字段和验证
- 后端自动生成 account_id（格式：acct_xxxxxxxxxxxx）
- 兼容前端 camelCase 与后端 snake_case 字段名
- account_handle 保留在数据库，待后续通过接口填充
```
