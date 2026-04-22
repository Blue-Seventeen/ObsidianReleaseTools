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
