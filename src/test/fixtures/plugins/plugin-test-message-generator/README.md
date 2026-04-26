# plugin-test-message-generator

## 简介

这是一个用于测试平台消息提示功能的插件。它可以模拟产生各种类型、级别和分类的消息，帮助验证消息中心的功能。

## 功能特性

- 生成不同级别（info、warning、error、success）的消息
- 生成不同分类（log、auth、publish）的消息
- 支持消息确认和忽略
- 支持带操作回调的消息
- **独立 Web 控制台**（端口 9020）
- 支持模板化消息生成
- **共享消息队列**：Web 控制台和平台加载的插件共享同一个消息存储

## 快速开始

### 启动 Web 控制台

```bash
cd src/test/fixtures/plugins/plugin-test-message-generator
python app.py
```

然后在浏览器中打开 http://127.0.0.1:9020

### API 接口

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/health | 健康检查 |
| GET | /api/templates | 获取消息模板列表 |
| POST | /api/messages/generate | 随机生成消息 |
| POST | /api/messages/from-template | 从模板生成消息 |
| POST | /api/messages/custom | 添加自定义消息 |
| GET | /api/messages | 获取消息列表 |
| POST | /api/messages/clear | 清空消息队列 |
| POST | /api/messages/ack-all | 全部标记已读 |
| GET | /api/stats | 获取队列统计 |

## 使用方式

### 方式一：Web 控制台（推荐）

1. 启动 Web 控制台：`python app.py`
2. 打开浏览器访问 http://127.0.0.1:9020
3. 使用界面生成随机消息、模板消息或自定义消息

### 方式二：HTTP API

```bash
# 生成 5 条随机消息
curl -X POST http://127.0.0.1:9020/api/messages/generate \
  -H "Content-Type: application/json" \
  -d '{"count": 5}'

# 从模板生成消息
curl -X POST http://127.0.0.1:9020/api/messages/from-template \
  -H "Content-Type: application/json" \
  -d '{"template_id": "login_success", "variables": {"username": "test"}}'

# 添加自定义消息
curl -X POST http://127.0.0.1:9020/api/messages/custom \
  -H "Content-Type: application/json" \
  -d '{"level": "error", "title": "测试错误", "message": "这是一条测试错误消息"}'
```

### 方式三：通过主平台 API

```bash
# 生成测试消息（由主平台转发到插件）
curl -X POST http://127.0.0.1:5000/api/test-messages/generate \
  -H "Content-Type: application/json" \
  -d '{"count": 5}'
```

## 消息类型说明

### 级别 (level)
- `info` - 信息消息（蓝色）
- `warning` - 警告消息（橙色）
- `error` - 错误消息（红色）
- `success` - 成功消息（绿色）

### 分类 (category)
- `log` - 日志类消息
- `auth` - 授权相关消息
- `publish` - 发布相关消息

### 状态 (status)
- `pending` - 待处理
- `acknowledged` - 已确认
- `dismissed` - 已忽略

### 来源 (source)
- `manual` - 通过 Web 控制台手动添加
- `template` - 通过模板生成
- `random` - 随机生成

## 内置消息模板

| 模板 ID | 名称 | 级别 | 分类 |
|---------|------|------|------|
| login_success | 登录成功 | success | auth |
| login_failed | 登录失败 | error | auth |
| token_expired | 令牌过期 | warning | auth |
| publish_success | 发布成功 | success | publish |
| publish_failed | 发布失败 | error | publish |
| draft_saved | 草稿已保存 | info | publish |
| upload_success | 上传成功 | success | publish |
| upload_failed | 上传失败 | error | publish |
| quota_warning | 配额警告 | warning | log |
| system_error | 系统错误 | error | log |
| qrcode_required | 扫码确认 | warning | auth |
| sync_complete | 同步完成 | success | log |

## 文件结构

```
plugin-test-message-generator/
├── app.py                    # Web 控制台启动入口
├── manifest.json             # 插件清单
├── README.md                 # 说明文档
├── config/
│   └── message_templates.json  # 消息模板配置
├── data/
│   └── message_queue.json    # 共享消息队列存储（自动生成）
├── src/
│   ├── __init__.py
│   ├── plugin.py             # 插件主入口
│   ├── shared_queue.py       # 共享消息队列模块
│   └── web/
│       ├── __init__.py
│       ├── app.py            # Web 应用
│       └── templates/
│           └── index.html    # Web 界面
└── manual_tests/
    └── plugin_smoke.py       # 手动烟雾测试
```

## 工作原理

### 共享消息队列

本插件使用文件共享的方式实现消息队列共享：

1. **Web 控制台**（端口 9020）和**平台加载的插件实例**共享同一个 JSON 文件存储
2. 通过 Web 控制台添加的消息会立即写入 `data/message_queue.json`
3. 平台轮询插件消息时，会从同一文件读取
4. 这解决了 Web 控制台和平台插件实例是不同 Python 对象的问题

### 消息流转

```
Web 控制台 (port 9020)          平台主服务 (port 5000)
       │                              │
       ▼                              ▼
  添加消息                        轮询消息
       │                              │
       └──────────┬───────────────────┘
                  ▼
         data/message_queue.json
         (共享文件存储)
```
