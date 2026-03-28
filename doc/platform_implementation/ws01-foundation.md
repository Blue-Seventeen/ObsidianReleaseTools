# WS01 基础层

## 目标

构建共享平台基础层，使后续工作流可以基于稳定工具进行开发。

## 归属写入集合

- `src/main/common/`
- `src/main/infra/`
- 在 `src/test/unit/` 下新增 common 与 infra 的测试

## 禁止改动

- `src/main/plugin_manager/`
- `src/main/parser/`
- `src/main/articles/`
- `src/main/config/`
- `src/main/accounts/`
- `src/main/publish/`
- `src/main/web/`

## 主要任务

1. 增加共享的结果、错误、枚举与基础模型辅助能力。
2. 增加基础设施辅助模块：
   - SQLite 访问
   - 文件 IO
   - 日志初始化
   - 缓存桩实现
   - 锁桩实现
   - 调度器桩实现
3. 保持 API 小而稳定，便于其他工作流直接导入使用。

## 建议文件

- `src/main/common/constants.py`
- `src/main/common/errors.py`
- `src/main/common/models.py`
- `src/main/common/result.py`
- `src/main/common/enums.py`
- `src/main/infra/db.py`
- `src/main/infra/fs.py`
- `src/main/infra/logging.py`
- `src/main/infra/cache.py`
- `src/main/infra/lock.py`
- `src/main/infra/scheduler.py`

## 验收标准

- common 与 infra 模块可正常导入。
- 其他工作流使用时不会产生循环导入。
- 新增辅助模块对应的单元测试通过。

## 验证

- `pytest src/test/unit -q`

## 交接

记录后续工作流应复用的辅助能力命名，避免重复造轮子。
