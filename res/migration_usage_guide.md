# 兼容桥与一次性迁移执行器使用指南

## 概述

本组件实现了从 legacy 状态到目标态存储方案的完整迁移支持，包括：
- Legacy read/write 兼容桥
- One-shot 迁移执行器
- Cutover 标记与迁移报告
- 4条主线的完整迁移：runtime_path、accounts.json、内存发布仓储、active repo

## 核心组件

### 1. MigrationContext
迁移上下文，包含所有迁移需要的路径和数据库实例。

```python
from src.main.migration.base import MigrationContext

# 创建迁移上下文
context = MigrationContext.create(root_path=Path("/project/path"))
```

### 2. OneShotMigrator
一次性迁移执行器，协调所有迁移步骤。

```python
from src.main.migration.one_shot_migrator import OneShotMigrator

# 创建迁移执行器
migrator = OneShotMigrator(context, dry_run=True)

# 执行迁移
result = migrator.migrate()

# 执行 cutover
result = migrator.perform_cutover("生产环境切换")

# 回滚迁移
result = migrator.rollback()
```

### 3. LegacyReadBridge / LegacyWriteBridge
兼容桥，支持 CP-1 期间的读写操作。

```python
from src.main.migration.compatibility_bridge import LegacyReadBridge, LegacyWriteBridge

# 配置兼容桥
bridge_config = BridgeConfig(
    target_first_read=True,  # 优先读目标态
    dual_write_legacy=False,  # legacy 目录只读导入，不再双写
    projection_enabled=False  # 不再生成 res/runtime legacy 投影文件
)

# 创建读桥
read_bridge = LegacyReadBridge(context, bridge_config)

# 创建写桥
write_bridge = LegacyWriteBridge(context, bridge_config)

# 使用兼容桥读取数据
accounts = read_bridge.read_accounts("mp.weixin.qq.com")

# 使用兼容桥写入数据
write_bridge.write_account(account_data)
```

### 4. CutoverManager
Cutover 管理器，负责迁移状态标记和验证。

```python
from src.main.migration.base import CutoverManager

cutover_manager = CutoverManager(context)

# 检查当前阶段
phase = cutover_manager.get_phase()

# 执行 cutover
cutover_manager.perform_cutover("生产环境切换")

# 回滚 cutover
cutover_manager.rollback_cutover("紧急回滚")
```

## 使用流程

### 1. 准备阶段

```python
# 创建迁移上下文
context = MigrationContext.create()

# 初始化数据库（在生产环境中需要在适当位置调用）
context.privacy_db = SQLiteDatabase("res/db/privacy.db")
context.system_runtime_db = SQLiteDatabase("res/db/system_runtime.db")
context.runtime_db = SQLiteDatabase("res/vaults/platform_drafts/.hack3rxPublisher/runtime.db")
```

### 2. Dry-run 检查

```python
migrator = OneShotMigrator(context, dry_run=True)
result = migrator.dry_run_check()

if not result.success:
    print("Dry-run 失败:", result.warnings)
    # 解决问题后重试
```

### 3. 执行迁移

```python
# 执行完整迁移
migrator = OneShotMigrator(context, dry_run=False)
result = migrator.migrate()

if result.success:
    print("迁移成功")
else:
    print("迁移失败:", result.error)
```

### 4. 执行 Cutover

```python
# 验证 cutover 前提条件
passed, warnings = cutover_manager.validate_cutover_prerequisites()

if passed:
    # 执行 cutover
    result = migrator.perform_cutover("生产环境切换")

    if result.success:
        print("Cutover 成功")
    else:
        print("Cutover 失败:", result.error)
else:
    print("Cutover 前提条件不满足:", warnings)
```

### 5. 生成报告

```python
# 迁移报告
if migrator.report:
    report_path = context.migration_dir / "migration_report.json"
    migrator.report.save(report_path)
    print("报告已保存:", report_path)

# 状态报告
summary = migrator.get_migration_summary()
print("迁移摘要:", json.dumps(summary, indent=2))
```

## CLI 使用

### 命令行工具

```bash
# Dry-run 检查
python -m src.main.migration dry-run --root /project/path

# 执行迁移
python -m src.main.migration migrate --root /project/path

# 执行 cutover
python -m src.main.migration cutover --root /project/path --reason "生产环境切换"

# 查看状态
python -m src.main.migration status --root /project/path

# 生成报告
python -m src.main.migration report --output /output/path --root /project/path
```

## 服务集成

在 Flask 应用中集成迁移组件：

```python
from flask import Flask
from src.main.services import init_app_services, get_migration_context

app = Flask(__name__)

# 初始化服务（包含迁移组件）
services = init_app_services(app, root_path=Path("/project/path"))

# 在需要的地方获取迁移上下文
def get_vault_runtime_db(vault_path: Path):
    """获取指定 vault 的运行时数据库"""
    context = get_migration_context(app)
    repo_selector = services.legacy_write_bridge._migrators["repo_selector"]
    return repo_selector.resolve_runtime_db_path(repo_root=str(vault_path))
```

## 迁移阶段说明

### CP-0：桥接前
- 现状代码仍以 legacy 结构为主
- 不允许新增依赖 legacy 的新功能
- 可以进行 dry-run 和准备工作

### CP-1：桥接期
- target-first 读取
- legacy fallback 读取
- 必要时 dual-write 或生成 legacy 投影
- 主要迁移在这个阶段进行

### CP-2：cutover 后观察期
- 应用路径只读 target
- legacy 文件只作为归档与回滚输入
- 系统已经切换到目标态存储

## 最佳实践

1. **先做 dry-run**：在生产环境迁移前，务必执行 dry-run 检查
2. **备份重要数据**：迁移前备份配置文件和账号数据
3. **逐步验证**：每完成一个步骤，验证数据完整性
4. **监控日志**：密切监控迁移过程中的日志和错误
5. **准备回滚**：确保回滚方案可用，必要时可以快速回退

## 故障排除

### 常见问题

1. **迁移失败**
   - 检查数据库文件权限
   - 验证配置文件格式
   - 查看详细错误日志

2. **Cutover 验证失败**
   - 确保所有数据库已初始化
   - 检查是否还有未完成的发布任务
   - 验证共享 repo context 是否建立

3. **兼容桥不工作**
   - 检查 BridgeConfig 配置
   - 验证数据在目标态的存在
   - 确保 fallback 路径正确

### 回滚流程

如果迁移过程中出现问题：

1. 记录错误和当前状态
2. 执行迁移回滚：`migrator.rollback()`
3. 恢复系统到 CP-1 阶段
4. 分析问题并修复
5. 重新执行迁移

## 注意事项

1. 迁移过程中不要停止应用服务
2. 确保 disk space 足够存储新的数据库文件
3. 大账号迁移可能需要较长时间
4. cutover 后会停止 legacy 写入，请确保所有依赖已迁移完成
5. 定期备份迁移报告和配置文件
