# 项目开发流程执行包

## 目的

该目录用于把“多 AI 协同开发”从口头约定变成可执行流程。

这套流程不仅要说明目标态，还要覆盖：

- 现状到目标态的迁移桥
- 当前激活仓库这一共享能力
- 页面 V1 契约冻结件与 contract test
- 验证前移，而不是把主要爆雷点压到最后

---

## 使用顺序

1. 先看 [01-阶段总览.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/01-阶段总览.md)
2. 再看 [04-现状到目标态迁移与切换清单.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/04-现状到目标态迁移与切换清单.md)
3. 再看 [05-页面 V1 契约冻结与前移验证.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/05-页面%20V1%20契约冻结与前移验证.md)
4. 再看 [02-并行工作流矩阵.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/02-并行工作流矩阵.md)
5. 最后按 [03-阶段验收与合并清单.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/03-阶段验收与合并清单.md) 执行验收与合并
6. `doc/platform_implementation/` 下的 `WSxx` 文档仅保留为实现参考，不再作为主排期文档

---

## 主编号规则

- 只保留 `P` 作为主编号，阶段统一使用 `P0` 到 `P7`
- 同一阶段内的并行工作统一写成 `P*-L*`，例如 `P3-L4`
- `WSxx` 只作为旧实现包中的参考别名，不再单独作为排期、合并、日报编号
- `Sxx` 全部废弃，不再继续使用

---

## 本轮已定裁定

- `现状 -> 目标态` 迁移桥固定为三段：
  - 映射冻结：`P1-L4`
  - 兼容桥与一次性迁移：`P2-L4`
  - 迁移冒烟与切换 rehearsal：`P2-L6`
- `当前激活仓库` 固定为共享能力，不再只作为口径说明：
  - owner：`P2-L5`
  - 下游直接依赖：`P3-L3`、`P3-L5`、`P3-L6`、`P5-L4`
- `配额管理` 的 owner 固定为三段：
  - 服务层：`P3-L4`
  - 页面 API / route：`P5-L2`
  - 前端模板接线：`P6-L4`
- 页面 V1 契约冻结件固定由 `P4-L3` 产出：
  - 每页 `snapshot`
  - 每页 `schema`
  - 每页 contract test
- `P4` 到 `P5` 采用“兼容 `pageData` 的 V1 契约 + 共享 adapter”策略
- 在对应页面通过 `P6` 验收前，`P5` 不允许直接废弃整页 `pageData` 装配
- 验证前移到 `P2`、`P4`、`P5`、`P6`，`P7` 只做最终集成，不做第一轮发现问题
- `demo` 插件必须补一轮契约冒烟，作为 `P3` 的退出条件之一

---

## P 与旧 WS 映射

| 主阶段 | 旧 WS 参考 | 当前含义 |
| --- | --- | --- |
| `P0` | 无 | 冻结旧前端、确认事实源和协同边界 |
| `P1` | `WS01` 准备段 | 文档资产落地 + 迁移映射冻结 |
| `P2` | `WS01` | 共享基础层 + 兼容桥 + active repo context |
| `P3` | `WS02`-`WS05` | 领域服务并行，外加 quota 与 demo 插件冒烟 |
| `P4` | `WS06` 准备段 | Web 壳、路由骨架、page adapter、V1 契约冻结 |
| `P5` | `WS06` 页面 API 段 | 页面装配 API 与写接口 |
| `P6` | `WS06` 前端段 | 新模板接真实 API |
| `P7` | `WS06` 集成段 | 集成、回归、旧前端清理 |

---

## 核心原则

- 不跨阶段编码；下一阶段最多允许预读，不允许提前开工和提 PR
- 先稳定迁移桥和共享上下文，再稳定事实源，再稳定页面 API，再接前端模板
- 多 AI 优先按“写入集合”拆分，不按功能名随意拆
- 共享壳、公共 adapter、路由注册器、contract harness 优先于页面并行
- 每个阶段都必须有明确 owner、交付物和退出门槛
- 验证要前移，不能把兼容问题、契约问题、迁移问题都留到 `P7`

---

## 建议的整体顺序

1. `P0` 基线冻结与协同边界
2. `P1` 文档资产可执行化与迁移映射冻结
3. `P2` 共享基础层、迁移桥与 active repo context
4. `P3` 核心领域服务并行
5. `P4` Web 壳、路由骨架、page adapter 与 V1 契约冻结
6. `P5` 页面 API 并行
7. `P6` 前端模板替换并行
8. `P7` 集成、回归、旧前端清理

---

## 本目录文件

- [阶段 P0 — AI 参考资料索引.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/阶段%20P0%20—%20AI%20参考资料索引.md)
- [阶段 P0 — 平台侧与插件侧交互规则.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/阶段%20P0%20—%20平台侧与插件侧交互规则.md)
- [阶段 P0 — 插件开发与接入规则.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/阶段%20P0%20—%20插件开发与接入规则.md)
- [阶段 P0 — 插件目录与平台对接规范.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/阶段%20P0%20—%20插件目录与平台对接规范.md)
- [01-阶段总览.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/01-阶段总览.md)
- [02-并行工作流矩阵.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/02-并行工作流矩阵.md)
- [03-阶段验收与合并清单.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/03-阶段验收与合并清单.md)
- [04-现状到目标态迁移与切换清单.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/04-现状到目标态迁移与切换清单.md)
- [05-页面 V1 契约冻结与前移验证.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/05-页面%20V1%20契约冻结与前移验证.md)
