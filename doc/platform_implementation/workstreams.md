# 工作流矩阵

## 依赖视图

```mermaid
flowchart TD
    WS01["WS01 基础层"] --> WS02["WS02 插件管理器"]
    WS01 --> WS03["WS03 文章身份"]
    WS01 --> WS04["WS04 配置与账号"]
    WS01 --> WS05["WS05 发布与消息"]
    WS02 --> WS05
    WS03 --> WS05
    WS04 --> WS05
    WS02 --> WS06["WS06 Web 集成"]
    WS03 --> WS06
    WS04 --> WS06
    WS05 --> WS06
```

## 并行策略

最安全的拆分方式是：

- 先启动 `WS01`，但无需等待其完全打磨完毕。
- 一旦 `WS01` 将契约稳定下来，`WS02`、`WS03`、`WS04`、`WS05` 可并行执行。
- `WS06` 作为最终集成阶段最后执行。

## 汇总表

| ID | 是否可并行 | 主要写入集合 | 依赖 | 产出 |
| --- | --- | --- | --- | --- |
| `WS01` | 是 | `src/main/common/`, `src/main/infra/` | 无 | 共享工具与 DB/日志/缓存基础能力 |
| `WS02` | 是 | `src/main/plugin_manager/`（不含 `message_bridge.py`） | `WS01` 契约 | 插件扫描/加载/注册流水线 |
| `WS03` | 是 | `src/main/parser/`, `src/main/articles/` | `WS01` 契约 | 元数据块解析与文章身份跟踪 |
| `WS04` | 是 | `src/main/config/`, `src/main/accounts/` | `WS01` 契约 | 配置合并与账号事实来源 |
| `WS05` | 是 | `src/main/publish/`, `src/main/plugin_manager/message_bridge.py` | `WS01` + `WS02-WS04` 契约 | 发布编排与插件消息桥接 |
| `WS06` | 否，最终阶段 | `src/main/web/`, `app.py` | `WS01-WS05` | 集成后的 Flask 应用与 API 路由 |

## 合并顺序

1. `WS01`
2. `WS02`
3. `WS03`
4. `WS04`
5. `WS05`
6. `WS06`

`WS02` 到 `WS05` 可以独立评审，但集成仍应按上述顺序执行。

## 冲突规避规则

- 若两个工作流需要同一接口，应先将接口写入文档，而不是直接改动零散代码。
- 若某工作流依赖尚未合并的模块，应先基于 `contracts.md` 中的契约编码。
- 并行执行期间不要重命名顶层服务模块。
