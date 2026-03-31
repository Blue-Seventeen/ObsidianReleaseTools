# 迁移冒烟与切换联调说明

## 概述

本文档提供了迁移冒烟测试和切换功能的联调指南，包括测试方法、故障排查和最佳实践。

## 测试环境设置

### 基本环境要求

- Python 3.9+
- pytest
- 项目代码完整

### 测试数据准备

```bash
# 创建临时测试目录
export TEST_DIR=$(mktemp -d)

# 准备测试仓库
mkdir -p $TEST_DIR/repo1/.hack3rxPublisher
mkdir -p $TEST_DIR/repo1/attachments
mkdir -p $TEST_DIR/repo2/.hack3rxPublisher

# 准备 legacy 数据
cat > $TEST_DIR/runtime/accounts.json << 'EOF'
{
  "accounts": {
    "test-plugin": {
      "test-account": {
        "account_id": "test-account",
        "plugin_id": "test-plugin",
        "display_name": "Test Account",
        "config": {
          "account_handle": "test_handle",
          "author_name": "Test Author"
        }
      }
    }
  },
  "active_accounts": {
    "test-plugin": "test-account"
  }
}
EOF

cat > $TEST_DIR/runtime/platform_config.json << 'EOF'
{
  "marker_name": "test-marker",
  "vault_path": "/test/vault",
  "runtime_path": "/test/runtime",
  "plugin_scan_path": "/test/plugins"
}
EOF
```

## 测试运行指南

### 1. 单元测试

```bash
# 运行所有迁移冒烟测试
python -m pytest src/test/unit/test_migration_smoke/ -v

# 运行特定测试
python -m pytest src/test/unit/test_migration_smoke/test_dry_run.py -v
python -m pytest src/test/unit/test_migration_smoke/test_cutover.py -v
python -m pytest src/test/unit/test_migration_smoke/test_repo_selector.py -v

# 生成覆盖率报告
python -m pytest src/test/unit/test_migration_smoke/ --cov=src.main.migration --cov=src.main.repo_context --cov-report=html
```

### 2. 集成测试

```bash
# 运行集成测试
python -m pytest src/test/integration/test_migration_integration.py -v

# 运行端到端测试
python -m pytest src/test/integration/test_migration_integration.py::TestMigrationEndToEndWorkflow -v
```

### 3. 性能测试

```bash
# 测试重复执行性能
python -m pytest src/test/unit/test_migration_smoke/test_idempotent.py -v --duration=10

# 测试并发访问
python -m pytest src/test/integration/test_migration_integration.py::TestMigrationEndToEndWorkflow::test_migration_concurrent_access -v
```

## 测试结果解读

### Dry-run 测试结果

成功标志：
- `changes_detected`: true/false (根据实际情况)
- success: true
- 无错误信息

失败标志：
- success: false
- 包含 error 字段

### Cutover 测试结果

成功标志：
- phase: CP-2_CUTOVER_OBSERVED
- cutover_performed: true
- validation_results 中所有检查通过

失败标志：
- phase 仍为 CP-1_BRIDGE_ACTIVE
- cutover_performed: false
- validation_results 中有失败的检查

### Repo Selector 测试结果

成功标志：
- selector.is_context_active() == true
- selector.get_runtime_db_path() 返回有效路径
- 所有 accessor 正常工作

失败标志：
- 抛出 RuntimeError
- 返回无效路径

## 故障排查

### 常见问题 1: Cutover 验证失败

**现象**: `Cutover validation failed`

**原因**: 前置条件未满足

**排查步骤**:
1. 检查数据库是否初始化
```python
from src.main.migration.base import CutoverManager
manager = CutoverManager(context)
passed, warnings = manager.validate_cutover_prerequisites()
print("Passed:", passed)
print("Warnings:", warnings)
```

2. 检查配置目录是否存在
```python
config_dir = context.root_path / "res" / "config"
print("Config dir exists:", config_dir.exists())
```

### 常见问题 2: Repository Context 不可用

**现象**: `No valid active repository context available`

**排查步骤**:
1. 检查 context 是否有效
```python
from src.main.repo_context.selector import get_selector
selector = get_selector()
print("Context active:", selector.is_context_active())

if selector.is_context_active():
    context = selector.get_context()
    print("Context valid:", context.validate())
```

2. 检查运行时目录
```python
runtime_path = Path(context.runtime_dir)
print("Runtime dir exists:", runtime_path.exists())
```

### 常见问题 3: 重复执行不安全

**现象**: 重复执行导致数据不一致

**排查步骤**:
1. 检查幂等性保护
```python
# 第一次执行
result1 = migrator.migrate()
print("Result 1:", result1.success)

# 第二次执行
result2 = migrator.migrate()
print("Result 2:", result2.success)
print("Results equal:", result1.details == result2.details)
```

2. 检查数据库状态
```python
# 检查数据库记录数
count_before = len(db.fetch_all("SELECT * FROM accounts"))
# 执行迁移
migrator.migrate()
count_after = len(db.fetch_all("SELECT * FROM accounts"))
print("Record count unchanged:", count_before == count_after)
```

## 最佳实践

### 1. 测试数据管理

- 每个测试使用独立的临时目录
- 测试结束后清理临时文件
- 使用 fixtures 重置测试状态

### 2. 测试隔离

- 使用 `setup_method` 和 `teardown_method` 确保测试隔离
- 重置全局状态（如 selector）
- 使用 mock 避免外部依赖

### 3. 性能考虑

- Dry-run 测试应该快速执行（< 1秒）
- 并发测试验证线程安全性
- 避免在测试中创建大文件

### 4. 错误处理

- 使用 pytest.raises 测试预期异常
- 提供有意义的错误信息
- 记录测试失败的具体原因

## 集成测试场景

### 场景 1: 完整迁移流程

```python
def test_complete_migration_flow():
    # 1. 准备 legacy 数据
    create_legacy_files()

    # 2. 初始化数据库
    initialize_databases()

    # 3. 设置 repo context
    setup_repo_context()

    # 4. 执行 cutover
    perform_cutover()

    # 5. 验证结果
    verify_migration_results()
```

### 场景 2: 并发迁移

```python
def test_concurrent_migration():
    # 创建多个线程同时访问
    threads = []
    for i in range(5):
        t = threading.Thread(target=worker_migration, args=(i,))
        threads.append(t)

    # 启动所有线程
    for t in threads:
        t.start()

    # 等待完成
    for t in threads:
        t.join()

    # 验证无冲突
    verify_no_conflicts()
```

### 场景 3: 故障恢复

```python
def test_failure_recovery():
    # 1. 执行部分迁移
    perform_partial_migration()

    # 2. 模拟失败
    simulate_failure()

    # 3. 验证状态一致
    verify_state_consistency()

    # 4. 恢复并继续
    recover_and_continue()

    # 5. 最终验证
    verify_final_state()
```

## 自动化测试建议

### 1. CI/CD 集成

```yaml
# .github/workflows/migration-tests.yml
name: Migration Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v2
    - name: Set up Python
      uses: actions/setup-python@v2
      with:
        python-version: '3.9'
    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-cov
    - name: Run tests
      run: |
        pytest src/test/unit/test_migration_smoke/ --cov=src.main.migration
        pytest src/test/integration/test_migration_integration.py
```

### 2. 测试报告生成

```bash
# 生成 HTML 报告
pytest src/test/unit/test_migration_smoke/ --cov=src.main --cov-report=html --cov-report=term-missing

# 生成 JUnit XML 报告
pytest --junitxml=test-reports/migration-tests.xml src/test/unit/test_migration_smoke/
```

### 3. 性能基准测试

```python
# conftest.py
import pytest
import time
from pathlib import Path

@pytest.fixture
def migration_performance_benchmark():
    """迁移性能基准测试 fixture"""
    def benchmark(migrator, iterations=100):
        times = []
        for i in range(iterations):
            start = time.time()
            result = migrator.migrate()
            end = time.time()
            times.append(end - start)
            assert result.success
        return {
            'avg_time': sum(times) / len(times),
            'min_time': min(times),
            'max_time': max(times)
        }
    return benchmark
```

## 注意事项

1. **测试数据清理**: 确保测试不会污染生产环境
2. **并发安全**: 多线程测试需要特别注意锁机制
3. **错误隔离**: 单个测试失败不应影响其他测试
4. **性能要求**: 迁移操作应该在可接受的时间内完成
5. **日志记录**: 保留足够的日志用于问题诊断

## 相关资源

- [迁移设计文档](../../doc/项目开发流程/04-现状到目标态迁移与切换清单.md)
- [Repo Context API 文档](../../src/main/repo_context/)
- [迁移基类文档](../../src/main/migration/base.py)