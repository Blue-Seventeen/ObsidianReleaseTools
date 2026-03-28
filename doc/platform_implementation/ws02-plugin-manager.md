# WS02 插件管理器

## 目标

实现插件发现、manifest 加载、入口导入、校验与注册表能力。

## 归属写入集合

- `src/main/plugin_manager/`
- 在 `src/test/unit/` 或 `src/test/integration/` 下补充插件加载相关测试

## 禁止改动

- `src/main/plugin_manager/message_bridge.py`
- `src/main/publish/`
- `src/main/web/`

## 主要任务

1. 扫描 `plugins/` 下的目录与 zip 包。
2. 读取并校验 `manifest.json`。
3. 通过 `entry` 导入插件入口。
4. 调用 `get_plugin()`。
5. 按 `contracts.md` 校验必需方法。
6. 注册插件元数据、能力信息与 schema。

## 建议文件

- `src/main/plugin_manager/loader.py`
- `src/main/plugin_manager/validator.py`
- `src/main/plugin_manager/registry.py`
- `src/main/plugin_manager/service.py`
- `src/main/plugin_manager/contracts.py`
- `src/main/plugin_manager/installer.py`

## 验收标准

- 现有微信插件可通过管理器加载。
- 非法插件结构会以清晰错误失败。
- 注册表可按 `plugin_id` 查询插件。

## 验证

- 为 manifest 校验补充单元测试
- 为加载 `plugin-mp.weixin.qq.com` 补充集成测试

## 交接

对外暴露清晰的服务 API：

- 列出插件
- 获取插件
- 获取能力
- 获取配置 schema
- 获取账号 schema
