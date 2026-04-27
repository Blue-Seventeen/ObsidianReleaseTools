# Obsidian Release Tools

Obsidian Release Tools 是一个面向多平台内容发布的本地桌面系统。平台侧负责统一管理 Obsidian 仓库、账号、配置、任务、消息、数据库和前端 API；插件侧负责各目标平台的登录、内容转换、素材上传、草稿创建和平台差异。

唯一全局架构口径见 `doc/platform_implementation/contracts.md`。如果 README、模块说明或参考资料与该文件冲突，以 `contracts.md` 为准。

## 当前主链路

```text
Electron / Web UI
-> Flask routes
-> src/main/services.py
-> PublishService / PublishOrchestrator
-> plugins/plugin-mp.weixin.qq.com/src/plugin.py
-> OpenAPI 优先，浏览器自动化 fallback
-> runtime.db + 系统消息中心回填
```

## 目录速览

| 路径 | 职责 |
| --- | --- |
| `src/main/` | 平台侧后端、服务层、Web API、浏览器管理、发布编排 |
| `src/test/` | 平台侧单元、集成、smoke 测试 |
| `plugins/` | 目标平台插件，当前核心参考实现为微信公众号插件 |
| `res/config/` | 当前生效配置 |
| `res/template_config/` | 配置模板和字段元数据 |
| `res/schema/` | SQLite schema |
| `res/db/` | 平台级本地数据库目录 |
| `res/vaults/platform_drafts/` | 平台内置 Obsidian 草稿箱 fallback 仓库 |
| `res/state/` | 本地非数据库运行态，例如浏览器 profile、锁、快照 |
| `res/logs/` | 本地日志 |
| `res/uploads/` | 本地上传、导入和附件副本 |
| `doc/` | 文档、接口规范、模块说明和前端参考资料 |
| `scripts/` | 开发和验证脚本 |
| `lib/GoogleChromePortable@142.0.7444.135/` | 浏览器自动化使用的便携 Chrome |

`node_modules/`、`.pytest_cache/`、`__pycache__/`、插件 `res/tmp/` 和 `res/state/` 下的浏览器数据都是本地生成产物，不是生产源码。

## 数据库口径

| 数据库 | 位置 | 职责 |
| --- | --- | --- |
| `privacy.db` | `res/db/privacy.db` | 账号、凭据、会话、订阅、配额等隐私数据 |
| `system_runtime.db` | `res/db/system_runtime.db` | 平台运行态、插件扫描/安装/白名单、配置审计、备份元数据 |
| `runtime.db` | `{vault}/.hack3rxPublisher/runtime.db` | 仓库级文章、发布任务、发布记录、插件消息、分析数据 |

未选择用户仓库时，平台使用 `res/vaults/platform_drafts/.hack3rxPublisher/runtime.db` 作为 fallback 仓库运行库。

## 启动

Windows 桌面启动：

```bat
start_electron.bat
```

开发模式启动 Flask：

```bash
python app.py
```

Electron 依赖安装：

```bash
npm install
```

## 验证

配置一致性：

```bash
python src/test/scripts/validate_config_consistency.py
```

核心发布和插件契约回归：

```bash
python -m pytest src/test/integration/test_publish_service.py plugins/plugin-mp.weixin.qq.com/test/test_publish_strategy.py plugins/plugin-mp.weixin.qq.com/test/test_plugin_contract_smoke.py -q
```

服务装配、插件加载和配置回归：

```bash
python -m pytest src/test/integration/test_services_assembly.py src/test/unit/test_plugin_manager_loader.py src/test/unit/test_config_service.py -q
```

## 文档索引

| 文档 | 用途 |
| --- | --- |
| `doc/platform_implementation/contracts.md` | 唯一全局开发契约和架构图 |
| `ELECTRON_SETUP.md` | Electron 安装与启动说明 |
| `res/README.md` | `res/` 目录职责 |
| `doc/API对接规范/` | API 接口规范和对接资料 |
| `doc/模块说明/` | 模块级设计说明 |
| `doc/前台界面参考/` | 前端参考资料，不是生产实现 |
| `plugins/plugin-mp.weixin.qq.com/README.md` | 微信公众号插件说明 |

## 开发约束

- 新平台能力优先以插件形式加入 `plugins/<plugin_id>/`。
- 平台路由只做 HTTP 适配，业务编排进入 `src/main/services.py` 装配的服务层。
- 浏览器生命周期由平台 `src/main/browser/` 统一管理，插件只执行目标平台页面动作。
- 真实账号凭据、Cookie、token、浏览器 profile 和测试公众号敏感信息不得提交 Git。
