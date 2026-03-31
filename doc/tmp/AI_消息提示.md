# 消息提示模块文档

> 创建时间: 2026-03-31
> 目的: 供 AI 助手快速对接任务

---

## 一、模块架构概述

### 1.1 技术栈
- **桌面框架**: Electron + Flask (Python)
- **消息机制**: HTTP 轮询（非 WebSocket）
- **存储**: 插件端 JSON 文件 + 平台端 SQLite

### 1.2 核心组件

```
┌─────────────────────────────────────────────────────────────────┐
│                     Electron 应用层                              │
│  electron-main.js - 启动 Flask 服务器 (http://127.0.0.1:5000)   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Python Flask 后端                           │
│  src/main/web/routes/messages.py - REST API 端点                │
│  src/main/plugin_manager/message_bridge.py - 平台-插件消息桥接   │
│  src/main/publish/message_store.py - SQLite 持久化存储          │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                        插件层                                    │
│  plugins/plugin-test-message-generator/                         │
│  ├── src/plugin.py - 插件主逻辑                                  │
│  ├── src/shared_queue.py - 文件型消息队列                        │
│  ├── src/web/app.py - Web 控制台后端                             │
│  └── data/message_queue.json - 消息存储文件                      │
└─────────────────────────────────────────────────────────────────┘
```

### 1.3 消息传递流程

1. **插件生成消息** → 写入 `data/message_queue.json`
2. **平台轮询** → 前端请求 `/api/messages`，后端调用 `poll_all_plugin_messages()`
3. **消息同步** → `PluginMessageBridge` 将消息从插件队列同步到平台 SQLite
4. **前端渲染** → 定时刷新获取最新消息（默认 10 秒）

### 1.4 关键文件路径

| 组件 | 文件路径 |
|------|---------|
| 消息 API 路由 | `src/main/web/routes/messages.py` |
| 前端 JS | `src/main/web/static/js/message_center_workspace.js` |
| 消息桥接器 | `src/main/plugin_manager/message_bridge.py` |
| 消息存储 | `src/main/publish/message_store.py` |
| 测试插件主逻辑 | `plugins/plugin-test-message-generator/src/plugin.py` |
| 测试插件 Web 后端 | `plugins/plugin-test-message-generator/src/web/app.py` |
| 共享队列 | `plugins/plugin-test-message-generator/src/shared_queue.py` |
| 消息存储文件 | `plugins/plugin-test-message-generator/data/message_queue.json` |

---

## 二、消息数据结构

### 2.1 插件端消息结构

```json
{
  "message_id": "test-msg-abc123",
  "plugin_id": "plugin-test-message-generator",
  "level": "info",
  "category": "log",
  "title": "任务开始",
  "message": "后台同步任务已开始执行",
  "status": "pending",
  "blocks": {
    "qr": true,
    "flow": false,
    "error": false,
    "qr_image_base64": "data:image/png;base64,...",
    "qr_title": "扫码验证",
    "qr_expires_at": "2026-03-31T08:00:00",
    "flow_steps": [],
    "error_title": "",
    "error_lines": []
  }
}
```

### 2.2 前端接收结构

前端通过 `_map_plugin_message_to_frontend()` 转换后，`qrSection` 结构为：

```json
{
  "title": "扫码验证",
  "instruction": "请扫描上方二维码完成验证",
  "expireText": "二维码将在 0:10 后过期",
  "expiresAt": "2026-03-31T08:00:00",
  "refreshLabel": "刷新二维码",
  "customImageBase64": "data:image/png;base64,...",
  "isExpired": false
}
```

### 2.3 二维码过期逻辑

**前端检查** (`message_center_workspace.js` 第 806-836 行):
```javascript
function updateQrExpireText(qrSection) {
    const expiresAt = qrSection.expiresAt || qrSection.expires_at;
    if (!expiresAt) {
        qrSection.expireText = '二维码长期有效';  // 问题表现
        return { text: qrSection.expireText, isExpired: false };
    }
    // 计算倒计时...
}
```

**后端构建** (`messages.py` 第 165-234 行):
```python
def _build_custom_qr_section(blocks, message_id):
    expires_at = blocks.get("qr_expires_at")  # 从 blocks 获取
    # ...
    if expires_at:
        section["expiresAt"] = expires_at
    return section
```

---

## 三、已修复的 Bug

### 3.1 Bug 描述

**现象**: 在测试插件 Web 控制台设置二维码过期时间为 10 秒，前端显示"二维码长期有效"

**根本原因**: `plugins/plugin-test-message-generator/src/web/app.py` 中的 `add_custom_message` 和 `update_message` 函数没有处理前端传来的 `qr_expires_at` 字段

### 3.2 修复内容

**文件**: `plugins/plugin-test-message-generator/src/web/app.py`

1. **第 213 行** - 添加获取 `qr_expires_at`:
```python
qr_expires_at = payload.get("qr_expires_at")  # QR code expiration time
```

2. **第 250 行** - 在 blocks 中存储:
```python
"blocks": {
    ...
    "qr_expires_at": qr_expires_at,
    ...
}
```

3. **第 399-400 行** - 处理更新:
```python
if "qr_expires_at" in blocks:
    current_blocks["qr_expires_at"] = blocks["qr_expires_at"]
```

### 3.3 验证方法

1. 启动测试插件 Web 控制台
2. 创建自定义消息，勾选"包含二维码"
3. 设置"二维码过期时间（秒）"为 10
4. 在消息中心查看消息详情
5. 应该看到"二维码将在 0:10 后过期"并开始倒计时

---

## 四、Bug #2 - 时区处理问题（已修复）

### 4.1 Bug 描述

**现象**: 设置二维码过期时间为 30 秒，平台收到后直接显示"二维码已失效"

**根本原因**: 时区处理不一致
- 插件端生成 UTC 时间但没有 `Z` 后缀：`2026-03-31T08:00:00`
- 后端/前端解析时，将其当作**本地时间**（中国 UTC+8）
- 用 UTC 时间与本地时间比较，导致时间差 8 小时，立即过期

### 4.2 修复内容

**文件 1**: `src/main/web/routes/messages.py`

修复 `_build_custom_qr_section` 函数（第 211-227 行）：
```python
# 如果没有时区信息，假设为 UTC
if expiry_time.tzinfo is None:
    expiry_time = expiry_time.replace(tzinfo=timezone.utc)
is_expired = datetime.now(timezone.utc) > expiry_time
```

修复 `_format_expire_text` 函数：
```python
# 统一使用 UTC 时间比较
if expires.tzinfo is None:
    expires = expires.replace(tzinfo=timezone.utc)
now = datetime.now(timezone.utc)
```

**文件 2**: `src/main/web/static/js/message_center_workspace.js`

新增 `parseIsoDatetime` 函数处理无时区时间字符串：
```javascript
function parseIsoDatetime(isoString) {
    if (!isoString) return null;
    // 如果没有时区信息，添加 Z 后缀表示 UTC
    if (!isoString.endsWith('Z') && !/[+-]\d{2}:\d{2}$/.test(isoString)) {
        return new Date(isoString + 'Z');
    }
    return new Date(isoString);
}
```

修改 `isQrExpired` 和 `updateQrExpireText` 使用新函数。

---

## 四、待办事项

### 4.1 当前任务状态
- [x] 分析消息提示模块架构
- [x] 定位二维码过期时间不显示的 Bug（字段缺失）
- [x] 修复 `web/app.py` 中的字段处理
- [x] 定位二维码立即失效的 Bug（时区问题）
- [x] 修复 `messages.py` 和前端 JS 的时区处理
- [x] 修复刷新二维码后状态未更新的 Bug
- [x] 修复清空消息未真正删除数据的 Bug
- [x] 修复删除单个消息未真正删除的 Bug
- [x] 改进确认弹窗样式，符合系统风格
- [ ] 验证修复效果（需要用户测试）

### 4.2 后续可能的工作
- [ ] 检查其他 blocks 字段是否有类似遗漏
- [ ] 统一时间格式规范（建议统一使用 ISO 8601 with timezone）
- [ ] 考虑添加单元测试覆盖消息创建流程

---

## 五、Bug #3 - 刷新二维码后状态未更新（已修复）

### 5.1 Bug 描述

**现象**: 二维码过期后点击刷新，刷新成功但界面仍显示"二维码已失效，请点击刷新"

**根本原因**: 前端 `refreshQR` 函数只更新了 `expireText`，没有更新 `expiresAt` 和重置 `isExpired`

### 5.2 修复内容

**文件**: `src/main/web/static/js/message_center_workspace.js`

修复 `refreshQR` 函数：
```javascript
// 更新 expires_at 时间戳（对倒计时器至关重要）
if (data.expires_at) {
    qrSection.expiresAt = data.expires_at;
    qrSection.expires_at = data.expires_at;
}

// 重置 isExpired 标志
qrSection.isExpired = false;
```

**文件**: `src/main/web/routes/messages.py`

修复 `_calculate_qr_expiry` 函数，使用 UTC 时间：
```python
expires = datetime.now(timezone.utc) + timedelta(minutes=5)
```

---

## 六、Bug #4 - 清空消息未真正删除数据（已修复）

### 6.1 Bug 描述

**现象**: 点击"清空消息"按钮后，界面显示已清空，但数据库中的消息并未被删除

**根本原因**: API 只是更新了消息状态为 `"cleared"`，并没有执行 DELETE 操作

### 6.2 修复内容

**文件 1**: `src/main/plugin_manager/message_bridge.py`

新增 `delete_messages` 和 `clear_all_messages` 方法：
```python
def delete_messages(self, message_ids: list[str]) -> dict[str, Any]:
    # 1. 通知插件删除消息
    # 2. 删除关联资源（二维码等）
    # 3. 从平台数据库删除消息

def clear_all_messages(self) -> dict[str, Any]:
    # 获取所有消息 ID，调用 delete_messages
```

**文件 2**: `src/main/web/routes/messages.py`

修改 `clear_all_messages` API：
```python
# 旧代码：只更新状态
publish_service.ack_plugin_messages({"message_ids": all_ids, "status": "cleared"})

# 新代码：真正删除
result = publish_service.message_bridge.clear_all_messages()
```

**文件 3**: `plugins/plugin-test-message-generator/src/plugin.py`

新增 `delete_messages` 方法，用于删除插件队列中的消息。

---

## 七、Bug #5 - 删除单个消息未真正删除（已修复）

### 7.1 Bug 描述

**现象**: 点击删除按钮删除单条消息，消息并未真正从数据库删除

**根本原因**: 前端调用的是 `/dismiss` 端点（只是标记忽略），而非删除

### 7.2 修复内容

**文件 1**: `src/main/web/routes/messages.py`

新增 `DELETE /api/messages/<message_id>` 端点：
```python
@app.delete("/api/messages/<message_id>")
def delete_single_message(message_id: str):
    result = publish_service.message_bridge.delete_messages([message_id])
```

**文件 2**: `src/main/web/static/js/message_center_workspace.js`

修改 `deleteMessageById` 和 `dismissMessage` 函数，调用真正的删除 API。

### 7.3 弹窗样式改进

新增 `showConfirmDialog` 函数，提供符合系统风格的自定义确认弹窗：
- 玻璃态背景 (`glass-panel`)
- 毛玻璃遮罩 (`backdrop-blur-sm`)
- 支持 ESC 键取消、Enter 键确认
- 点击遮罩关闭

新增 `showToast` 函数，提供自定义提示：
- 支持 success/error/info 三种类型
- 3 秒后自动消失
- 平滑动画效果

---

## 八、Git 状态

当前有未提交的修改：
```
M plugins/plugin-test-message-generator/src/web/app.py        (添加 qr_expires_at 字段处理)
M plugins/plugin-test-message-generator/src/plugin.py          (添加 delete_messages 方法)
M src/main/plugin_manager/message_bridge.py                    (添加 delete/clear_all_messages 方法)
M src/main/web/routes/messages.py                              (时区解析 + 刷新使用 UTC + 删除API)
M src/main/web/static/js/message_center_workspace.js          (时区处理 + refreshQR + 自定义弹窗 + 删除)
```

修改摘要：
1. **app.py**: 添加 `qr_expires_at` 的读取和存储
2. **plugin.py**: 添加 `delete_messages` 方法支持批量删除
3. **message_bridge.py**: 添加 `delete_messages` 和 `clear_all_messages` 方法
4. **messages.py**:
   - 修复时区处理，无时区时间字符串假设为 UTC
   - `_calculate_qr_expiry` 使用 UTC 时间
   - `clear_all_messages` API 改为真正删除数据
   - 新增 `DELETE /api/messages/<message_id>` 端点
5. **message_center_workspace.js**:
   - 添加 `parseIsoDatetime` 函数处理时区问题
   - `refreshQR` 函数更新 `expiresAt` 并重置 `isExpired`
   - 新增 `showConfirmDialog` 自定义确认弹窗
   - 新增 `showToast` 自定义提示
   - `deleteMessageById` 和 `dismissMessage` 改为调用真正删除 API

---

## 九、快速对接指南

1. **查看消息流**: 从 `messages.py` 的 `/api/messages` 端点开始
2. **调试前端**: 关注 `message_center_workspace.js` 的 `updateQrExpireText` 函数
3. **调试后端**: 在 `_build_custom_qr_section` 函数打断点
4. **调试插件**: 查看 `data/message_queue.json` 中的实际数据

---

*文档结束*
