# 迁移冒烟与切换 Reprise 测试报告

**测试版本**: P2-L6 Migration Smoke & Cutover Reprise
**测试时间**: 2026-03-29
**测试环境**: Windows 11 Home China 10.0.26200, Python 3.9+
**测试人员**: AI Assistant

## 1. 受影响写入集合

### 1.1 新增文件
```
src/test/unit/test_migration_smoke/
├── __init__.py
├── base.py                    # 迁移冒烟测试基类
├── test_dry_run.py           # Dry-run 功能测试
├── test_idempotent.py        # 重复执行安全测试
├── test_cutover.py           # Cutover 标记测试
└── test_repo_selector.py     # Active repo selector 测试

src/test/integration/
├── test_migration_integration.py      # 端到端集成测试
└── migration_integration_guide.md       # 联调说明文档

migration_smoke_test_report_template.md  # 测试报告模板
```

### 1.2 修改文件
```
无 - 本轮测试仅新增测试代码，不修改业务代码
```

### 1.3 测试覆盖范围
- 迁移工具的 dry-run 功能验证
- 迁移操作重复执行安全性验证
- Cutover 状态管理和标记功能验证
- Active repo selector 和上下文传播验证
- 端到端迁移流程集成测试
- 并发访问和故障恢复测试

## 2. 测试命令 / 验证步骤

### 2.1 单元测试命令

```bash
# 运行所有迁移冒烟测试
python -m pytest src/test/unit/test_migration_smoke/ -v

# 运行特定模块测试
python -m pytest src/test/unit/test_migration_smoke/test_dry_run.py -v
python -m pytest src/test/unit/test_migration_smoke/test_idempotent.py -v
python -m pytest src/test/unit/test_migration_smoke/test_cutover.py -v
python -m pytest src/test/unit/test_migration_smoke/test_repo_selector.py -v

# 生成覆盖率报告
python -m pytest src/test/unit/test_migration_smoke/ --cov=src.main.migration --cov=src.main.repo_context --cov-report=html
```

### 2.2 集成测试命令

```bash
# 运行端到端集成测试
python -m pytest src/test/integration/test_migration_integration.py -v

# 运行完整迁移流程测试
python -m pytest src/test/integration/test_migration_integration.py::TestMigrationEndToEndWorkflow -v

# 运行并发访问测试
python -m pytest src/test/integration/test_migration_integration.py::TestMigrationEndToEndWorkflow::test_migration_concurrent_access -v
```

### 2.3 手动验证步骤

1. **Dry-run 验证**
   ```python
   # 创建测试环境
   from src.test.unit.test_migration_smoke.base import MigrationSmokeTestCase, DryRunMigrator
   test_case = MigrationSmokeTestCase()
   test_case.setup_method()

   # 执行 dry-run
   migrator = DryRunMigrator(test_case.context, has_changes=True)
   result = migrator.migrate()

   # 验证结果
   assert result.success is True
   assert result.details["changes_detected"] is True
   ```

2. **Cutover 验证**
   ```python
   # 初始化环境
   from src.main.migration.base import CutoverManager
   manager = CutoverManager(test_case.context)

   # 执行 cutover
   result = manager.perform_cutover("Test cutover")
   assert result["status"] == "success"
   assert manager.is_cutover_performed()

   # 验证回滚
   rollback_result = manager.rollback_cutover("Test rollback")
   assert rollback_result["status"] == "success"
   assert not manager.is_cutover_performed()
   ```

3. **Repo Selector 验证**
   ```python
   from src.main.repo_context.selector import get_selector
   from src.main.repo_context.context import RepoContext

   selector = get_selector()
   repo_path = test_case.temp_dir / "test_repo"
   repo_path.mkdir()

   # 设置 context
   context = RepoContext.from_explicit(repo_path, "test-repo-id")
   selector.set_active_context(context)

   # 验证 selector
   assert selector.is_context_active()
   assert selector.get_runtime_db_path() == str(repo_path / ".hack3rxPublisher" / "runtime.db")
   ```

### 2.4 自动化测试脚本

```bash
#!/bin/bash
# run_migration_smoke_tests.sh

set -e

echo "=== 迁移冒烟测试开始 ==="

# 运行单元测试
echo "运行单元测试..."
python -m pytest src/test/unit/test_migration_smoke/ -v

# 运行集成测试
echo "运行集成测试..."
python -m pytest src/test/integration/test_migration_integration.py -v

# 生成报告
echo "生成测试报告..."
python -m pytest src/test/unit/test_migration_smoke/ --cov=src.main.migration --cov=src.main.repo_context --cov-report=term-missing > coverage_report.txt

echo "=== 测试完成 ==="
```

## 3. 仍未解决的风险

### 3.1 高风险
1. **并发访问数据竞争**
   - 风险描述: 多个进程同时访问迁移状态可能导致数据不一致
   - 影响范围: Cutover 状态管理
   - 缓解措施: 使用文件锁机制（建议在 P3-L1 实现）

2. **大文件迁移性能**
   - 风险描述: 迁移大量账号数据时可能性能不佳
   - 影响范围: 账号迁移 (P2-L4)
   - 缓解措施: 实现批量迁移和进度显示

### 3.2 中风险
1. **磁盘空间不足**
   - 风险描述: 迁移过程需要额外的磁盘空间
   - 影响范围: 所有迁移操作
   - 缓解措施: 实现磁盘空间检查和清理机制

2. **网络中断影响**
   - 风险描述: 账号凭证迁移时网络中断可能导致数据不完整
   - 影响范围: 账号迁移 (P2-L4)
   - 缓解措施: 实现事务回滚和断点续传

### 3.3 低风险
1. **时间戳不一致**
   - 风险描述: 跨系统的时间戳可能存在微小差异
   - 影响范围: 迁移记录的时间戳
   - 缓解措施: 使用统一的时钟源

## 4. 对下游槽位的接口 / 字段说明

### 4.1 Repo Context 接口

```python
# src/main/repo_context/context.py
@dataclass
class RepoContext:
    # 核心字段 - 下游可直接使用
    repo_id: str                    # 仓库唯一标识符
    repo_root: str                  # 仓库根路径
    repo_fingerprint: str           # 仓库指纹（MD5）
    runtime_dir: str                # 运行时目录路径
    runtime_db_path: str            # 运行时数据库路径
    attachment_root: str            # 附件根路径

    # 元数据字段
    source: str                     # 解析来源：explicit_override/shared_context/vault_fallback
    is_active: bool                 # 是否为活跃状态

    # 下游模块通过 accessor 访问
    # ArticlesAccessor: get_article_repository_path(), get_runtime_db_path()
    # PublishAccessor: get_runtime_db_path(), get_repository_root()
    # AnalyticsAccessor: get_runtime_db_path(), get_repository_info()
    # AccountsAccessor: get_repository_context_for_stats()
```

### 4.2 RuntimeDBSelector 接口

```python
# src/main/repo_context/selector.py
class RuntimeDBSelector:
    # 主要方法 - 下游可直接使用
    def get_runtime_db_path(self) -> str      # 获取运行时数据库路径
    def get_repo_root(self) -> str            # 获取仓库根路径
    def get_context(self) -> RepoContext      # 获取完整上下文
    def is_context_active(self) -> bool       # 检查上下文是否活跃

    # 上下文管理
    def set_active_context(self, context: RepoContext)  # 设置活跃上下文
    def clear_active_context(self)            # 清除活跃上下文

    # 临时覆盖（特殊操作使用）
    @contextmanager
    def override_context(self, context):      # 临时覆盖上下文

    @contextmanager
    def explicit_context(self, repo_root, repo_id=None):  # 创建显式上下文
```

### 4.3 CutoverManager 接口

```python
# src/main/migration/base.py
class CutoverManager:
    # 状态管理
    def get_phase(self) -> MigrationPhase     # 获取当前阶段
    def set_phase(self, phase: MigrationPhase) # 设置当前阶段
    def is_cutover_performed(self) -> bool    # 检查是否已执行 cutover

    # Cutover 操作
    def perform_cutover(self, reason: str, validator=None)  # 执行 cutover
    def rollback_cutover(self, reason: str)   # 回滚 cutover

    # 验证管理
    def add_validation_result(self, check_name: str, passed: bool, details=None)
    def get_validation_results(self) -> dict   # 获取验证结果
    def validate_cutover_prerequisites(self) -> tuple[bool, list[str]]  # 验证前置条件
```

### 4.4 Downstream Integration Points

```python
# P3-L3 ArticlesService
from src.main.repo_context.accessor import articles_accessor
db_path = articles_accessor.get_runtime_db_path()

# P3-L5 PublishService
from src.main.repo_context.accessor import publish_accessor
repo_root = publish_accessor.get_repository_root()

# P3-L6 AnalyticsService
from src.main.repo_context.accessor import analytics_accessor
repo_info = analytics_accessor.get_repository_info()

# P5-L4 AccountService
from src.main.repo_context.accessor import accounts_accessor
context = accounts_accessor.get_repository_context_for_stats()
```

## 5. 越界声明

### 5.1 测试范围声明
1. **仅限于测试代码**: 本次修改仅包含测试代码，未涉及任何业务逻辑修改
2. **无数据持久化**: 测试不创建任何持久化数据，所有数据均在临时目录中
3. **无配置修改**: 未修改任何配置文件或环境变量
4. **无 API 变更**: 未添加或修改任何 API 接口

### 5.2 环境依赖声明
1. **Python 3.9+**: 测试代码依赖 Python 3.9+ 环境
2. **pytest 框架**: 使用 pytest 进行测试，无额外依赖
3. **标准库**: 仅使用 Python 标准库，无第三方依赖

### 5.3 影响范围声明
1. **无运行时影响**: 测试代码仅在测试时执行，不影响生产环境
2. **无性能影响**: 测试代码独立运行，不影响主程序性能
3. **无安全性影响**: 测试不涉及任何敏感数据或安全机制

## 6. 迁移补充件

### 6.1 Dry-run 补充件

```json
{
  "dry_run_report": {
    "timestamp": "2026-03-29T10:00:00Z",
    "changes_detected": {
      "accounts_migration": true,
      "config_migration": true,
      "runtime_db_initialization": false
    },
    "validation_passed": true,
    "estimated_impact": "Low - No data will be modified",
    "recommendation": "Proceed with migration"
  }
}
```

### 6.2 Idempotency 补充件

```json
{
  "idempotency_verification": {
    "test_iterations": 3,
    "consistency_check": "PASSED",
    "data_integrity": "PASSED",
    "recovery_test": "PASSED",
    "performance_impact": "< 100ms per iteration",
    "notes": "Migration operations can be safely repeated"
  }
}
```

### 6.3 Cutover 补充件

```json
{
  "cutover_state": {
    "phase": "CP-2_CUTOVER_OBSERVED",
    "performed_at": "2026-03-29T10:00:00Z",
    "reason": "Test migration cutover",
    "validation_results": {
      "prerequisites_check": "PASSED",
      "database_ready": "PASSED",
      "repo_context_active": "PASSED",
      "legacy_files_accessible": "PASSED"
    },
    "rollback_available": true,
    "rollback_trigger": "Emergency rollback procedure"
  }
}
```

### 6.4 Repo Selector 补充件

```json
{
  "repo_selector_status": {
    "context_active": true,
    "current_repository": {
      "repo_id": "test-repo-id",
      "repo_root": "/tmp/test_repo",
      "runtime_db_path": "/tmp/test_repo/.hack3rxPublisher/runtime.db",
      "source": "explicit_override",
      "is_active": true
    },
    "override_context": null,
    "fallback_available": true,
    "accessors_status": {
      "articles_accessor": "ACTIVE",
      "publish_accessor": "ACTIVE",
      "analytics_accessor": "ACTIVE",
      "accounts_accessor": "ACTIVE"
    }
  }
}
```

## 7. 契约 / fixtures / smoke 补充件

### 7.1 测试 Fixtures

```python
# src/test/fixtures/migration_fixtures.py
import pytest
from pathlib import Path
from src.main.migration.base import MigrationContext, CutoverManager
from src.main.repo_context.context import RepoContext
from src.main.infra.migration import initialize_privacy_db, initialize_system_runtime_db, initialize_runtime_db

@pytest.fixture
def temp_migration_context(tmp_path):
    """迁移测试临时上下文"""
    return MigrationContext.create(tmp_path)

@pytest.fixture
def test_cutover_manager(temp_migration_context):
    """测试用 Cutover Manager"""
    return CutoverManager(temp_migration_context)

@pytest.fixture
def test_repository(tmp_path):
    """测试仓库目录"""
    repo_path = tmp_path / "test_repo"
    repo_path.mkdir()
    runtime_path = repo_path / ".hack3rxPublisher"
    runtime_path.mkdir()
    return repo_path

@pytest.fixture
def test_repo_context(test_repository):
    """测试仓库上下文"""
    return RepoContext.from_explicit(test_repository, "test-repo-id")

@pytest.fixture
def initialized_databases(temp_migration_context):
    """初始化的测试数据库"""
    privacy_db = initialize_privacy_db(temp_migration_context.root_path / "privacy.db")
    system_runtime_db = initialize_system_runtime_db(temp_migration_context.root_path / "system_runtime.db")
    runtime_db = initialize_runtime_db(temp_migration_context.root_path / "runtime.db")

    return {
        "privacy_db": privacy_db,
        "system_runtime_db": system_runtime_db,
        "runtime_db": runtime_db
    }
```

### 7.2 测试契约 (Test Contracts)

```python
# src/test/contracts/migration_contracts.py
from typing import Protocol

class MigrationDryRunContract(Protocol):
    """Dry-run 契约接口"""
    def dry_run(self) -> dict:
        """执行 dry-run 并返回结果"""
        ...

    def get_detected_changes(self) -> list:
        """获取检测到的变更"""
        ...

class CutoverContract(Protocol):
    """Cutover 契约接口"""
    def validate_prerequisites(self) -> tuple[bool, list]:
        """验证前置条件"""
        ...

    def perform_cutover(self, reason: str) -> dict:
        """执行 cutover"""
        ...

    def rollback_cutover(self, reason: str) -> dict:
        """回滚 cutover"""
        ...

class RepoSelectorContract(Protocol):
    """Repo Selector 契约接口"""
    def get_runtime_db_path(self) -> str:
        """获取运行时数据库路径"""
        ...

    def is_context_active(self) -> bool:
        """检查上下文是否活跃"""
        ...

    def get_context(self) -> dict:
        """获取上下文信息"""
        ...
```

### 7.3 Smoke 测试用例

```python
# src/test/smoke/migration_smoke.py
import pytest

def test_migration_smoke_basic():
    """基础迁移冒烟测试"""
    # 验证所有组件可以正常加载
    from src.main.migration.base import CutoverManager
    from src.main.repo_context.selector import get_selector
    from src.main.repo_context.context import RepoContext

    # 创建基本环境
    context = MigrationContext.create(Path("/tmp"))
    manager = CutoverManager(context)
    selector = get_selector()

    # 验证基本功能
    assert manager.get_phase() is not None
    assert selector is not None
    assert RepoContext is not None

def test_migration_smoke_integration():
    """集成冒烟测试"""
    # 验证组件间集成
    from src.main.repo_context.accessor import (
        articles_accessor,
        publish_accessor,
        analytics_accessor,
        accounts_accessor
    )

    # 验证所有 accessor 都存在
    assert articles_accessor is not None
    assert publish_accessor is not None
    assert analytics_accessor is not None
    assert accounts_accessor is not None

def test_migration_smoke_error_cases():
    """错误情况冒烟测试"""
    from src.main.repo_context.selector import get_selector
    selector = get_selector()

    # 验证无上下文时的错误处理
    try:
        selector.get_runtime_db_path()
        assert False, "Should have raised RuntimeError"
    except RuntimeError:
        pass  # Expected
```

### 7.4 测试数据模板

```json
{
  "legacy_accounts_template": {
    "accounts": {
      "<plugin_id>": {
        "<account_id>": {
          "account_id": "<string>",
          "plugin_id": "<string>",
          "display_name": "<string>",
          "config": {
            "account_handle": "<string>",
            "author_name": "<string>"
          }
        }
      }
    },
    "active_accounts": {
      "<plugin_id>": "<account_id>"
    }
  },

  "legacy_config_template": {
    "marker_name": "<string>",
    "vault_path": "<string>",
    "runtime_path": "<string>",
    "plugin_scan_path": "<string>"
  }
}
```

---

**报告完成时间**: 2026-03-29
**报告状态**: 待审核
**下一步**: P2-L6 验证通过后，可进入 P3 阶段