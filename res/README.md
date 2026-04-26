# res

该目录用于存放项目运行资源。

- `db/`：平台级 SQLite 数据库目录，只承载 `privacy.db` 与 `system_runtime.db`。
- `assets/`：项目运行时需要的静态资源。
- `state/`：非数据库运行态文件，例如锁、快照和配置备份文件。
- `vaults/platform_drafts/`：平台内置 Obsidian 草稿箱仓库，fallback 运行库位于 `.hack3rxPublisher/runtime.db`。
- `uploads/`：附件、副本或导入文件。
- `logs/`：平台服务和插件运行日志。

`runtime/` 已废弃，仅供迁移器读取旧版本的 `accounts.json`、`platform_config.json` 和历史数据库；新代码不得向其中写入数据库或配置。
