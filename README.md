# ObsidianReleaseTools

## 1. 平台侧定位

本仓库根目录对应的是宿主平台，也就是“平台侧”。

平台侧不直接处理某一个内容平台的细节，而是负责统一管理：

- Obsidian 仓库与全局配置
- 多插件发现、加载、注册与调用
- 多账号绑定、切换与会话编排
- 文章扫描、发布任务、发布记录
- 各平台数据汇总与统一展示

具体某个平台怎么登录、怎么转换内容、怎么发草稿、怎么查接口配额，由对应插件负责。

当前最完整的插件说明可参考：

- `plugins/plugin-mp.weixin.qq.com/README.md`

当前平台侧代码仍处于骨架阶段，已经落地的是最小 Flask 入口和 `/health` 路由；本 README 的目标是把平台侧后续实现的职责、流程和目录规范定清楚。

## 2. 平台侧与插件侧的职责边界

| 维度 | 平台侧负责什么 | 插件侧负责什么 |
| --- | --- | --- |
| 配置 | 管全局配置、插件配置、账号绑定关系 | 解释并使用本平台需要的配置 |
| 账号 | 管账号真源、账号列表、账号和插件的绑定 | 处理登录、Cookie、Token、浏览器会话 |
| 内容 | 管 Obsidian 文档扫描、文章元数据、发布记录 | 把通用内容转换成目标平台可接受的格式 |
| 发布 | 管发布任务编排、状态流转、失败重试、挑战处理 | 实现目标平台的草稿、发布、素材上传 |
| 数据 | 管跨平台汇总和统一展示 | 采集单个平台的数据 |
| UI | 管平台总控制台、统一页面和 API | 可选提供插件独立调试页或本地控制台 |

最重要的一条边界是：

- 平台侧只依赖插件标准接口，不直接耦合插件内部模块。
- 插件只负责平台差异，不负责宿主平台的账号主存储和文章主存储。

## 3. 平台如何兼容多插件

### 3.1 兼容的核心思路

平台侧兼容多插件，不靠写一堆 `if platform == xxx`，而是靠一套统一插件协议。

宿主平台只做 4 件事：

1. 发现插件
2. 校验插件
3. 注册插件能力
4. 按统一接口调用插件

只要新插件遵守这套协议，平台侧就不需要为了新平台改主流程。

### 3.2 插件发现约定

平台侧统一扫描 `plugins/` 目录，按下面规则发现插件：

- 目录命名规则：`plugin-<platform.url>`
- 插件根目录下至少应存在：
  - `manifest.json`
  - `README.md`
  - `src/plugin.py`
- 可选存在：
  - `requirements.txt`
  - `config/`
  - `res/`
  - `test/`
- 插件也可以先以 `.zip` 包形式进入 `plugins/`，由平台侧负责解压、校验和注册

### 3.3 插件加载流程

平台侧启动后，建议按下面顺序加载插件：

1. 扫描 `plugins/` 下的插件目录和插件压缩包
2. 读取 `manifest.json`，拿到 `id`、`platform`、`version`、`entry`、`capabilities`
3. 按 `entry` 动态导入插件入口
4. 调用 `get_plugin()` 获取插件实例
5. 校验插件实例是否实现了平台要求的标准接口
6. 调用 `get_manifest()`、`get_capabilities()`、`get_config_schema()`、`get_account_schema()` 进行注册
7. 把插件能力写入平台侧插件注册表，供页面渲染、权限控制和任务编排使用

### 3.4 平台侧只认“标准接口”

平台侧不应该直接访问插件内部的 `login/`、`publish/`、`api/` 目录，而应只认插件主入口暴露的标准接口。

建议把插件协议拆成 6 组：

| 接口组 | 平台侧依赖的方法 | 用途 |
| --- | --- | --- |
| 基础信息 | `get_manifest()`、`get_capabilities()` | 注册插件、识别能力、渲染可用功能 |
| 配置与账号 | `get_config_schema()`、`validate_config()`、`get_account_schema()`、`validate_account_context()`、`activate_account()`、`get_active_account()` | 动态生成表单、保存账号绑定、切换当前账号 |
| 会话与登录 | `login()`、`get_session_state()` | 统一登录入口和运行时会话检查 |
| 发布与内容处理 | `get_publish_schema()`、`validate_publish_payload()`、`transform_content()`、`upload_asset()`、`create_draft()`、`publish()`、`publish_draft()`、`publish_one_click()` | 平台统一编排发布链路 |
| 任务与挑战 | `get_task()`、`resolve_challenge()` | 支撑二维码确认、验证码、人工确认等异步流程 |
| 消息与操作回调 | `poll_messages()`、`ack_messages()`、`invoke_action_callback()` | 支撑平台轮询插件消息队列、通知展示、模态交互和跳转插件处理页 |

对于插件可选能力，例如文章管理、评论管理、审核流、OpenAPI、运营数据采集，可以由 `get_capabilities()` 声明，平台侧据此决定是否显示功能入口、是否允许发起任务。

### 3.5 多插件兼容时的 6 条平台规则

#### 1. 能力驱动，而不是平台分支驱动

- 页面是否显示“扫码登录”“查询配额”“一键发布”，由插件能力声明决定
- 平台侧不要写“微信公众号才有 xxx，CSDN 才有 yyy”的硬编码

#### 2. 表单驱动，而不是页面硬编码

- 插件配置表单来自 `get_config_schema()`
- 账号录入表单来自 `get_account_schema()`
- 发布表单来自 `get_publish_schema()`

这样平台侧的配置页、账号页、发布页就能适配多插件。

#### 3. 账号真源放平台侧，运行时会话放插件侧

- 平台侧保存账号主记录、绑定关系、账号标签、默认账号
- 插件侧只维护当前登录态、浏览器对象、Cookie、Token、临时缓存

这样一个账号可以被平台统一管理，也避免插件各自保存“真源账号数据”。

#### 4. 所有记录都要带上插件维度

平台侧保存的数据建议至少都带以下维度：

- `plugin_id`
- `platform`
- `account_id`
- `article_id`
- `task_id`

这样一篇文章可以同时发布到多个平台，同一个插件也可以绑定多个账号。

#### 5. 统一结果模型

不论插件内部怎么实现，平台侧拿到的结果建议统一归一化为：

- 是否成功
- 任务状态
- 平台文章 ID / 草稿 ID
- 挑战信息
- 错误码
- 错误信息
- 原始返回包

这样平台侧才能做统一提示、统一日志、统一重试。

#### 6. 能力缺失时要优雅降级

例如：

- 插件不支持 `publish_one_click`，平台侧就只允许“发布到草稿”
- 插件不支持 `query_api_quota`，平台侧就隐藏“接口配额”页
- 插件不支持评论管理，平台侧就不展示评论入口

### 3.6 建议补充的版本约束

当前最小可用约束已经可以基于 `manifest.json + get_plugin()` 工作。

为了后续插件升级更稳，建议在平台侧设计里补充两项：

- `interface_version`：声明插件协议版本
- `min_platform_version`：声明插件要求的平台最低版本

这样宿主平台在加载插件时可以做前置拦截，避免因协议升级导致运行时报错。

### 3.7 平台与插件之间的消息通讯结构

除了同步调用接口，平台和插件之间还需要一套异步消息通讯协议。

核心原则是：

- 插件维护自己的运行时消息队列
- 平台只轮询“正在工作”的插件
- 平台负责统一展示
- 插件负责提供消息内容和后续处理入口

#### 3.7.1 什么叫“正在工作”的插件

平台侧只需要轮询下面这些插件实例：

- 当前存在运行中发布任务的插件
- 当前存在待处理 challenge 的插件
- 当前存在活跃浏览器会话或自动化流程的插件
- 当前消息队列里还有未确认消息的插件

空闲插件不需要高频轮询。

#### 3.7.2 推荐的轮询接口

平台侧建议通过统一方法轮询插件消息：

- `poll_messages(payload)`
- `ack_messages(payload)`

推荐 `poll_messages(payload)` 最小输入：

- `cursor`
- `limit`
- `account_id`
- `task_id`
- `levels`

推荐返回：

- `messages`
- `next_cursor`
- `has_more`
- `queue_state`

推荐 `ack_messages(payload)` 最小输入：

- `message_ids`
- `status`

推荐 `status` 至少支持：

- `acknowledged`
- `resolved`
- `dismissed`

#### 3.7.3 推荐的消息结构

插件返回给平台的每条消息，建议至少包含：

```json
{
  "message_id": "msg-001",
  "plugin_id": "plugin-mp.weixin.qq.com",
  "account_id": "wechat-main",
  "task_id": "task-123",
  "level": "error",
  "category": "challenge",
  "code": "WECHAT_PUBLISH_CONFIRM_REQUIRED",
  "title": "需要扫码确认发布",
  "message": "公众号平台要求用户扫码后才能继续。",
  "detail": "当前草稿已创建，等待用户确认发布。",
  "created_at": "2026-03-26T10:30:00+08:00",
  "status": "pending",
  "display": {
    "channel": "modal",
    "sticky": true,
    "priority": "high"
  },
  "action": {
    "label": "打开插件处理页",
    "callback_name": "open_publish_confirm_page",
    "callback_payload": {
      "task_id": "task-123",
      "account_id": "wechat-main"
    }
  }
}
```

字段建议说明：

- `level`：`info` / `warning` / `error` / `critical`
- `category`：`log` / `error` / `challenge` / `review` / `quota` / `publish`
- `display.channel`：`toast` / `notification` / `modal`
- `status`：`pending` / `acknowledged` / `resolved` / `expired`

#### 3.7.4 平台侧展示规则

平台侧拿到消息后，不直接按插件自定义页面渲染，而是先走统一展示规则：

- `info`：默认走轻量通知
- `warning`：默认走通知，可附带“查看详情”
- `error`：默认走通知或模态框
- `critical`：直接弹模态框，并要求用户显式确认
- `category=challenge`：优先模态框展示
- `requires_user_action` 或存在 `action`：必须展示操作按钮

这样可以保证不同插件的运行反馈在平台侧有统一体验。

#### 3.7.5 操作页面回调如何设计

插件内部当然可以用“回调函数”组织逻辑，但暴露给平台时不要直接传 Python 函数对象。

对平台暴露时，建议统一序列化为：

- `callback_name`
- `callback_payload`

然后由平台调用插件统一入口：

- `invoke_action_callback(payload)`

推荐输入：

- `callback_name`
- `callback_payload`

推荐返回：

```json
{
  "ok": true,
  "action_type": "open_page",
  "target": {
    "page_id": "publish_confirm",
    "title": "微信公众号发布确认",
    "open_mode": "modal",
    "route": "/plugins/plugin-mp.weixin.qq.com/publish/confirm",
    "url": "http://127.0.0.1:9010/publish/challenge/task-123"
  }
}
```

推荐 `action_type` 至少支持：

- `open_page`
- `open_modal`
- `open_drawer`
- `open_external_url`
- `call_api`

#### 3.7.6 这套设计的边界

平台负责：

- 轮询消息
- 统一展示
- 消息确认
- 点击操作按钮后的统一调度

插件负责：

- 产生消息
- 维护消息队列
- 决定消息级别和类别
- 提供消息处理入口或页面回调

换句话说：

- 平台控制交互框架
- 插件控制平台差异

## 4. 平台侧需要实现的功能

平台侧至少需要实现下面 9 类能力。

| 模块 | 平台侧要做的事 | 结果产物 |
| --- | --- | --- |
| 系统配置中心 | 管理 Obsidian 仓库、附件目录、运行目录、日志目录、插件扫描策略 | 全局配置、环境配置、路径配置 |
| 插件管理中心 | 扫描插件、读取清单、校验协议、安装/卸载/启停、注册能力 | 插件注册表、插件状态、插件元数据 |
| 账号管理中心 | 管理账号主记录、账号与插件绑定、默认账号、账号校验和激活 | 账号记录、绑定关系、当前激活账号 |
| 文章管理中心 | 扫描和监控 Obsidian 文档、提取元数据、建立文章索引、维护跨平台发布映射 | 文章主表、标签、发布映射、变更事件 |
| 内容解析中心 | 提供平台无关的 Markdown 读取、元数据提取、基础 AST/内容模型 | 统一内容输入模型 |
| 发布编排中心 | 组织“校验 -> 转换 -> 上传 -> 草稿/发布 -> 挑战 -> 结果落库”流程 | 发布任务、发布记录、失败记录 |
| 数据汇总中心 | 拉取或接收插件采集的数据，做字段归一化和跨平台聚合 | 阅读/点赞/评论等汇总数据 |
| Web/API 层 | 暴露统一控制台、REST API、插件配置页面、发布页面、状态页面 | 页面、接口、操作入口 |
| 基础设施层 | 提供 SQLite、文件系统、缓存、日志、调度、锁、运行时目录 | 基础能力与运行环境 |

## 5. 平台侧核心流程

### 5.1 插件注册流程

1. 平台启动
2. 扫描 `plugins/`
3. 读取插件 `manifest.json`
4. 动态导入插件入口并获取插件实例
5. 校验标准接口
6. 拉取能力声明和各类 schema
7. 写入插件注册表
8. 平台页面根据能力自动生成菜单和表单

### 5.2 账号接入与登录流程

1. 用户选择一个插件
2. 平台读取插件的 `get_account_schema()`
3. 平台动态生成账号录入表单
4. 用户提交账号信息后，平台侧先保存账号主记录
5. 平台调用 `validate_account_context()` 做插件级校验
6. 平台调用 `activate_account()` 激活当前账号
7. 平台调用 `login()` 或 `get_session_state()` 检查会话
8. 若登录成功，平台记录当前账号与插件的会话状态
9. 若返回二维码/验证码挑战，平台创建任务并等待用户处理

### 5.3 文章身份识别与注释块同步流程

平台侧不应该再把“文件路径”当成文章主身份。

更稳妥的做法是：

- 路径只作为“当前文件位置”
- 文章主身份来自文内特殊注释块
- 注释块内保存项目标记、文章 ID、内容指纹和已发布平台信息

推荐注释块使用 Obsidian 注释语法，并支持后续更换标记名：

```text
%%Hack3rxReleaseTools
{
  "marker_version": 1,
  "article_id": "art-01HZX...",
  "content_md5": "8f14e45fceea167a5a36dedd4bea2543",
  "published_platforms": [
    {
      "plugin_id": "plugin-mp.weixin.qq.com",
      "account_id": "wechat-main",
      "platform_article_id": "123456",
      "status": "published"
    }
  ]
}
%%
```

这里有一个很重要的约束：

- `content_md5` 的计算范围，是“去掉该注释块之后的正文内容”

这样做的原因是：

- 更新注释块本身不会改变正文指纹
- 文件移动目录后，注释块会跟着文章一起走
- 平台重扫时可以先读注释块，再决定如何关联数据库记录

建议平台侧把这套信息分成两层理解：

- `article_id`：稳定文章标识，首次发布时生成，后续不因改路径或改正文而变化
- `content_md5`：内容版本指纹，用于判断文章正文是否发生变化

如果只使用 `content_md5` 作为唯一文章 ID，那么内容更新后会天然变成“另一篇文章”；所以更推荐：

- 用 `article_id` 识别“这是哪篇文章”
- 用 `content_md5` 识别“这是这篇文章的哪个版本”

推荐同步流程如下：

1. 平台扫描 Markdown 文件
2. 先解析是否存在项目注释块
3. 计算“排除注释块后的 `content_md5`”
4. 若注释块存在 `article_id`，则按 `article_id` 关联文章主记录
5. 若注释块不存在，平台先按“未托管文章”处理
6. 首次成功发布时，平台生成 `article_id`，写回注释块，并在数据库创建文章记录
7. 发布成功后，同时更新：
   - 文内注释块里的 `content_md5`
   - 文内注释块里的 `published_platforms`
   - 平台数据库中的文章表和发布记录表
8. 后续若文件移动目录，平台通过注释块中的 `article_id` 重新绑定新路径
9. 若当前正文重新计算出的 `content_md5` 与注释块中记录的不一致，则标记该文章为“内容已更新”

### 5.4 文章发布流程

1. 用户从文章中心选择一篇文章
2. 平台选择目标插件和目标账号
3. 平台合并全局配置、插件配置、账号上下文
4. 平台读取插件 `get_publish_schema()` 渲染发布表单
5. 平台调用 `validate_publish_payload()` 校验参数
6. 平台调用 `transform_content()` 或等价接口完成目标平台内容转换
7. 平台按插件能力执行：
   - `upload_asset()`
   - `create_draft()`
   - `publish_draft()`
   - `publish_one_click()`
   - `publish()`
8. 若插件返回挑战信息，平台创建发布任务并等待用户确认
9. 平台通过 `resolve_challenge()` 继续推进任务
10. 平台记录发布结果、平台文章 ID、草稿 ID、错误信息和原始响应

### 5.5 数据同步流程

1. 用户手动触发，或平台定时任务触发
2. 平台按插件能力选择数据采集方式
3. 插件返回单个平台的数据
4. 平台统一归一化字段
5. 平台按文章、平台、账号维度聚合并存档
6. 平台在仪表盘统一展示

### 5.6 推荐的发布主流程图

```mermaid
flowchart TD
    A["选择文章"] --> B["选择插件与账号"]
    B --> C["读取插件 schema 与能力声明"]
    C --> D["校验配置和发布参数"]
    D --> E["调用插件转换内容"]
    E --> F{"是否需要素材上传"}
    F -- "是" --> G["调用插件上传素材"]
    F -- "否" --> H["创建草稿或执行发布"]
    G --> H
    H --> I{"是否返回挑战信息"}
    I -- "否" --> J["记录发布结果"]
    I -- "是" --> K["创建任务并提示用户处理挑战"]
    K --> L["调用 resolve_challenge()"]
    L --> J
    J --> M["更新文章状态与数据汇总"]
```

## 6. 平台侧目录结构规划

下面这份结构是平台侧推荐的目标结构。

其中：

- 已存在目录：当前仓库已经建好
- 推荐补充：当前仓库还没全部创建，但后续应补齐

```text
ObsidianReleaseTools/
├── app.py
├── README.md
├── doc/
├── lib/
├── plugins/
├── res/
│   ├── db/          # 推荐补充：平台 SQLite 数据库
│   ├── runtime/     # 已存在：运行时状态、锁文件、临时任务
│   ├── uploads/     # 已存在：上传资源、临时附件
│   ├── cache/       # 推荐补充：缓存目录
│   └── logs/        # 已存在：日志目录
└── src/
    ├── main/
    │   ├── common/
    │   ├── config/
    │   ├── accounts/
    │   ├── parser/
    │   ├── plugin_manager/
    │   ├── articles/
    │   ├── publish/
    │   ├── analytics/
    │   ├── web/
    │   │   ├── routes/
    │   │   ├── templates/
    │   │   └── static/
    │   └── infra/
    └── test/
        ├── unit/
        ├── integration/
        └── e2e/
```

## 7. 每个目录有什么用，应该放哪些文件

### 7.1 根目录

| 路径 | 用途 | 建议存放的文件 |
| --- | --- | --- |
| `app.py` | 平台启动入口，只负责创建 Flask 应用和启动服务 | `app = create_app()`、启动参数 |
| `README.md` | 平台侧总设计文档 | 架构说明、目录规范、流程说明 |
| `doc/` | 平台文档目录 | `architecture.md`、模块设计文档、接口文档、开发记录 |
| `lib/` | 第三方依赖或内嵌资源 | 便携浏览器、第三方工具、二进制依赖 |
| `plugins/` | 插件安装目录 | 插件目录、插件压缩包、插件文档 |
| `res/` | 平台运行时资源目录 | 数据库、缓存、日志、上传文件、任务状态 |
| `src/` | 平台核心源码目录 | `main/`、`test/` |

### 7.2 `plugins/`

平台侧需要把 `plugins/` 当成“插件仓库”，这里建议存放：

- `plugin-<platform.url>/`
- `plugin-<platform.url>.zip`
- 每个插件自己的 `manifest.json`
- 每个插件自己的 `README.md`

平台侧不应该把插件内部配置和宿主平台全局配置混在一起。

### 7.3 `res/`

`res/` 是平台运行时资源区，建议拆成下面几类：

| 目录 | 用途 | 建议文件 |
| --- | --- | --- |
| `res/db/` | 平台数据库目录 | `privacy.db`、`system_runtime.db` |
| `res/state/` | 非数据库运行态目录 | 当前任务快照、PID 文件、锁文件、配置备份文件 |
| `res/vaults/platform_drafts/` | 平台内置草稿箱 Obsidian 仓库 | `.hack3rxPublisher/runtime.db` |
| `res/uploads/` | 用户上传和临时资源目录 | 封面图、临时附件、导入文件、副本文件 |
| `res/cache/` | 平台缓存目录 | 插件扫描缓存、文章摘要缓存、内容转换缓存 |
| `res/logs/` | 日志目录 | `app.log`、`publish.log`、`plugin.log`、错误日志 |

当前仓库已经存在：

- `res/db/`
- `res/state/`
- `res/vaults/platform_drafts/`
- `res/uploads/`
- `res/logs/`

后续建议补齐：

- `res/cache/`

`res/runtime/` 已废弃，仅作为旧版本迁移读取目录；新代码不得再向其中写入 `accounts.json`、`platform_config.json` 或数据库文件。

### 7.4 `src/main/common/`

放平台侧通用公共对象，不允许写平台特定逻辑。

建议文件：

- `constants.py`：常量、状态码、默认路径
- `errors.py`：统一异常定义
- `models.py`：通用数据模型
- `result.py`：统一返回结构
- `enums.py`：状态枚举、任务枚举、能力枚举

### 7.5 `src/main/config/`

负责全局配置、插件配置和配置合并。

建议文件：

- `service.py`：配置读写服务
- `repository.py`：配置持久化
- `schema.py`：配置结构定义
- `loader.py`：从文件/环境变量加载配置
- `merger.py`：合并全局配置、插件配置、账号配置

这里应该存放：

- Obsidian 仓库路径
- 附件目录
- 插件扫描目录
- 文章注释块标记名，例如 `Hack3rxReleaseTools`
- 默认浏览器路径
- 默认运行时目录

### 7.6 `src/main/accounts/`

负责账号主记录、账号与插件绑定关系、默认账号选择。

建议文件：

- `service.py`：账号管理服务
- `repository.py`：账号存储
- `models.py`：账号模型、绑定模型
- `validator.py`：账号基础校验
- `session.py`：当前激活账号与会话摘要

这里应该存放的平台数据：

- 账号基础信息
- 账号所属插件
- 账号标签
- 默认账号标记
- 最近登录状态摘要

注意：

- 账号真源在平台侧
- Cookie、Token、浏览器实例在插件侧运行时维护

### 7.7 `src/main/parser/`

负责平台无关的内容读取和解析。

建议文件：

- `service.py`：解析入口
- `markdown.py`：Markdown 读取和预处理
- `metadata_block.py`：项目注释块读取、解析、写回
- `metadata.py`：标题、标签、摘要、创建时间提取
- `attachments.py`：图片和附件路径解析
- `fingerprint.py`：内容摘要或版本指纹

这个目录的职责是：

- 把 Obsidian 文件变成平台统一内容模型
- 不直接处理目标平台 HTML 规则

目标平台格式转换交给插件。

### 7.8 `src/main/plugin_manager/`

这是平台多插件兼容的核心模块。

建议文件：

- `loader.py`：扫描目录、解压 zip、动态导入插件
- `registry.py`：维护已注册插件和能力索引
- `service.py`：给控制台和发布模块提供插件管理能力
- `message_bridge.py`：轮询插件消息队列、维护插件 cursor、转发确认回执
- `contracts.py`：平台侧插件协议约束
- `installer.py`：安装和卸载插件
- `validator.py`：校验 `manifest.json` 和标准接口

这里应该存放的信息：

- 插件清单缓存
- 插件加载状态
- 插件版本信息
- 插件能力清单
- 插件 schema 缓存

### 7.9 `src/main/articles/`

负责管理平台侧“文章主表”。

建议文件：

- `service.py`：文章服务
- `scanner.py`：扫描 Obsidian 仓库
- `watcher.py`：监听文件新增、修改、删除、移动
- `identity.py`：根据文内注释块、`article_id`、`content_md5` 建立文章身份
- `repository.py`：文章存储
- `models.py`：文章模型、发布映射模型
- `indexer.py`：建立索引

这里应该存放：

- `article_id`
- 文档路径
- 当前 `content_md5`
- 文章标题
- 标签
- 最后修改时间
- 发布状态
- 各平台发布映射关系

一个重要目标是：

- 一篇文章可以映射到多个平台记录

### 7.10 `src/main/publish/`

负责宿主平台的发布编排，是平台侧业务核心。

建议文件：

- `service.py`：发布服务统一入口
- `orchestrator.py`：发布主流程编排
- `tasks.py`：任务状态流转
- `repository.py`：任务和发布记录落库
- `executor.py`：调用插件执行具体动作
- `challenge.py`：二维码、验证码、人工确认处理
- `retry.py`：失败重试策略

这里应该存放：

- 发布任务
- 任务状态
- 挑战信息
- 发布结果
- 重试记录
- 原始响应

建议把平台侧发布过程固定为：

- 校验
- 激活账号
- 检查会话
- 内容转换
- 资产处理
- 草稿/发布
- 挑战处理
- 结果落库

### 7.11 `src/main/analytics/`

负责跨插件的数据汇总和归一化。

建议文件：

- `service.py`：数据汇总服务
- `collector.py`：调度各插件采集数据
- `normalizer.py`：字段归一化
- `repository.py`：快照存储
- `dashboard.py`：面向仪表盘的聚合接口

这里应该存放：

- 阅读量
- 点赞量
- 评论量
- 转发量
- 收益
- 平台维度快照

平台侧的职责不是去定义每个平台的原始字段，而是把插件返回的字段标准化。

### 7.12 `src/main/web/`

负责平台 Web 控制台和 HTTP API。

建议文件：

- `app.py`：Flask 应用创建入口
- `routes/health.py`：健康检查
- `routes/plugins.py`：插件管理接口
- `routes/messages.py`：插件消息轮询、确认与操作回调接口
- `routes/accounts.py`：账号管理接口
- `routes/articles.py`：文章管理接口
- `routes/publish.py`：发布与任务接口
- `routes/analytics.py`：数据汇总接口
- `templates/`：页面模板
- `static/`：样式、脚本、图片

当前仓库已经存在：

- `src/main/web/app.py`
- `src/main/web/routes/health.py`
- `src/main/web/templates/`
- `src/main/web/static/`

### 7.13 `src/main/infra/`

负责和业务无关、但平台运行必需的底层能力。

建议文件：

- `db.py`：SQLite 连接和事务封装
- `fs.py`：文件系统读写
- `watchdog.py`：文件监控封装
- `scheduler.py`：定时任务
- `cache.py`：缓存封装
- `lock.py`：锁和并发控制
- `logging.py`：日志初始化

这个目录要尽量保持“基础设施层”，不要把具体业务写进来。

### 7.14 `src/test/`

建议保持三层测试结构：

| 目录 | 用途 | 建议测试内容 |
| --- | --- | --- |
| `src/test/unit/` | 单元测试 | 模块内部纯逻辑测试 |
| `src/test/integration/` | 集成测试 | 插件加载、账号绑定、发布链路联调 |
| `src/test/e2e/` | 端到端测试 | 从扫描文章到调用插件发布的完整流程 |

## 8. 平台侧最小数据库实体建议

虽然当前仓库还没落数据库模型，但平台侧在实现时建议至少有下面几类实体：

- `plugins`
  - 插件 ID、平台名、版本、入口、状态、能力
- `plugin_configs`
  - 插件配置、配置版本、最近更新时间
- `accounts`
  - 账号 ID、插件 ID、显示名、账号摘要、默认标记
- `articles`
  - 本地文章 ID、`article_id`、当前路径、标题、摘要、标签、当前 `content_md5`、最后修改时间
- `article_paths`
  - `article_id` 与历史路径、当前路径、是否已删除的映射关系
- `publish_tasks`
  - 任务 ID、插件 ID、账号 ID、文章 ID、状态、挑战类型、错误信息
- `publish_records`
  - 平台文章 ID、草稿 ID、发布时间、结果摘要、原始响应
- `plugin_messages`
  - 消息 ID、插件 ID、账号 ID、任务 ID、级别、类别、状态、cursor、回调信息
- `analytics_snapshots`
  - 各平台采集到的阅读、点赞、评论、转发等快照

这些实体的核心目的，是让平台侧真正成为“统一管理层”，而不只是一个调用插件的薄壳。

## 9. 可以从旧平台方案直接继承的设计

`doc/reference_project/ObsidianReleaseTool/` 虽然是“平台优先”时期的方案，但里面有几类思路非常值得直接保留到现在的“插件优先”架构里。

### 9.1 内容和文件分层

旧方案里的 `contents` + `files` 二层模型是对的：

- `content` 代表内容本体，用 `md5` 或内容摘要识别
- `file` 代表内容在仓库里的具体位置

这个设计的价值是：

- 同一篇文章换路径、改文件名后，平台还能知道它是同一份内容
- 一篇内容可以关联多个发布记录
- 文件移动、重命名、重复副本这类情况更容易处理

但结合你后面验证过的经验，这个思路还要再往前走一步：

- 不能只靠数据库里的路径记录追踪文章
- 更稳的是“文内注释块 + 数据库索引”双写

推荐最终形态是：

- 文内注释块保存 `article_id`、`content_md5` 和已发布平台信息
- 数据库保存检索索引、历史路径、发布记录和任务记录

这样：

- 文件移动目录时，不会丢失文章身份
- 平台重扫时可以靠注释块重新绑定路径
- 数据库仍然保留高效查询和跨平台统计能力

### 9.2 文件扫描 + 文件监控

旧方案里的 `fs_utils.py` 和 `fs_monitor.py` 已经把下面这些平台能力摸清楚了：

- 递归扫描目录
- 文件信息抽取
- MD5 内容指纹
- 文件搜索
- 文件变更监控
- WebSocket 事件推送

这些代码和思路非常适合迁移到现在的平台侧：

- `scanner.py` / `watcher.py` 可以直接继承这套职责拆分
- 文章中心可以在“首次全量扫描”后，再用“实时监控”增量更新索引
- 发布状态和文章状态可以跟着文件变更自动更新

### 9.3 发布状态机

旧方案里定义的状态很实用，建议继续保留，只是需要从“页面状态”升级成“平台任务状态”：

- `待发布`
- `发布中`
- `审核中`
- `已发布`
- `发布失败`
- `定时发布`

在现在的插件优先架构里，这些状态依旧成立，只是来源从“平台自己写死流程”变成：

- 平台侧维护统一状态机
- 插件侧返回具体结果、挑战信息和平台状态

### 9.4 定时任务和审核轮询

旧方案里已经明确提出了两个很关键的平台能力：

- 定时发布
- 审核中轮询

这两个能力本质上都不该写死在插件内部，而应该由平台侧统一编排：

- 定时任务由平台侧调度，到点后调用插件发布
- 审核轮询由平台侧任务系统触发，插件只负责查询状态

这也意味着平台侧后续一定要有：

- 任务表
- 调度器
- 状态轮询入口
- 失败重试机制

### 9.5 账号数据和仓库数据分离

旧方案里“账号敏感信息单独存放，仓库侧只放内容与发布状态”这个原则非常值得保留。

迁移到当前架构后，建议演进为：

- 平台侧统一保存账号主记录和加密凭据
- Obsidian 仓库侧只保存与内容本身强关联的数据
- 插件侧只保留运行时会话、Cookie、Token、浏览器对象

这样能避免：

- 分享仓库时泄露账号数据
- 插件私自持久化账号真源
- 同一账号被多个插件或多个任务重复维护

### 9.6 统一响应格式

旧方案在 `api_specification.md` 里定义的统一响应结构也值得沿用：

- `code`
- `message`
- `data`
- `timestamp`

当前平台侧可以把这个思路继续扩展成：

- Web/API 层统一响应格式
- 插件调用结果进入平台后再做一层标准化
- 挑战信息、任务信息、错误信息用统一字段承载

### 9.7 版本与兼容性控制

旧方案的版本控制文档也有参考价值，尤其是：

- 核心版本与插件版本分离
- 插件 zip 包发布
- 兼容范围声明
- 数据库迁移版本管理

这和当前多插件平台的方向是一致的。平台侧后续应明确：

- 平台版本
- 插件协议版本
- 插件最低兼容平台版本
- 数据库 schema 版本

## 10. 当前仓库的落地状态

当前仓库平台侧已经具备：

- 最小 Flask 启动入口：`app.py`
- 平台侧应用工厂：`src/main/web/app.py`
- 健康检查路由：`src/main/web/routes/health.py`
- 平台侧目录骨架：`src/main/*`
- 插件目录：`plugins/`
- 运行资源目录：`res/db`、`res/state`、`res/vaults/platform_drafts`、`res/uploads`、`res/logs`

当前仓库平台侧还需要继续实现的重点：

- 插件发现与注册
- 账号主记录与绑定关系
- 文章扫描和文章索引
- 发布编排和任务流转
- 数据汇总和统一展示
- 平台控制台页面与 REST API

## 11. 一句话总结

平台侧的本质不是“再做一个公众号发布器”，而是做一个统一宿主平台：

- 向上统一管理 Obsidian 内容、账号、任务和数据
- 向下通过标准协议兼容多个平台插件
- 让新平台接入时只新增插件，不改主系统流程

## 12. 补. 资源仓库 => 文件列表标签

- 状态标签（由系统维护）: 未发布(未发布且在本地仓库中)，已发布
  - 拓展状态标签（跟在状态标签后面）: 草稿箱（未发布，且不在本地仓库中） ，已删除（已发布，且不在本地仓库中）
- 资源标签：私密资源，本地资源，公开资源，付费资源（标注金额）
- 版本标签（针对已经发布的内容才有，系统维护）: 最新版，待同步
- 用户自定义标签：根据用户需求添加的标签，React，Vue 啊啥的
