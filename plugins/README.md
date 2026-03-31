# plugins

## 目的

该目录用于存放平台插件。

本项目中的插件不是宿主平台的内部私有模块，而是通过稳定协议接入的平台能力单元。

因此这里的插件必须同时满足两件事：

1. 代码上可被宿主平台扫描、校验、加载
2. 文档上能让平台侧和插件侧开发者清楚理解目录、入口和接入方式

---

## 当前结论

当前插件目录结构已经满足“最小接入条件”，但还需要继续标准化。

最小接入条件是：

- 插件目录命名为 `plugin-<platform.url>`
- 插件根目录存在 `manifest.json`
- 插件根目录存在 `README.md`
- 插件入口存在 `src/plugin.py`

参考示例：

- [plugin-mp.weixin.qq.com](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/plugins/plugin-mp.weixin.qq.com)

---

## 标准目录结构

推荐每个插件采用如下结构：

```text
plugin-<platform.url>/
├─ manifest.json
├─ README.md
├─ requirements.txt
├─ app.py                  # 可选，仅独立调试入口
├─ src/
│  ├─ plugin.py            # 宿主平台唯一插件入口
│  ├─ plugin_base.py
│  ├─ common/
│  ├─ account/
│  ├─ browser/
│  ├─ login/
│  ├─ publish/
│  ├─ article/
│  ├─ api/
│  ├─ metrics/
│  ├─ comments/
│  ├─ review/
│  ├─ web/
│  └─ storage/
├─ config/
├─ res/
├─ doc/
├─ test/
└─ lib/
```

---

## 必需文件

### `manifest.json`

用途：

- 被宿主平台扫描和校验
- 提供插件基础元信息

至少包含：

- `id`
- `name`
- `version`
- `platform`
- `entry`
- `capabilities`

### `README.md`

用途：

- 说明插件是什么
- 说明插件如何被宿主平台接入
- 说明插件如何独立调试

### `src/plugin.py`

用途：

- 宿主平台唯一认可的插件入口

宿主平台只通过 `manifest.json` 里的 `entry` 指向这个文件来加载插件。

---

## 可选目录

### `config/`

用于：

- 默认配置
- 示例配置
- 独立调试配置模板

### `res/`

用于：

- 插件运行所需静态资源
- 临时目录占位

### `doc/`

用于：

- 模块设计说明
- 协议细节
- 接入说明

### `test/`

用于：

- 插件自身测试

### `lib/`

用于：

- 内置第三方库
- vendored 代码

若使用 `lib/`，应在插件 README 中说明用途及许可证边界。

---

## 可以存在但不属于正式插件结构的目录

这些目录可以在本地开发时存在，但不应作为“正式插件结构”的一部分：

- `.vscode/`
- `.pytest_cache/`
- `__pycache__/`

建议：

1. 本地开发可以保留
2. 打包插件时应排除
3. 文档里不要把它们写成标准结构

---

## 宿主平台如何接入插件

宿主平台接入插件时的标准流程是：

1. 扫描 `plugins/`
2. 读取 `manifest.json`
3. 校验插件基础字段
4. 按 `entry` 动态导入插件入口
5. 调用标准入口对象
6. 读取插件能力与 schema
7. 注册到平台插件注册表

宿主平台不应该：

- 直接 import 插件内部任意业务模块
- 直接读取插件内部私有运行时状态
- 把插件当作平台内部模块硬耦合

---

## 插件必须暴露的能力

详细契约以平台侧文档为准：

- [doc/platform_implementation/contracts.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/contracts.md)

当前宿主平台要求插件入口对象至少实现：

- `get_manifest()`
- `get_capabilities()`
- `get_config_schema()`
- `get_account_schema()`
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

---

## 插件 README 必须说明的内容

每个插件的 `README.md` 至少应补齐：

1. 插件简介
2. 支持的平台
3. 宿主平台入口文件
4. 独立调试入口文件
5. 配置 schema 与账号 schema 说明
6. 支持资源格式
7. 挑战流与消息流说明
8. 目录结构说明
9. 哪些目录只是开发辅助目录

---

## 参考资料

- [README.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/README.md)
- [doc/platform_implementation/contracts.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/contracts.md)
- [doc/项目开发流程/阶段 P0 — 平台侧与插件侧交互规则.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/阶段%20P0%20—%20平台侧与插件侧交互规则.md)
- [doc/项目开发流程/阶段 P0 — 插件开发与接入规则.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/阶段%20P0%20—%20插件开发与接入规则.md)
- [doc/项目开发流程/阶段 P0 — 插件目录与平台对接规范.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/阶段%20P0%20—%20插件目录与平台对接规范.md)
