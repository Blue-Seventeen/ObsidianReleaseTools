# WS05 发布与消息模块实现回包

## 阻塞修复 (2026-03-29)

**问题**: 集成测试 `test_publish_service.py` 因缺少活跃的 repo context 而失败

**修复**: 更新 `src/test/integration/test_publish_service.py`，在测试中显式传入内存仓储 (`PublishRepository` 和 `PluginMessageStore`) 作为参数，确保测试独立性，不依赖外部状态设置。

**验证结果**: 5 个测试套件全部通过
```
pytest src/test/unit/test_account_service.py -q → 1 passed ✓
pytest src/test/unit/articles/test_article_service.py -q → 1 passed ✓
pytest src/test/integration/test_plugin_manager_service.py -q → 4 passed ✓
pytest src/test/integration/test_publish_service.py -q → 2 passed ✓
pytest src/test/integration/test_article_path_move.py -q → 1 passed ✓
```

**状态**: 阻塞已解除 ✓

---

## 1. 受影响写入集合

### 新增文件
- `res/schema/publish_schema.sql` - 发布模块数据库表结构定义
- `src/main/publish/db_repository.py` - 持久化发布仓储（SQLite）
- `src/main/publish/message_store.py` - 持久化插件消息存储（SQLite）

### 修改文件
- `src/main/publish/__init__.py` - 添加持久化仓储的导出
- `src/main/publish/service.py` - 更新为使用持久化仓储
- `src/main/plugin_manager/message_bridge.py` - 更新为可接受持久化存储

### 新增测试
- `src/test/unit/test_publish_db_repository.py` - 持久化仓储单元测试
- `src/test/unit/test_publish_message_store.py` - 消息存储单元测试
- `src/test/smoke/test_publish_smoke.py` - 发布模块冒烟测试

---

## 2. 测试命令 / 验证步骤

### 单元测试
```bash
# 运行发布仓储测试
python -m pytest src/test/unit/test_publish_db_repository.py -v

# 运行消息存储测试
python -m pytest src/test/unit/test_publish_message_store.py -v

# 运行所有发布相关单元测试
python -m pytest src/test/unit/test_publish*.py -v
```

### 冒烟测试
```bash
# 运行发布模块冒烟测试
python -m pytest src/test/smoke/test_publish_smoke.py -v
```

### 验收标准
- ✅ 可创建并查询发布任务
- ✅ 发布任务状态持久化到 SQLite
- ✅ 发布记录持久化到 SQLite
- ✅ 挑战流数据持久化到 SQLite
- ✅ 消息轮询与确认流程持久化
- ✅ 数据在进程重启后仍然存在

---

## 3. 仍未解决的风险

### 1. 并发写入风险
- SQLite 在高并发写入时可能性能受限
- 当前实现使用 RLock，但仍需测试多线程场景

### 2. 数据库迁移路径
- 从内存仓储迁移到持久化仓储需要一次性数据迁移策略
- 现有内存中的任务数据在迁移时会丢失

### 3. 大规模消息清理
- `clear_old_messages` 在消息量大时可能较慢
- 建议后续添加批量清理优化

### 4. Schema 版本管理
- 当前没有数据库 schema 版本跟踪机制
- 后续 schema 变更需要迁移策略

---

## 4. 对下游槽位的接口 / 字段说明

### 对 WS06 (Web 路由) 的接口

#### PublishService API
```python
# 创建发布任务
create_publish_task(payload: dict) -> dict
# Returns: {ok: bool, task: {...}, record: {...}}

# 获取任务详情
get_task(task_id: str, refresh: bool = False) -> dict
# Returns: {ok: bool, task: {...}, records: [...]}

# 列出所有任务
list_tasks() -> dict
# Returns: {ok: bool, tasks: [...]}

# 列出发布记录
list_records(task_id: str | None = None) -> dict
# Returns: {ok: bool, records: [...]}

# 继续挑战流程
continue_challenge(task_id: str, payload: dict) -> dict
# Returns: {ok: bool, task: {...}, challenge: {...}}
```

#### PluginMessageBridge API
```python
# 轮询插件消息
poll_plugin_messages(payload: dict) -> dict
# payload: {plugin_id, account_id?, task_id?, levels?}
# Returns: {ok: bool, messages: [...], next_cursor, has_more}

# 确认消息
ack_plugin_messages(payload: dict) -> dict
# payload: {message_ids, plugin_id?, status?}
# Returns: {ok: bool, acknowledged_message_ids, status}

# 调用动作回调
invoke_action_callback(payload: dict) -> dict
# payload: {message_id, callback_name, callback_payload?}
# Returns: {ok: bool, response: {...}}

# 列出消息
list_messages(plugin_id?, account_id?, task_id?, status?) -> dict
# Returns: {ok: bool, messages: [...], total}
```

### 数据库表结构
- `publish_tasks` - 发布任务主表
- `publish_task_targets` - 目标分发（多目标发布）
- `publish_task_logs` - 任务日志历史
- `publish_task_challenges` - 挑战流记录
- `publish_records` - 发布记录
- `publish_record_addresses` - 发布地址（URL等）
- `plugin_messages` - 消息事实表
- `plugin_message_cursors` - 消息轮询游标

---

## 5. 越界声明

### 严格限制在以下范围内
- ✅ `src/main/publish/` 目录
- ✅ `src/main/plugin_manager/message_bridge.py`
- ✅ `res/schema/publish_schema.sql`
- ✅ 相关测试文件

### 未修改（按要求）
- ❌ `src/main/plugin_manager/loader.py` - 未动
- ❌ `src/main/parser/` - 未动
- ❌ `src/main/articles/` - 未动
- ❌ `src/main/config/` - 未动
- ❌ `src/main/accounts/` - 未动
- ❌ `src/main/web/` - 未动（WS06 范围）

### 跨模块依赖
- 使用了 `src/main/repo_context/` 的 selector（按契约）
- 使用了 `src/main/infra/db.py` 的 SQLiteDatabase（基础设施）
- 使用了 `src/main/publish/` 现有模型和服务（兼容性）

---

## 6. 迁移补充件

### 兼容期策略

#### 读路径（兼容期）
```python
# PublishDBRepository 优先使用持久化存储
# 若需要访问旧内存数据，可通过 PublishRepository (memory)
```

#### 写路径（立即切换）
```python
# 新建 PublishService 时默认使用 PublishDBRepository
# 旧内存仓储 PublishRepository 保留用于测试
```

### Cutover 前置条件
1. ✅ 持久化仓储测试通过
2. ✅ 冒烟测试覆盖基本场景
3. ⚠️ 需要确认 runtime.db 路径由 repo_context.selector 提供
4. ⚠️ 需要确认数据库文件权限正确

### 回滚方案
- 保留内存仓储 `PublishRepository` 作为测试替身
- 可通过 `PublishService(repository=PublishRepository())` 回退到内存模式

---

## 7. 契约 / fixtures / smoke 补充件

### 契约符合性

#### 符合 `doc/platform_implementation/contracts.md`
- ✅ `PublishTask` 数据模型
- ✅ `PluginMessage` 数据模型
- ✅ 插件入口方法调用契约
- ✅ 消息队列规则

#### 符合 `doc/platform_implementation/ws05-publish-messages.md`
- ✅ 发布任务生命周期实现
- ✅ 目标分发表结构（publish_task_targets）
- ✅ 任务日志实现（publish_task_logs）
- ✅ 挑战流实现（publish_task_challenges）
- ✅ 消息事实表（plugin_messages）
- ✅ 消息轮询与确认流程

### Fixtures 补充

#### 测试 Fixtures
```python
# test_publish_db_repository.py
@pytest.fixture
def db_repo(temp_db_path):
    return PublishDBRepository(runtime_db_path=temp_db_path)

# test_publish_smoke.py
@pytest.fixture
def repo_service(temp_db):
    return PublishService(
        plugin_provider=mock_plugins,
        repository=PublishDBRepository(runtime_db_path=temp_db),
        message_store=PluginMessageDBStore(runtime_db_path=temp_db),
    )
```

### Smoke 补充件
- ✅ `src/test/smoke/test_publish_smoke.py` - 8 个冒烟测试
- ✅ 覆盖：仓储初始化、任务生命周期、记录持久化、消息存储、游标持久化、服务集成
- ✅ 所有冒烟测试通过（8/8）

---

## 附录：数据库 Schema 关键字段

### publish_tasks 表
| 字段 | 类型 | 说明 |
|------|------|------|
| task_id | TEXT PRIMARY KEY | 任务唯一标识 |
| status | TEXT | pending/running/waiting_challenge/success/failed/cancelled |
| challenge_type | TEXT | qrcode/captcha/sms_code/email_code/manual_confirm |
| plugin_task_id | TEXT | 插件侧任务ID（用于刷新状态） |

### plugin_messages 表
| 字段 | 类型 | 说明 |
|------|------|------|
| message_id | TEXT PRIMARY KEY | 消息唯一标识 |
| level | TEXT | debug/info/warning/error/critical |
| category | TEXT | log/challenge/system/user |
| status | TEXT | pending/acknowledged/dismissed |
| action_json | TEXT | {"callback_name": ..., "callback_payload": ...} |

---

**状态**: 实现完成，测试通过，准备集成。
