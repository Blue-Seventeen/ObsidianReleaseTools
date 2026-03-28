# WS06 Web 集成

## 目标

将已完成服务集成到 Flask 应用中，并暴露最小平台 HTTP 能力面。

在开始实现前，必须先阅读：

- `doc/web/visual-spec.md`
- `doc/web/feature-map.md`

## 归属写入集合

- `src/main/web/`
- 根目录 `app.py`

## 执行时机

该工作流应在 `WS01` 到 `WS05` 合并完成或至少稳定到可集成后启动。

## 主要任务

1. 在 Flask 应用工厂中注入服务对象。
2. 增加以下路由模块：
   - health
   - plugins
   - messages
   - accounts
   - articles
   - publish
   - analytics
3. 保持路由逻辑轻量，仅调用服务层。
4. 让页面结构符合平台侧 Web 信息架构：
   - 左侧导航栏
   - 中间工作区
   - 右侧功能栏
5. 视觉实现遵循平台玻璃态规范，不要回退到普通后台白底管理台。
6. 增加集成冒烟测试。

## 建议文件

- `src/main/web/app.py`
- `src/main/web/routes/health.py`
- `src/main/web/routes/plugins.py`
- `src/main/web/routes/messages.py`
- `src/main/web/routes/accounts.py`
- `src/main/web/routes/articles.py`
- `src/main/web/routes/publish.py`
- `src/main/web/routes/analytics.py`

## 验收标准

- Flask 应用可启动。
- 健康检查路由可用。
- 插件路由可列出并查看已加载插件。
- 消息路由可通过桥接层轮询与确认插件消息。
- 文章与发布路由可调用服务层。

## 验证

- 应用工厂集成冒烟测试
- 基于 Flask 测试客户端的路由测试

## 交接

最终集成人员应保持服务边界清晰，确保后续 UI 开发无需重写后端能力面。
