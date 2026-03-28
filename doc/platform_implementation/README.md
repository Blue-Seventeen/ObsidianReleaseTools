# 平台实现包

## 目的

该目录是平台侧并行开发的执行包。

它的存在是为了让多 AI 并行实现更安全：

- 先稳定契约
- 再划分互不重叠的写入集合
- 最后统一集成

当前平台实现应拆分为 5 个并行工作流，加 1 个最终集成工作流。

## 推荐启动顺序

1. 阅读 [contracts.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/contracts.md)
2. 阅读 [workstreams.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/workstreams.md)
3. 为 `WS01` 到 `WS05` 各分配一个 AI
4. 要求每个 AI 严格在其负责的写入集合内工作
5. 合并并验证 `WS01` 到 `WS05`
6. 最后执行 `WS06` 作为集成阶段

## 工作流

| ID | 名称 | 主要归属 |
| --- | --- | --- |
| `WS01` | 基础层 | `src/main/common/`, `src/main/infra/` |
| `WS02` | 插件管理器 | `src/main/plugin_manager/` |
| `WS03` | 文章身份 | `src/main/parser/`, `src/main/articles/` |
| `WS04` | 配置与账号 | `src/main/config/`, `src/main/accounts/` |
| `WS05` | 发布与消息 | `src/main/publish/`, `src/main/plugin_manager/message_bridge.py` |
| `WS06` | Web 集成 | `src/main/web/`, `app.py` |

## 本包文件

- [contracts.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/contracts.md)
- [workstreams.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/workstreams.md)
- [ws01-foundation.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/ws01-foundation.md)
- [ws02-plugin-manager.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/ws02-plugin-manager.md)
- [ws03-article-identity.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/ws03-article-identity.md)
- [ws04-config-accounts.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/ws04-config-accounts.md)
- [ws05-publish-messages.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/ws05-publish-messages.md)
- [ws06-web-integration.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/ws06-web-integration.md)
- [integration-checklist.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/integration-checklist.md)

## 基本规则

- 不更新 `contracts.md` 时，不要修改契约内容。
- 除非明确处于协同集成阶段，不要编辑其他工作流归属的文件。
- 优先新增文件，而不是重写无关脚手架。
- 每个工作流都必须提交自己的测试或验证说明。
