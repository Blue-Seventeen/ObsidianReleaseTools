# WS05 发布与消息

## 目标

实现发布编排、发布任务、挑战流程，以及平台侧插件消息桥接。

## 归属写入集合

- `src/main/publish/`
- `src/main/plugin_manager/message_bridge.py`
- 发布任务与消息桥接行为相关测试

## 禁止改动

- `src/main/plugin_manager/loader.py`
- `src/main/parser/`
- `src/main/articles/`
- `src/main/config/`
- `src/main/accounts/`
- `src/main/web/`

## 主要任务

1. 构建发布任务生命周期：
   - 校验
   - 激活账号
   - 获取会话
   - 转换内容
   - 创建草稿或直接发布
   - 处理挑战
   - 持久化结果
2. 增加发布任务与发布记录的仓储逻辑。
3. 实现平台侧对插件消息队列的轮询。
4. 实现消息确认（ack）流程。
5. 实现动作回调分发流程。

## 建议文件

- `src/main/publish/service.py`
- `src/main/publish/orchestrator.py`
- `src/main/publish/tasks.py`
- `src/main/publish/repository.py`
- `src/main/publish/executor.py`
- `src/main/publish/challenge.py`
- `src/main/publish/retry.py`
- `src/main/plugin_manager/message_bridge.py`

## 验收标准

- 可创建并查询发布任务。
- 编排层可按契约调用插件方法（含 mock 场景）。
- 消息桥可轮询插件消息并存储或转发。
- 消息确认与动作回调分发均可通过稳定契约工作。

## 验证

- 任务状态迁移单元测试
- 消息轮询与确认单元测试
- 基于 mock 插件对象的集成测试

## 交接

对外暴露清晰的服务 API：

- 创建发布任务
- 获取任务
- 继续挑战流程
- 轮询插件消息
- 确认插件消息
- 调用动作回调
