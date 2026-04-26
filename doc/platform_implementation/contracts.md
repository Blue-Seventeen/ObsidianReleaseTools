# 稳定契约

## 目标

这些契约是并行实现时共享的边界。

除非集成负责人明确更新该文件，否则所有工作流都应将其视为唯一事实来源。

## 1. 核心不变量

### 1.1 平台侧规则

- 平台侧绝不直接访问插件内部实现。
- 平台侧只与 `get_plugin()` 返回的插件入口对象交互。
- 平台侧拥有账号事实来源数据。
- 插件拥有运行期会话、cookie、token、浏览器对象以及本地临时状态。

### 1.2 文章身份规则

- 文件路径不是文章的主身份。
- 文章主身份是 Markdown 文件内部的元数据块。
- 元数据块存储：
  - marker 名称
  - marker 版本
  - `article_id`
  - `content_md5`
  - 已发布平台记录
- `content_md5` 必须基于移除元数据块后的 Markdown 内容计算。

推荐的块结构：

```text
%%Hack3rxReleaseTools
{
  "marker_version": 1,
  "article_id": "art-xxxx",
  "content_md5": "md5-without-block",
  "published_platforms": []
}
%%
```

### 1.3 消息队列规则

- 每个插件维护自己的运行期消息队列。
- 平台只轮询活跃插件。
- 插件返回的消息必须是可序列化的纯数据，不能是函数对象。
- 消息动作以以下字段暴露：
  - `callback_name`
  - `callback_payload`

### 1.4 数据库职责规则

本节是数据库职责的唯一口径。后续模块文档、实现代码和迁移脚本如有冲突，以本节为准。

平台只保留三类核心 SQLite 数据库：

| 数据库 | 默认位置 | 唯一职责 |
| --- | --- | --- |
| `privacy.db` | `res/db/privacy.db` | 账号、凭据、会话、订阅、配额等敏感或隐私数据 |
| `system_runtime.db` | `res/db/system_runtime.db` | 平台自身运行态、插件扫描/安装/市场/更新状态、插件白名单、插件安装日志、配置审计、配置备份元数据 |
| `runtime.db` | 开发 fallback 为 `res/vaults/platform_drafts/.hack3rxPublisher/runtime.db`；真实仓库为 `{vault}/.hack3rxPublisher/runtime.db` | 某个 Obsidian 仓库的文章、目录规则、发布任务、发布记录、插件消息、分析数据 |

数据库边界：

- `plugins.db` 已废弃，`plugin_whitelist` 与 `plugin_install_logs` 归入 `system_runtime.db`。
- `audit.db` 已废弃，`audit_log` 与 `backup_metadata` 归入 `system_runtime.db`；普通运行日志仍写入 `res/logs/`，不进入数据库。
- `res/vaults/platform_drafts/.hack3rxPublisher/runtime.db` 只是未选中真实仓库时的开发 fallback，不是正式用户仓库主库。
- `res/vaults/platform_drafts/` 是平台内置草稿箱仓库，按普通 Obsidian 仓库处理；其运行库固定为 `res/vaults/platform_drafts/.hack3rxPublisher/runtime.db`，不再额外维护 `dev_runtime.db`。
- `res/state/` 只承载非数据库运行态文件，例如 locks、snapshots、配置备份文件；配置备份元数据仍写入 `system_runtime.db`。
ç½®å¤ä»½æä»¶ï¼é
ç½®å¤ä»½å
æ°æ®ä»åå
¥ `system_runtime.db`ã
- `res/runtime/` 已降级为历史兼容目录：只允许迁移器读取旧 `accounts.json`、`platform_config.json`、`audit.db`、`system_runtime.db`，新代码不得写入该目录。
¼å®¹ç®å½ï¼åªå
è®¸è¿ç§»å¨è¯»åæ§ `accounts.json`ã`platform_config.json`ã`audit.db`ã`system_runtime.db`ï¼æ°ä»£ç ä¸å¾åå
¥è¯¥ç®å½ã
- `res/runtime/accounts.json` 已迁入 `privacy.db`；账号元数据、凭据、会话的权威来源均为 `res/db/privacy.db`。
¥ `privacy.db`ï¼è´¦å·å
æ°æ®ãå­æ®ãä¼è¯çæå¨æ¥æºåä¸º `res/db/privacy.db`ã
- `res/runtime/platform_config.json` 已迁入 `res/config/*.json`；平台配置权威来源为 `res/config/`。
¥ `res/config/*.json`ï¼å¹³å°é
ç½®æå¨æ¥æºä¸º `res/config/`ã
- 仓库级数据必须优先落到当前 `RepoContext.runtime_db_path` 指向的 `runtime.db`。
- 系统级运行态不得写入仓库级 `runtime.db`；仓库文章/发布/分析事实不得写入 `system_runtime.db`。

## 2. 插件入口必需方法

平台侧默认插件入口对象存在以下方法：

- `get_manifest()`
- `get_capabilities()`
- `get_config_schema()`
- `get_account_schema()`
- `get_style_templates()`
- `validate_config(payload)`
- `validate_account_context(payload)`
- `activate_account(payload)`
- `get_active_account()`
- `get_session_state()`
- `login(payload)`
- `transform_content(payload)`
- `get_publish_schema()`
- `validate_publish_payload(payload)`
- `create_draft(payload)`
- `publish(payload)`
- `upload_asset(payload)`
- `get_task(task_id)`
- `resolve_challenge(payload)`
- `poll_messages(payload)`
- `ack_messages(payload)`
- `invoke_action_callback(payload)`

## 3. 共享数据模型

这些是契约模型，不一定已是最终 Python 类定义。

### 3.1 PluginRecord

```json
{
  "plugin_id": "plugin-mp.weixin.qq.com",
  "platform": "mp.weixin.qq.com",
  "version": "0.1.0",
  "entry": "src/plugin.py",
  "status": "loaded",
  "capabilities": {}
}
```

### 3.2 AccountRecord

```json
{
  "account_id": "wechat-main",
  "plugin_id": "plugin-mp.weixin.qq.com",
  "display_name": "Main WeChat",
  "is_default": true,
  "config": {},
  "credentials": {},
  "session_summary": {}
}
```

### 3.3 ArticleRecord

```json
{
  "id": 1,
  "article_id": "art-xxxx",
  "current_path": "notes/demo.md",
  "title": "Demo",
  "content_md5": "xxxx",
  "status": "tracked",
  "updated_at": "2026-03-26T10:00:00+08:00"
}
```

### 3.4 ArticlePathRecord

```json
{
  "article_id": "art-xxxx",
  "path": "notes/demo.md",
  "is_current": true,
  "is_deleted": false
}
```

### 3.5 PublishTask

```json
{
  "task_id": "publish-123",
  "plugin_id": "plugin-mp.weixin.qq.com",
  "account_id": "wechat-main",
  "article_id": "art-xxxx",
  "status": "pending",
  "challenge_type": null,
  "error_message": null
}
```

### 3.6 PluginMessage

```json
{
  "message_id": "msg-123",
  "plugin_id": "plugin-mp.weixin.qq.com",
  "account_id": "wechat-main",
  "task_id": "publish-123",
  "level": "error",
  "category": "challenge",
  "status": "pending",
  "action": {
    "callback_name": "open_publish_confirm_page",
    "callback_payload": {
      "task_id": "publish-123"
    }
  }
}
```

## 4. 平台服务门面

推荐使用以下命名，以便各工作流对齐：

- `PluginManagerService`
- `ConfigService`
- `AccountService`
- `MetadataBlockService`
- `ArticleIdentityService`
- `ArticleService`
- `PublishService`
- `PluginMessageBridge`

## 5. 写入集合边界

### 预留归属

- `src/main/common/` 与 `src/main/infra/`：`WS01`
- `src/main/plugin_manager/`（不含 `message_bridge.py`）：`WS02`
- `src/main/parser/` 与 `src/main/articles/`：`WS03`
- `src/main/config/` 与 `src/main/accounts/`：`WS04`
- `src/main/publish/` 与 `src/main/plugin_manager/message_bridge.py`：`WS05`
- `src/main/web/` 与根目录 `app.py`：`WS06`

## 6. 最低验证目标

每个工作流在合并前都应验证自己的范围：

- `WS01`：基础层单元测试
- `WS02`：插件加载与 manifest 校验
- `WS03`：元数据块解析、身份跟踪、路径移动场景
- `WS04`：配置合并与账号激活
- `WS05`：发布任务状态与消息轮询流程
- `WS06`：Flask 路由注册与集成冒烟测试
