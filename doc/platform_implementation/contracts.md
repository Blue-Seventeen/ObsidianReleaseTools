# Obsidian Release Tools 全局开发契约

本文件是当前项目的唯一全局开发文档。后续平台侧、插件侧、前端桥接、测试和文档工作如果与本文冲突，以本文为准；如架构事实发生变化，必须先更新本文，再继续实现。

本文用于约束目录、服务、数据、插件和前端协作边界。任何 REST API、插件协议、数据库 schema 或配置字段含义的变更，都必须同步更新本文和对应测试。

## 1. 架构清晰度结论

当前项目已经具备可继续迭代的主结构：平台侧代码集中在 `src/main/`，插件侧代码集中在 `plugins/`，资源和配置集中在 `res/`，文档集中在 `doc/`。发布到微信公众号草稿箱的核心链路已经形成 `平台 API -> PublishService -> PublishOrchestrator -> 微信公众号插件 -> runtime.db/消息中心` 的闭环。

当前推进策略固定为“先完成客户端单机 MVP，再建设独立插件市场服务端”。客户端 MVP 必须先让发布链路、资源仓库、账号、任务、消息、插件管理和本地插件市场全部读写真数据；远程插件市场的 index、包下载、签名、审核、评分、下载量和多源同步放到第二阶段。

仍需统一认知的地方如下：

- `doc/platform_implementation/contracts.md` 是唯一事实来源，README 只作为项目入口和快速说明。
- `doc/前台界面参考/` 是参考资料，不是当前生产前端或后端实现。
- `node_modules/`、`.pytest_cache/`、`__pycache__/`、`res/state/`、`res/logs/`、`res/uploads/`、插件 `res/tmp/` 属于本地依赖、缓存或运行态产物，不应被视为架构模块。
- `res/runtime/` 是历史兼容目录，新代码不得写入；只允许迁移器读取旧版本遗留数据。
- 微信公众号插件内部的 MarkTrans 数据库不纳入平台三类主数据库模型。
- 浏览器初始化、profile 路径、浏览器池、关闭和异常恢复由平台统一管理；插件只拿平台注入的 browser provider 执行目标平台页面动作。

当前架构图：

```mermaid
flowchart TD
    User[用户 / Electron 前端]

    subgraph Frontend[前端与启动层]
        Electron[electron-main.js]
        FlaskEntry[app.py]
        Routes[src/main/web/routes]
        WebUI[src/main/web/templates + static]
    end

    subgraph Platform[平台侧 src/main]
        Services[services.py 服务装配中心]
        Config[config 配置服务]
        Accounts[accounts 账号/凭据/会话]
        Browser[browser BrowserService]
        PluginManager[plugin_manager 插件加载]
        Articles[articles/parser 文章与资源仓库]
        Publish[publish 发布任务编排]
        Messages[messages 消息中心]
        Quota[quota 配额]
        Analytics[analytics 数据分析]
    end

    subgraph Data[数据、配置与运行态]
        ConfigFiles[res/config 当前配置]
        Templates[res/template_config 配置模板]
        PrivacyDB[res/db/privacy.db]
        SystemDB[res/db/system_runtime.db]
        RuntimeDB["{vault}/.hack3rxPublisher/runtime.db"]
        DraftVault[res/vaults/platform_drafts]
        State[res/state 浏览器 profile/锁/状态]
        Logs[res/logs]
        Uploads[res/uploads]
    end

    subgraph Plugin[微信公众号插件]
        Manifest[manifest.json]
        Entry[src/plugin.py 插件入口]
        WechatAccount[account 账号上下文映射]
        WechatAPI[api OpenAPI]
        WechatActions[browser/publish 微信后台页面动作]
        MarkTrans[lib/marktrans 内容转换]
    end

    subgraph External[外部平台]
        WechatOpenAPI[微信公众号 OpenAPI]
        WechatBackend[微信公众号后台浏览器]
    end

    User --> Electron --> FlaskEntry --> Services
    User --> WebUI --> Routes --> Services

    Services --> Config --> ConfigFiles
    Config --> Templates
    Services --> Accounts --> PrivacyDB
    Services --> Browser --> State
    Services --> PluginManager --> SystemDB
    Services --> Articles --> RuntimeDB
    Services --> Publish --> RuntimeDB
    Publish --> Messages --> RuntimeDB
    Services --> Quota
    Services --> Analytics --> RuntimeDB
    Services --> DraftVault
    Services --> Logs
    Services --> Uploads

    PluginManager --> Manifest --> Entry
    Publish -- "临时注入 browser_provider" --> Entry
    Messages -- "action callback 注入 browser_provider" --> Entry
    Entry --> WechatAccount
    Entry --> WechatAPI --> WechatOpenAPI
    Entry --> WechatActions
    WechatActions -- "通过平台 BrowserService 获取 browser/session" --> Browser
    WechatActions --> WechatBackend
    Entry --> MarkTrans
```

## 2. 顶层目录结构

当前源码仓库顶层目录按以下职责理解：

| 路径 | 职责 | 当前判断 |
| --- | --- | --- |
| `src/` | 平台侧 Python 后端、Web API、服务层、测试 | 核心生产代码 |
| `plugins/` | 发布平台插件目录，每个平台一个插件 | 核心生产代码 |
| `res/` | 平台配置、schema、静态资源、本地运行态目录骨架 | 核心资源目录 |
| `doc/` | 全局契约、模块说明、接口规范、参考资料 | 核心文档目录 |
| `scripts/` | 开发、验证、维护脚本 | 核心辅助目录 |
| `lib/GoogleChromePortable@142.0.7444.135/` | 浏览器自动化 fallback 使用的便携 Chrome | 核心运行依赖 |
| `app.py` | Flask 开发启动入口 | 核心入口 |
| `electron-main.js` | Electron 主进程入口 | 核心入口 |
| `electron-preload.js` | Electron preload 桥接 | 核心入口 |
| `electron_entry.py` | Electron 相关 Python 入口 | 核心入口 |
| `start_electron.bat` / `install_electron.bat` | Windows 启动和依赖安装脚本 | 核心入口 |
| `node_modules/` | npm 本地依赖 | 本地生成产物 |
| `.pytest_cache/` | pytest 缓存 | 本地生成产物 |

顶层目录不应再新增临时测试脚本、临时数据库或一次性输出文件。新的平台功能进入 `src/main/<domain>/`，新的插件进入 `plugins/<plugin_id>/`，新的项目级资源进入 `res/` 对应子目录。

## 3. 命名规则

平台侧和插件侧使用不同的命名边界：

- 平台侧模块使用业务域命名，例如 `accounts`、`articles`、`publish`、`plugin_manager`、`quota`、`analytics`。
- 插件目录使用稳定插件 ID，例如 `plugins/plugin-mp.weixin.qq.com/`。
- 插件对外入口固定为 manifest 中的 `entry`，当前微信公众号插件入口为 `src/plugin.py`。
- Obsidian 仓库级运行目录统一使用 `.hack3rxPublisher/`。
- 文章内嵌注释块 marker 名仍可使用 `Hack3rxReleaseTools`，这是文章元数据标记名，不是数据库目录名。
- 旧目录名 `.Hack3rxReleaseTools/` 不再作为数据库或运行目录口径使用。

## 4. 数据与数据库

平台只保留三类核心 SQLite 数据库边界。

| 数据库 | 默认位置 | 权威职责 |
| --- | --- | --- |
| `privacy.db` | `res/db/privacy.db` | 账号、凭据、会话、订阅、配额等隐私或敏感数据 |
| `system_runtime.db` | `res/db/system_runtime.db` | 平台系统运行态、插件扫描、插件安装/市场/白名单、配置审计、备份元数据 |
| `runtime.db` | `{vault}/.hack3rxPublisher/runtime.db` | 某个 Obsidian 仓库的文章、发布任务、发布记录、插件消息、分析数据 |

没有选中真实用户仓库时，平台内置草稿箱作为 fallback Obsidian 仓库使用：

```text
res/vaults/platform_drafts/.hack3rxPublisher/runtime.db
```

数据库边界必须遵守以下规则：

- 账号密钥、Cookie、OpenAPI 凭据、浏览器会话摘要等隐私数据进入 `privacy.db`。
- 插件扫描结果、安装日志、白名单、配置审计和备份元数据进入 `system_runtime.db`。
- 文章、资源仓库索引、发布任务、发布记录、插件消息和仓库级分析数据进入当前仓库的 `runtime.db`。
- 仓库级事实不得写入 `system_runtime.db`，系统级事实不得写入仓库 `runtime.db`。
- `plugins.db` 已废弃，插件白名单和安装日志已归入 `system_runtime.db`。
- `audit.db` 已废弃，配置审计和备份元数据已归入 `system_runtime.db`；普通运行日志写入 `res/logs/`。
- `dev_runtime.db` 已废弃，默认开发运行库由平台草稿箱仓库的 `runtime.db` 承担。
- `analytics.db`、`task_queue.db`、`ops_console.db`、`plugin_manager.db` 不作为主数据库存在；相关职责并入上述三类库。
- `plugins/plugin-mp.weixin.qq.com/lib/marktrans/res/database.db` 和 `database_template.db` 是微信公众号插件内部 MarkTrans 映射库，不纳入平台三类主数据库。

当前客户端 MVP 的数据主干约束如下：

- `ArticleService` 必须通过当前仓库上下文读写 `{vault}/.hack3rxPublisher/runtime.db`，不得再退回纯内存仓储作为生产数据源。
- 仓库 `repo_id` 和 `fingerprint` 必须由仓库路径稳定派生，确保服务重建后仍能读取同一仓库的文章、路径、标签、发布任务和发布记录。
- 文章扫描结果写入 `articles`、`article_paths`、`article_tags`，发布链路继续写入仓库级任务、记录和插件消息表。
- 发布入口必须在创建任务前扫描选中的 Markdown 文件，并使用 `articles.article_id` 的实际存储值关联 `publish_tasks` 与 `publish_records`；不得再把绝对文件路径当作生产 `article_id`。
- 本地插件市场状态写入 `system_runtime.db`，核心表包括 `installed_plugin_snapshots`、`plugin_update_checks`、`plugin_install_logs`、`plugin_operation_logs` 和 `plugin_whitelist`。

## 5. 配置文件

配置分为三层：当前生效配置、模板配置和插件私有配置。

| 路径 | 职责 |
| --- | --- |
| `res/config/*.json` | 平台当前生效配置，运行时读取这里 |
| `res/template_config/*.template.json` | 平台配置模板、字段说明和初始化参考 |
| `plugins/<plugin_id>/config/` | 插件私有默认配置、环境变量样例和插件本地配置说明 |
| `plugins/<plugin_id>/manifest.json` | 插件身份、能力、入口、配置 schema 和发布字段声明 |

配置边界必须遵守以下规则：

- `res/config/*.json` 只保留当前生效值，不混入模板字段元数据。
- 字段说明、默认值描述、初始化策略和模板版本信息放在 `res/template_config/`。
- 真实账号凭据、Cookie、token、浏览器 profile 路径和测试公众号敏感信息不得提交 Git。
- 插件私有配置不得提升为平台全局配置，除非该字段确实被多个插件共享。
- `app.json` 中的平台存储口径以 `storage` 为准：插件扫描路径、平台草稿箱路径、隐私库路径、系统运行库路径和仓库运行目录名都从这里表达。

## 6. 运行态文件

运行态文件不等同于数据库，也不等同于配置。

| 路径 | 职责 |
| --- | --- |
| `res/state/` | 浏览器 profile、锁、快照、临时状态等非数据库运行态文件 |
| `res/logs/` | 平台服务和插件运行日志 |
| `res/uploads/` | 上传、导入、附件副本等本地文件 |
| `plugins/<plugin_id>/res/tmp/` | 插件内部临时文件，例如调试截图、临时素材 |
| `res/runtime/` | 仅历史兼容读取，不是当前运行态主路径 |

新代码不得向 `res/runtime/` 写入 `accounts.json`、`platform_config.json` 或数据库文件。迁移器可以读取旧 `res/runtime/accounts.json`、`res/runtime/platform_config.json`、`res/runtime/audit.db`、`res/runtime/system_runtime.db`，但迁移后的权威来源分别是 `privacy.db`、`res/config/` 和 `system_runtime.db`。

## 7. 浏览器管理契约

浏览器生命周期属于平台能力，不属于插件私有能力。平台侧统一负责：

- 解析浏览器可执行文件路径、headless、代理等全局运行参数。
- 按 `plugin_id + account_id` 管理持久 browser profile。
- 创建、复用、关闭和回收浏览器对象。
- 管理浏览器锁、异常恢复、登录态目录和后续可扩展的截图/录屏/调试能力。
- 在发布任务和消息 action callback 调用插件前，临时注入 `browser_provider`。

插件侧只负责：

- 使用平台注入的 `browser_provider` 获取账号级 browser session。
- 打开目标平台页面、识别登录状态、填写表单、上传封面、保存草稿。
- 把页面动作结果转换为标准插件返回结构。
- 在没有平台注入 provider 的历史调用场景下，保留兼容 fallback，但新链路必须优先使用平台 provider。

`browser_provider` 是运行期对象，不得写入 `runtime.db`、插件消息、challenge payload、配置文件或日志原文。需要持久化的只能是可序列化的摘要，例如：

```json
{
  "browser_context": {
    "managed_by": "platform",
    "plugin_id": "plugin-mp.weixin.qq.com",
    "account_id": "wechat-main",
    "task_id": "publish-xxx"
  }
}
```

## 8. 核心代码入口

平台启动入口如下：

- `start_electron.bat`：Windows 用户启动脚本，负责检查/安装 Electron 依赖并启动应用。
- `electron-main.js`：Electron 主进程，负责启动 Python Flask 服务、创建窗口、处理关闭流程。
- `electron-preload.js`：Electron preload，负责前端与本地能力的安全桥接。
- `app.py`：Flask 开发入口，调用 `src/main/web/app.py:create_app()`。
- `src/main/web/app.py`：创建 Flask app，初始化服务并注册路由。
- `src/main/services.py`：平台服务装配中心，负责配置服务、数据库、插件管理、账号、文章、发布、配额、分析和迁移组件的组装。
- `src/main/browser/`：平台浏览器生命周期、browser provider 和账号级 browser session 管理。

平台核心域模块如下：

| 模块 | 职责 |
| --- | --- |
| `src/main/config/` | 配置 schema、loader、service、配置审计 |
| `src/main/infra/` | SQLite、迁移等基础设施 |
| `src/main/plugin_manager/` | 插件发现、加载、manifest 解析和能力缓存 |
| `src/main/accounts/` | 账号元数据、隐私库、凭据和会话上下文 |
| `src/main/browser/` | 浏览器生命周期、profile、browser provider 和 session 管理 |
| `src/main/articles/` | 文章管理与资源仓库基础能力 |
| `src/main/parser/` | Markdown 与文章内容解析 |
| `src/main/repo_context.py` | 当前 Obsidian 仓库上下文和 runtime.db 选择 |
| `src/main/publish/` | 发布任务、编排、挑战、消息和发布记录 |
| `src/main/quota/` | 平台配额查询和汇总 |
| `src/main/analytics/` | 分析数据查询和聚合 |
| `src/main/web/` | Flask 路由、页面模板、前端静态资源 |

测试目录位于 `src/test/`，按 `unit`、`integration`、`smoke` 等层级组织。插件测试位于插件自己的 `test/` 目录。

## 9. 平台侧架构

平台侧职责是统一管理，不直接侵入插件内部实现。

平台侧必须承担：

- 读取平台配置和模板配置。
- 初始化三类数据库边界。
- 维护当前仓库上下文和平台草稿箱 fallback。
- 扫描、加载和展示插件。
- 维护账号元数据、凭据和会话上下文。
- 统一管理浏览器对象、账号级 profile 和运行期 browser provider。
- 创建发布任务，持久化任务、记录和消息。
- 将插件消息同步到系统消息中心。
- 向前端提供稳定 REST API。

平台侧不得承担：

- 直接调用插件内部非入口类完成发布。
- 直接访问微信公众号后台私有页面完成业务动作。
- 把插件内部数据库纳入平台三类主数据库。
- 把真实凭据、Cookie、token 或浏览器 profile 提交仓库。
- 让插件各自随意创建和管理长期浏览器对象。

`src/main/services.py` 是当前平台服务图的事实入口。新增服务应通过该文件装配，避免在路由层临时 new 服务造成状态分叉。

## 10. 插件侧架构

插件是平台能力扩展边界。平台只依赖插件 manifest 和插件入口对象，不依赖插件内部文件结构。

插件必须提供或逐步补齐以下标准能力：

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

插件返回结构统一使用以下兼容形状：

```json
{
  "ok": true,
  "code": "OK",
  "message": "",
  "result": {},
  "task": {},
  "challenge": null,
  "errors": [],
  "meta": {}
}
```

微信公众号插件当前核心入口：

- `plugins/plugin-mp.weixin.qq.com/manifest.json`：插件身份、能力和发布字段声明。
- `plugins/plugin-mp.weixin.qq.com/src/plugin.py`：平台可见插件入口。
- `plugins/plugin-mp.weixin.qq.com/src/account/`：账号上下文和凭据解析。
- `plugins/plugin-mp.weixin.qq.com/src/api/`：微信公众号 OpenAPI 封装。
- `plugins/plugin-mp.weixin.qq.com/src/browser/`：微信后台页面动作封装和历史兼容浏览器 fallback；新链路优先使用平台注入 provider。
- `plugins/plugin-mp.weixin.qq.com/src/publish/`：发布到草稿、OpenAPI 优先、浏览器 fallback、任务状态和运行态。
- `plugins/plugin-mp.weixin.qq.com/lib/marktrans/`：Markdown 到微信公众号图文格式转换依赖。

本地插件市场属于平台侧能力，不属于远程服务端能力。当前阶段以已扫描插件和 `system_runtime.db` 持久化状态生成 marketplace 卡片，支持本地安装态、启停持久化、配置保存、卸载记录、白名单和更新检查占位。独立服务端插件市场只在客户端 MVP 稳定后启动。

## 11. 发布到草稿链路

当前主链路只定义“发布到草稿”，不自动点击真实发表。

用户流程：

```text
资源仓库选择文章/资源
-> 点击发布
-> 选择发布账号
-> 配置标题、作者、摘要、封面、样式等发布参数
-> 点击发布到草稿
-> 平台创建任务
-> 插件优先 OpenAPI 创建草稿
-> OpenAPI 失败时写入消息中心并自动切换浏览器 fallback
-> 回填任务、发布记录和插件消息
```

平台 API 主入口保持 `/api/publish/execute`。平台负责把前端 payload 归一为插件调用上下文，至少包含：

- `plugin_id`
- `account_ids`
- `file_paths`
- `publish_type=draft`
- `config`
- `publish_strategy=openapi_then_browser`

平台归一化前必须先执行文章解析：

- 若 `file_paths` 指向未扫描 Markdown，平台先调用 `ArticleService.scan_file()` 写入仓库级 `articles`。
- 若文章没有内嵌元数据块，平台使用运行库中的 synthetic `article_id` 作为任务和记录外键。
- 发布响应按真实业务状态统计 `success_count`、`waiting_challenge_count`、`failed_count`，`waiting_challenge` 不得被计入成功草稿。

凭据使用顺序由插件执行，但平台必须注入该账号可用上下文。微信公众号插件策略固定为：

```text
OpenAPI appid/appsecret
-> 浏览器持久登录态
-> Cookie
-> 账号密码或人工登录挑战
```

OpenAPI 成功时，插件返回 `draft_id` 或 `media_id`，平台写入发布记录。浏览器 fallback 成功时，插件应尽量返回 `backend_edit_url`、`backend_app_id`、`backend_file_id`；平台把这些值写入发布记录地址，便于任务页或文章页打开后台草稿。OpenAPI 缺凭据、接口错误、token 错误、配额不足、素材上传失败或草稿创建失败时，插件必须产生 warning 或 error 消息，并自动进入浏览器 fallback。

浏览器 fallback 必须通过平台 `BrowserService` 使用账号级持久 profile。若已经登录，插件创建图文草稿并在后台草稿箱识别到新草稿后返回成功；若未登录，任务进入 `waiting_challenge`，前端通过消息中心或任务详情展示打开登录页、继续发布等动作。

任务最终状态只允许进入以下业务结果之一：

- `success`：草稿创建成功，记录已回填。
- `failed`：OpenAPI 和 fallback 均失败，错误已回填。
- `waiting_challenge`：需要扫码、人工确认或继续执行。

## 12. Web 路由与前端边界

`src/main/web/routes/register.py` 是平台路由注册中心。当前主要路由域包括：

- `health.py`：健康检查。
- `console.py`：页面渲染和工作台入口。
- `plugins.py`：插件中心 API。
- `settings.py`：系统设置 API。
- `accounts.py`：账号管理 API。
- `articles.py`：资源仓库和文章 API。
- `publish.py`：发布任务和发布入口 API。
- `messages.py`：系统消息中心 API。
- `analytics.py`：数据分析与概览 API。
- `quotas.py`：配额 API。
- `fs_monitor.py`：文件系统监控 API。

前端静态资源位于 `src/main/web/static/`，页面模板位于 `src/main/web/templates/`。前端已完成的 UI 不应重构；后续只补接口绑定、错误态和缺失页面。

生产页面的数据入口统一使用非 mock 路由，例如 `/api/overview/page-data`、`/api/resource-repository/page-data`、`/api/analytics/page-data`、`/api/quotas/page-data`、`/api/settings/page-data` 和 `/api/plugins/page-data`。`/api/mock/*` 只允许作为历史兼容或测试夹具存在，新增页面和新增前端入口不得继续依赖 mock 路由。

本地插件市场当前开放的客户端 MVP 接口包括 `GET /api/plugins/marketplace`、`POST /api/plugins/install-from-marketplace`、`POST /api/plugins/check-updates`、`POST /api/plugins/<plugin_id>/update`、`POST /api/plugins/<plugin_id>/config`、`POST /api/plugins/uninstall` 和插件白名单 CRUD。

`src/main/web/static/backup/` 和 `src/main/web/templates/backup/` 已标记为历史备份目录，不是当前生产 UI。新代码不得从这些目录 import、render 或复制作为默认实现。

路由层边界：

- 路由层只负责 HTTP 参数读取、调用 `get_services()` 获取服务、返回标准 JSON/模板响应。
- 核心业务编排必须进入 `src/main/services.py` 装配的服务或对应领域服务。
- 路由层不得直接 new 核心服务、直接打开 SQLite 连接、直接写运行库或直接调用插件内部非入口类。
- 如确需临时兼容旧路径，必须有测试约束，且在本文记录迁移方向。

该边界由 `src/test/unit/test_web_route_architecture.py` 约束。

## 13. 文档边界

文档按以下层级维护：

- `doc/platform_implementation/contracts.md`：唯一全局事实来源。
- `README.md`：项目入口、启动方式、快速说明和指向本文的链接。
- `res/README.md`：`res/` 目录职责简述。
- `doc/API对接规范/`：接口设计和接入资料。
- `doc/模块说明/`：各模块设计说明。
- `doc/前台界面参考/`：前端参考资料，不是生产实现。

后续禁止新增另一份“全局架构真相”文档。如果需要审计报告，应将结论合并回本文或在报告中明确本文为准。

## 14. 扫码登录职责边界

扫码登录遵循“平台托管浏览器，插件实现平台登录语义”的边界：

- 平台负责创建二维码登录任务、打开和关闭浏览器对象、分配临时或账号级 profile、暴露二维码图片 URL、保存最终账号凭据和会话摘要。
- 插件负责目标平台登录页 URL、二维码元素定位、二维码截图、扫码/确认/过期/成功状态判断、cookie/token/account summary 提取。
- 平台调用插件入口只使用 `start_qrcode_login(payload)`、`poll_qrcode_login(payload)`、`refresh_qrcode_login(payload)`、`cancel_qrcode_login(payload)`。
- 这些入口统一返回 `ok / code / message / result / task / challenge / errors / meta`，其中 `result.credentials` 和 `result.session_summary` 只在登录成功时返回。
- `browser`、`tab`、`browser_session` 等对象只能作为运行时参数从平台传给插件，不得写入数据库、配置、消息 payload 或日志原文。
- `src/main/infra/browser_manager.py` 是历史兼容入口，新扫码登录和新发布链路不得继续依赖它；统一使用 `src/main/browser/BrowserService`。

扫码登录数据流如下：

```mermaid
sequenceDiagram
    participant UI as 前端账号页
    participant Route as /api/accounts/qrcode-login
    participant Worker as QrcodeLoginWorker
    participant Browser as BrowserService
    participant Plugin as 微信公众号插件
    participant Privacy as privacy.db

    UI->>Route: start(plugin_id, account_id?)
    Route->>Worker: 创建后台任务
    Worker->>Browser: create_task_session()
    Browser-->>Worker: browser/session/tab
    Worker->>Plugin: start_qrcode_login(browser, tab, qr_save_path)
    Plugin-->>Worker: waiting_scan + qr_image_path
    UI->>Route: status(task_id)
    Route-->>UI: qr_image_url + task status
    Worker->>Plugin: poll_qrcode_login(task_id)
    Plugin-->>Worker: scanned / logged_in / expired / error
    Worker->>Privacy: 登录成功后保存 credentials/session_summary
    Worker->>Browser: release_session(close=true)
```

## 15. 后续清理建议

已收敛事项：

- README 已压缩为项目入口索引，完整架构口径回收到本文。
- `doc/前台界面参考/`、Web `backup/` 目录、`res/state/`、`res/logs/`、`res/uploads/` 已增加非生产/运行态说明。
- UTF-8 下核心入口文档和注释可读；若终端显示乱码，优先检查终端编码。
- 平台路由服务边界和微信公众号插件协议已有测试约束。

后续仍可继续清理的事项：

- 确认 `src/main/accounts/test_service.py` 是否应迁入 `src/test/`，避免生产包内出现测试命名。
- 为每个新平台插件提供一份最小模板，复用微信公众号插件的 manifest、账号、发布、消息和测试结构。
- 逐步把插件 `src/browser/` 中的浏览器初始化职责迁出，只保留目标平台页面动作和选择器封装。
