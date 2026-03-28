# WS04 配置与账号

## 目标

实现全局配置、插件配置合并、账号事实来源及账号激活状态管理。

## 归属写入集合

- `src/main/config/`
- `src/main/accounts/`
- 配置与账号行为相关测试

## 禁止改动

- `src/main/plugin_manager/`
- `src/main/publish/`
- `src/main/web/`

## 主要任务

1. 增加平台配置存储与加载/合并逻辑。
2. 支持 marker 名称配置、库路径、附件路径、运行时路径与插件扫描路径。
3. 增加基于 `plugin_id` 与 `account_id` 的账号存储。
4. 支持默认账号选择与激活。
5. 将插件级配置与账号级配置分开存储。

## 建议文件

- `src/main/config/service.py`
- `src/main/config/repository.py`
- `src/main/config/schema.py`
- `src/main/config/loader.py`
- `src/main/config/merger.py`
- `src/main/accounts/service.py`
- `src/main/accounts/repository.py`
- `src/main/accounts/models.py`
- `src/main/accounts/validator.py`
- `src/main/accounts/session.py`

## 验收标准

- 全局配置可加载与更新。
- 插件配置和账号配置可按预期合并。
- 账号记录与插件运行时会话状态相互独立。
- 默认账号激活可正常工作。

## 验证

- 配置合并单元测试
- 账号激活与查询单元测试

## 交接

对外暴露清晰的服务 API：

- 获取合并后的运行时配置
- 按插件列出账号
- 激活账号
- 获取当前激活账号摘要
