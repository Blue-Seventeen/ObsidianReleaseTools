# 产品代码问题记录

> 日期：2026-03-29
> 来源：P7-L2 诊断测试

---

## 问题：PublishDBRepository 与 runtime_db_schema.sql 架构不匹配

### 问题描述

`PublishDBRepository` 使用旧的表结构设计，期望 `publish_tasks` 表包含 `plugin_id`, `account_id` 等列。

但 `runtime_db_schema.sql` 使用了新的架构设计：
- `publish_tasks` 表：包含 `repo_id`, `trigger_source`, `task_type` 等列
- `publish_task_targets` 表：包含 `plugin_id`, `platform_id`, `account_id` 等列

新架构支持一个任务有多个目标（targets），每个目标对应不同的平台。

### 影响范围

- `src/main/publish/db_repository.py` - 需要重构以使用新 schema
- 任何依赖 `PublishDBRepository` 的代码

### 错误信息

```
sqlite3.OperationalError: table publish_tasks has no column named plugin_id
```

### 解决方案

需要重构 `PublishDBRepository` 以适配新的 schema 结构：

1. `create_task()` 需要同时创建 `publish_tasks` 和 `publish_task_targets` 记录
2. `get_task()` 需要关联两个表来获取完整信息
3. `list_tasks()` 需要调整查询逻辑

### 优先级

**中** - 这是架构升级过程中的遗留问题，需要在新架构稳定后修复。

### 临时解决方案

对于当前测试场景，可以：
1. 在 `runtime_db_schema.sql` 中为 `publish_tasks` 添加 `plugin_id`, `account_id` 列作为过渡
2. 或者使用内存中的 mock repository 进行测试

---

## 问题：测试代码 ImportError

### 问题描述

`test_regression_suite.py::TestP2RegressionTests::test_common_error_handling_still_works` 失败：
```
ImportError: cannot import name 'create_error_response' from 'src.main.common.errors'
```

### 影响范围

- 仅测试代码，不影响产品功能

### 解决方案

修复测试代码的 import 语句或移除不存在的导入。

### 优先级

**低** - 测试代码问题

---
