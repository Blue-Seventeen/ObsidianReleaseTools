# plugin-mp.weixin.qq.com

## 0x00: 当前接入结论与目录说明

当前这个插件目录已经满足宿主平台的最小接入要求，因为它具备：

- `manifest.json`
- `README.md`
- `src/plugin.py`

并且 `manifest.json` 中的 `entry` 已经指向：

- `src/plugin.py`

这意味着：

- 宿主平台加载本插件时，唯一认可的入口是 `src/plugin.py`
- 根目录 `app.py` 只作为“插件独立调试入口”保留
- 宿主平台不会通过根目录 `app.py` 加载本插件

### 0x0001: 当前目录结构说明

当前插件目录中，下面这些属于“正式插件结构”：

- `manifest.json`
- `README.md`
- `requirements.txt`
- `src/`
- `config/`
- `res/`
- `doc/`
- `test/`
- `lib/`
- `app.py`

下面这些只属于“开发辅助目录”，不应被视为正式插件结构的一部分：

- `.vscode/`
- `.pytest_cache/`
- `__pycache__/`

### 0x0002: 宿主平台与插件的对接边界

宿主平台只应通过标准插件接口与本插件交互，不应直接依赖插件内部某个模块实现。

推荐先阅读：

- [README.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/README.md)
- [doc/platform_implementation/contracts.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/contracts.md)
- [doc/项目开发流程/阶段 P0 — 平台侧与插件侧交互规则.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/阶段%20P0%20—%20平台侧与插件侧交互规则.md)
- [doc/项目开发流程/阶段 P0 — 插件目录与平台对接规范.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/阶段%20P0%20—%20插件目录与平台对接规范.md)

## 0x01: 插件简介

面向 `mp.weixin.qq.com` 的微信公众号平台管理插件，通过自动化技术，对接微信公众号 OpenAPI，实现完整甚至增强的微信公众号平台功能。

## 0x02: 插件定位

该插件属于 ObsidianReleaseTools 的插件生态系统，主要解决微信公众号平台管理的问题。

插件预计实现的核心功能如下:

- [ ] 自动登录模块 => 验收标准: 通过多种层级的登录机制，返回一个稳定的登录后的 Chrome 浏览器实例
- [ ] 自动发布模块 => 验收标准: 用户配置好待发布的文档与附件地址后，点击发布，直接成功。
- [ ] 文章管理模块 => 验收标准: 通过该模块可以进行文章的查询、删除
- [ ] API 管理模块 => 验收标准: 通过该模块可以查询、删除、重置 OpenAPI 配额（主要是看有没有 API 权限）
- [ ] Web 控制台模块 => 验收标准: 提供一个本地 Web 控制台，直接使用本插件的功能，无需额外配置。

### 0x0201: 模块流程解析 — 自动登录模块

最终目标: 返回一个登录好 mp.weixin.qq.com 后台的 Chrome 浏览器实例以及后台的标签页实例，方便后续的操作。
模块分解: 

1. 登录校验模块: 校验当前 Chrome 实例是否已登录 mp.weixin.qq.com
   - 若未登录，则依据配置的登录方式优先级，依次尝试登录，登录成功后返回 Chrome 实例 & 标签页实例
   - 若已登录，则直接返回 Chrome 实例 & 标签页实例

2. 登录操作模块: 实现多种登录方式的自动化操作，最终返回登录后的 Chrome 实例 & 标签页实例
   - 登录方式的选择:
     - (默认) 登录优先级模块 => 依据配置的登录方式优先级，依次尝试登录
     - (指定) 用户指定采用某种方式登录，传入登录方式参数
   - 登录操作的具体实现: Template 模式下优先使用宿主平台传入的账号上下文；独立运行模式下再回退读取 `.env` 中的调试凭据。若两者都没有，则返回错误信息，前端提示用户补充配置。
     - 凭据注入登录（1 级）
       - 若系统环境变量(.env)中存储了用户登录后的 Cookie, 且 Cookie 未过期，则直接注入 Cookie 登录。
       - 若系统环境变量(.env)中未存储 Cookie 或 Cookie 已过期，则执行 2 级登录。
     - 账号密码登录（2 级）
       - 若系统环境变量(.env)中存储了用户的账号密码，则直接使用账号密码登录。
       - 若未存储账号密码，则返回错误信息。
     - 验证码登录（3 级） => 扫码登录已完成
       - 该登录方式需要用户手动选择

登录模块发出的错误信息，会进入一个错误队列，前端会弹窗提醒用户处理，用户可以随时查看并处理这些错误。

### 0x0202: 模块流程解析 — 自动发布模块

最终目标: 根据用户提交的信息，实现文章的自动发布。

模块分解:
  1. 校验模块: 校验用户提交的信息是否有效
     - 校验待发布文档路径是否存在
     - 校验附件目录是否存在
     - 校验样式类型是否合法
  2. 转换模块: 把用户提交的 Markdown 文档转换为微信公众号平台支持的 HTML 格式
     - 流程: Markdown => AST => 遍历 AST 节点，将图片上传素材库 => HTML
     - 涉及嵌入式图片类型的，需要上传到微信公众号素材库，并替换为微信图片 URL，反填回 token 的 src 中
  3. 预发布模块：
     1. 校验转换后的内容是否过长，或不满足微信公众号平台的发布要求（标题长度、摘要长度、内容长度等，作者名长度）
  4. 发布模块:
     1. 发布到草稿箱: 
        1. 已完成 => 直接调用 API 创建草稿
        2. 待完成 => 通过自动化操作，排版发布到草稿
     2. 直接发布: 
        1. 待完成 => 直接调用 API 完成发布  => 可以做，但是对账号有限制
        2. 待完成 => 半自动化操作 => 通过调用 “发布到草稿箱” 模块，发布到草稿后，再通过自动化操作，完成发布后续流程（需要扫码发布）
        3. 待完成 => 全自动化操作 => 通过自动化操作，排版完成后直接发布

点击发布后，可能还会弹出一个二维码校验，程序后面需要写一个验证工具，提取这些二维码，发到消息列表中，并提醒用户扫描发布，用户需要手动扫描这些二维码，确认发布。

### 0x0203: 模块流程解析 — 文章管理模块

最终目标: 实现通过该模块可以进行文章的数据查询，删除，更新操作（微信文章有修改次数限制，这个以后再加，但预留接口）。

模块分解:
  1. 查询模块: 获取文章的基本信息（发布时间、标题、摘要、封面图地址、阅读人数、点赞人数、分析人数、推荐人数、留言条数、划线人数、赞赏金额、被转载次数）
      - 输入: 文章 ID
      1. 接口方式查询
      2. 自动化方式查询
  2. 删除模块: 根据提供的文章 ID，使用多种方式删除文章
     1. 接口方式删除
     2. 自动化方式删除，删除文章需要用户扫码
  3. 更新模块: 待定

### 0x0204: 模块流程解析 — API 管理模块

最终目标: 该模块包含了微信提供的所有 OpenAPI 接口的实现

模块分解:
  1. 校验模块: 校验用户是否有调用 OpenAPI 的权限
     - 校验 AppID 是否存在
     - 校验 AppSecret 是否存在
     - 校验是否有调用 OpenAPI 的权限
  2. 查询模块: 查询用户当前的 OpenAPI 配额（仅当用户调用指定接口报错后，才进行查询，以确定是否有调用权限）
     - 输入: AppID、AppSecret
     - 输出: 配额信息（包括调用次数、剩余次数、调用时间等）
  3. 重置模块: 重置用户的 OpenAPI 配额（自动化操作，若用户有权限重置（有权限，有次数），且正在调用，则会自动重置）
     - 输入: AppID、AppSecret
     - 输出: 重置成功或失败的提示信息
  4. 调用模块: 针对其余那些功能性模块
      1. 尝试调用 OpenAPI 接口
      2. 若调用失败，则根据报错信息，判断用户为啥失败，是权限问题还是次数问题（对于网络问题可以设置三次重试）。
      3. 若用户有权限，只是次数用完了，则自动调用重置模块。调用完成后继续。
      4. 否则，返回错误信息

### 0x0205: 模块流程解析 — Web 控制台模块

最终目标: 实现插件分离式管理，即单独一个插件也可以实现微信公众号的发布功能。（涉及到自定义的部分，首先是尝试从 .env 中读取配置，若未配置，则提醒用户配置，若配置无关紧要，则从 config/default.json 中读取）

- 账号上下文切换模块(待完成，预留接口): 用于接收宿主平台传入的多账号配置，并切换当前运行时使用的微信公众号账号
  - 账号信息的持久化真源由宿主平台统一管理，插件不默认持久化账号
  - 插件内部只维护运行时账号上下文、浏览器会话、临时 Token / Cookie 缓存
  - 若用户以独立模式运行插件，可选把登录态暂存到浏览器会话或本地运行时缓存，但这不作为模板默认设计

- 系统设置模块: 用于填写管理微信公众号所需的配置参数信息
  - 输入（全部是可选的）:
    - WECHAT_APPID: 微信公众号 AppID
    - WECHAT_APPSECRET: 微信公众号 AppSecret
    - OBSIDIAN_VAULT_PATH: Obsidian 知识库路径
    - OBSIDIAN_LOCAL_ATTACHMENT_DIR: Obsidian 知识库本地附件目录(当前支持)
      - 未来支持 2.0: OBSIDIAN_LOCAL_ATTACHMENT_DIR_RULE: Obsidian 知识库本地附件目录规则
        - 仓库的根目录
        - 指定的附件文件夹
        - 当前文件所在的文件夹
        - 当前文件所在文件夹下指定的子文件夹
      - 未来支持 3.0: 通过直接读取 Obsidian 知识库配置文件，获取本地附件目录规则
    - DEFAULT_BROWSER_PATH: 默认浏览器路径
    - DEFAULT_BROWSER_STATE: 默认浏览器状态（正常模式 OR 无头模式）
   - 系统设置还支持以下选择 
     - 临时保存到浏览器
     - 清除浏览器凭据信息
     - 持久化保存（存储到 config/.env）中
     - 加载本地持久化配置
     - 清除本地持久化配置

- 自动登录测试: 该页面用于测试插件的三种登录方式
 - 功能项: 
   - 单项功能测试: 
     - 账号密码登录 => 用户在本平台内提供的登录模块中输入账号密码，插件会调用自动化操作，在浏览器中完成对应的登录操作
     - 二维码登录 => 用户在本平台内提供的登录模块中扫描二维码，插件会调用自动化操作，在浏览器中完成对应的登录操作（左侧 ： 提取出的二维码，右侧为：页面截图）
     - 凭据注入登录 => 用户点击登录按钮后，会自动扫描 .env 中是否有 `WECHAT_COOKIE` 配置项，若有，则会自动注入到登录请求中，完成登录操作。同时提供一个输入框，允许用户手动输入 `WECHAT_COOKIE`，以覆盖 .env 中的配置。
   - 组合自动化功能测试:
     - 用户点击后会根据顺序调用三种登录方式，以完成尽可能的自动化登录操作。
       - 1. 凭据注入
       - 2. 账号密码登录
       - 3. 二维码登录
   - 其余拓展按钮：
     - 页面刷新 => 点击后会刷新当前页面，以更新登录状态。
     - 退出登录 => 点击后会退出当前登录状态，清除所有登录凭据。
     - 浏览器状态切换 => 点击后会切换浏览器状态（正常模式 OR 无头模式）
  
- MarkTrans 工作台:
  - 嵌入 MarkTrans 页面本体，用于用户在 MarkTrans 中配置映射关系。
  - 增加按钮：在新页面打开 MarkTrans 工作台

- 自动发布模块：
    - 功能按钮:
      - 按路径读取 => 点击后会根据用户输入的路径，读取对应的 Markdown 文件内容，并在 MarkTrans 工作台中显示。
      - 发布到草稿箱 => 点击后会调用发布流程，将当前在 MarkTrans 工作台中配置的草稿文章发布到草稿箱。（用户可以选择，是自动化发布（待完成），还是接口发布（默认是接口））
      - 直接发布 => 点击后会调用发布流程，将当前在 MarkTrans 工作台中配置的文章直接发布到微信公众号。（用户可以选择，是自动化发布（待完成），还是接口发布（默认是接口），若接口不允许，则会自动切换调用自动化流程）
      - 浏览器状态切换 => 点击后会切换浏览器状态（正常模式 OR 无头模式）
      - 预览转换 => 点击后会自动调用转换功能（针对 MarkTrans 封装），展示 Markdown => AST => HTML 的缓缓结果
    - 配置框（以下内容都默认临时存储到浏览器中）：
      - 文章路径
      - 附件路径 => 同步设置中的 OBSIDIAN_LOCAL_ATTACHMENT_DIR，若没有，则留空
      - 当前选中的转换样式：跟随当前激活风格 OR 从风格库中选取
      - 发布文章的标题: 可以为空，为空就以传入的 Markdown 文件标题为准
      - 文章摘要: 可以为空，为空就以传入的 Markdown 文件内容前 100 个字符为准
      - 文章封面配图: 可以为空，为空就以文章中的第一张图片为准，若文章中没有图片，则提醒用户上传图片
      - 文章作者: 不得为空，否则会报错
    - 展示框：
      - Markdown 内容：支持用户直接输入 Markdown 文本，或通过点击按钮加载本地 Markdown 文件内容。
      - AST JSON 内容（微信版）：只读格式，调用系统封装后的 AST 转换函数，展示转换后的 JSON 内容。（主要是替换本地图片路径为微信图片路径，但是因为没有真实的微信图片 URL，所以只能先拿 http://www.weixin.example/图片名称 进行拼接后放到 token 的 src 属性，证明进行了替换）
      - AST HTML 内容（微信版）：只读模式，支持双视图切换（预览视图，与源码视图），对 AST JSON（微信版）内容进行转换后的效果展示。
      - 底部状态栏：用来输出用户每个操作后的结果，如返回包信息，发布成功或失败的提示信息等。

- 文章管理模块（留出界面，功能待完善）: 
  - 发表记录: 展示公众平台已发表的文章记录，包括标题、摘要、封面图、发布时间，发布状态（成功/失败/删除），阅览次数等。
  - 草稿记录: 展示公众平台已保存的草稿文章记录，包括标题、摘要、封面图、保存时间等。
  - 素材库：展示公众平台已上传的素材记录，包括图片、视频、文件等。

- API 管理模块:
  - 接口列表（支持按分类搜索，默认展示所有接口）:
    - 接口信息（接口中文名称）: Example. 获取接口调用凭据
    - 接口分类: 
    - 接口路径: CGI 路径
    - 接口状态：[有权限 | 无权限]
    - 接口调用额度（次/日）:
    - 当日已用次数: 
    - 调用频率（次/分）:
    - 接口文档链接（点击可跳转）: Example. [获取接口调用凭据](https://developers.weixin.qq.com/doc/offiaccount/Basic_Information/Get_access_token.html)
  - 功能按钮（针对每个接口）：
    - 调用接口 => 点击后会弹窗，提示用户输入参数，点击确认后会调用对应的接口，展示返回结果。
    - 刷新配额 => 点击后会刷新当前接口的调用额度和已用次数。
    - 重置配额 => 点击后会重置当前接口的调用额度和已用次数为 0。
  - 功能按钮（针对所有接口）：
    - 全局刷新 => 点击后会刷新所有接口的调用额度和已用次数。

## 0x03: 插件需要暴露的接口

这一节描述的是基于上面“插件定位”推导出来的目标态接口，而不是仅限于当前已经完成的代码。  
建议把接口分为 3 层：

1. 插件主入口接口：给宿主系统或其他插件直接调用
2. 服务层接口：给各模块内部复用
3. Web HTTP 接口：给本地控制台、自动化工具和调试页面调用

### 0x0301: 插件主入口接口

插件主入口建议统一收敛到 `src/plugin.py`，对外暴露稳定的 Python 接口：

```python
class WechatMpPlugin:
    metadata: PluginMetadata

    def get_manifest(self) -> dict[str, Any]: ...
    def get_capabilities(self) -> dict[str, Any]: ...
    def get_config_schema(self) -> dict[str, Any]: ...
    def get_account_schema(self) -> dict[str, Any]: ...
    def validate_account_context(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def activate_account(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def get_active_account(self) -> dict[str, Any]: ...
    def get_session_state(self) -> dict[str, Any]: ...

    def create_login_service(self): ...
    def create_publish_service(self): ...
    def create_article_service(self): ...
    def create_api_service(self): ...
    def create_marktrans_service(self): ...
    def create_web_app(self): ...

    def login(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def publish_draft(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def publish_one_click(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def transform_markdown(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def list_articles(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def get_article(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def delete_article(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def update_article(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def query_api_quota(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def reset_api_quota(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def call_openapi(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def poll_messages(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def ack_messages(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def invoke_action_callback(self, payload: dict[str, Any]) -> dict[str, Any]: ...
```

建议对外优先暴露以下能力：

| 接口名 | 作用 | 最小输入 | 关键输出 |
| --- | --- | --- | --- |
| `login()` | 获取已登录的浏览器会话 | `login_mode` | 登录状态、浏览器会话标识、错误队列 |
| `publish_draft()` | 发布到草稿箱 | `article_path` 或 `article_markdown` | `draft_media_id`、标题、素材结果 |
| `publish_one_click()` | 一键发布 | 发布内容 + 发布策略 | 发布任务 ID、发布状态、二维码挑战信息 |
| `transform_markdown()` | 预览转换结果 | Markdown / 文件路径 / 样式 ID | AST、HTML、样式信息 |
| `list_articles()` | 查询文章列表 | 查询条件 | 文章列表、分页信息 |
| `get_article()` | 查询单篇文章详情 | `article_id` | 文章详情、统计信息 |
| `delete_article()` | 删除文章 | `article_id`、删除方式 | 删除结果 |
| `update_article()` | 更新文章 | `article_id`、更新内容 | 更新结果、剩余可修改次数 |
| `query_api_quota()` | 查询 API 配额 | `cgi_paths` | 配额详情 |
| `reset_api_quota()` | 重置 API 配额 | `cgi_paths` 或 `reset_all` | 重置结果 |
| `call_openapi()` | 通用 OpenAPI 调用入口 | `cgi_path`、`method`、`payload` | 原始响应、权限判断结果 |

建议和当前代码的接口映射关系如下：

| 当前接口 | 目标接口 |
| --- | --- |
| `login()` | `login()` |
| `publish()` | `publish_draft()`，后续补 `publish_one_click()` / `publish_direct()` |
| `transform_markdown()` | `transform_markdown()` |
| `collect_metrics()` | 拆分为 `query_api_quota()`、`get_article_analytics()`、`call_openapi()` |
| `create_login_service()` | 保留 |
| `create_login_monitor()` | 保留 |
| `create_web_app()` | 保留 |

### 0x0302: 自动登录模块应暴露的服务接口

自动登录模块建议至少暴露下面这些服务接口：

| 接口名 | 说明 |
| --- | --- |
| `ensure_session(payload)` | 统一登录入口；若已登录则直接返回现有浏览器实例和标签页 |
| `check_login(tab=None)` | 校验当前会话是否已经登录 |
| `login_by_cookie(payload)` | 使用 `.env` 或显式传入的 Cookie 登录 |
| `login_by_password(payload)` | 使用账号密码自动登录 |
| `login_by_qrcode(payload)` | 打开二维码登录流程 |
| `refresh_qrcode()` | 刷新二维码 |
| `snapshot()` | 返回当前登录状态快照 |
| `export_auth_state()` | 导出 Cookie / LocalStorage / 登录态，用于复用 |
| `logout()` | 退出当前登录会话 |
| `close()` | 关闭浏览器实例 |
| `list_errors()` | 获取登录错误队列 |
| `ack_error(error_id)` | 确认/清除某条错误 |

建议 `ensure_session()` 的输入至少支持：

- `login_mode`: `auto` / `cookie` / `password` / `qrcode`
- `browser_path`
- `headless`
- `persist_cookie`
- `cookie`
- `username`
- `password`

建议返回结果至少包含：

- `ok`
- `login_mode`
- `logged_in`
- `status`
- `status_text`
- `browser_session_id`
- `home_url`
- `error_queue_size`

### 0x0303: 自动发布模块应暴露的服务接口

自动发布模块建议拆成“校验 -> 转换 -> 预发布 -> 发布”四段接口：

| 接口名 | 说明 |
| --- | --- |
| `validate_publish_payload(payload)` | 校验文档路径、附件目录、样式、标题、摘要、封面图等 |
| `build_article_ast(payload)` | 把 Markdown 转成 MarkTrans AST |
| `rewrite_article_assets(payload)` | 上传图片素材并回写 AST |
| `render_article_html(payload)` | 把 AST 转成微信公众号 HTML |
| `preview_publish(payload)` | 做长度、素材、格式的预发布检查 |
| `publish_draft(payload)` | 发布到草稿箱 |
| `publish_direct(payload)` | 直接正式发布 |
| `publish_one_click(payload)` | 自动选择 API / 半自动 / 全自动流程 |
| `get_publish_task(task_id)` | 查询发布任务状态 |

建议 `publish_one_click(payload)` 支持以下策略参数：

- `publish_mode`: `draft_only` / `direct_api` / `draft_then_automation` / `full_automation`
- `need_qrcode_confirm`: 是否允许在流程中出现扫码确认
- `fallback_to_automation`: 接口方式失败后是否切换自动化流程

建议发布结果返回：

- `draft_media_id`
- `publish_id`
- `publish_status`
- `msg_data_id`
- `need_qrcode_confirm`
- `challenge_qrcode_url`
- `active_marktrans_style`
- `uploaded_assets`

### 0x0304: 文章管理模块应暴露的服务接口

文章管理模块建议面向“已发布文章、草稿、素材”三类对象暴露接口：

| 接口名 | 说明 |
| --- | --- |
| `list_articles(payload)` | 查询文章列表，支持分页、状态过滤、时间过滤 |
| `get_article(article_id)` | 获取单篇文章详情 |
| `get_article_analytics(article_id)` | 获取文章运营数据分析 |
| `delete_article(article_id, mode)` | 删除文章，支持接口方式和自动化方式 |
| `update_article(article_id, payload)` | 更新文章，先预留接口 |
| `list_drafts(payload)` | 查询草稿列表 |
| `delete_draft(draft_id)` | 删除草稿 |
| `list_assets(payload)` | 查询素材列表 |

建议统一查询条件：

- `page`
- `page_size`
- `status`
- `keyword`
- `date_from`
- `date_to`
- `source`: `api` / `automation`

### 0x0305: API 管理模块应暴露的服务接口

API 管理模块不应只做“配额查询”，还应提供一个统一的 OpenAPI 调度入口：

| 接口名 | 说明 |
| --- | --- |
| `get_access_token()` | 获取 access token，内部处理 stable token 缓存 |
| `inspect_api_permission(cgi_path)` | 判断用户是否拥有某接口权限 |
| `query_api_quota(cgi_paths)` | 查询接口配额 |
| `reset_api_quota(cgi_paths)` | 重置接口配额 |
| `call_openapi(cgi_path, method, payload)` | 统一调用 OpenAPI |
| `list_supported_apis()` | 返回插件内置的 API 注册表 |
| `refresh_api_catalog()` | 刷新 API 列表和权限状态 |

建议 API 注册表中的每个接口至少包含：

- `name`
- `category`
- `cgi_path`
- `method`
- `doc_url`
- `permission_status`
- `quota_limit`
- `quota_used`
- `quota_remaining`

### 0x0306: Web 控制台应暴露的 HTTP 接口

如果要支撑上面定义的模块能力，Web 控制台建议至少暴露以下 HTTP 接口：

#### 1. 基础与系统设置

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/health` | 健康检查 |
| `GET` | `/api/settings` | 读取当前配置 |
| `POST` | `/api/settings/persist` | 持久化保存配置 |
| `POST` | `/api/settings/clear` | 清理持久化配置 |
| `POST` | `/api/settings/session` | 临时保存到浏览器会话 |

#### 2. 登录管理

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `POST` | `/api/login/start` | 启动登录流程 |
| `GET` | `/api/login/state` | 查询登录状态 |
| `POST` | `/api/login/refresh-qr` | 刷新二维码 |
| `GET` | `/api/login/qr-image` | 获取二维码图片 |
| `GET` | `/api/login/page-image` | 获取页面截图 |
| `POST` | `/api/login/export-auth` | 导出登录态 |
| `POST` | `/api/login/logout` | 退出登录 |
| `POST` | `/api/login/stop` | 关闭登录会话 |
| `GET` | `/api/login/errors` | 获取登录错误队列 |
| `POST` | `/api/login/errors/ack` | 处理某条错误 |

#### 3. 发布中心

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `POST` | `/api/markdown/load` | 按路径读取 Markdown 文件 |
| `POST` | `/api/markdown/transform` | Markdown 转 AST / HTML |
| `POST` | `/api/publish/validate` | 预校验发布内容 |
| `POST` | `/api/publish/preview` | 预发布检查 |
| `POST` | `/api/publish/draft` | 发布到草稿箱 |
| `POST` | `/api/publish/one-click` | 一键发布 |
| `POST` | `/api/publish/direct` | 直接正式发布 |
| `GET` | `/api/publish/tasks/<task_id>` | 查询发布任务状态 |

#### 4. 文章管理

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/articles` | 查询文章列表 |
| `GET` | `/api/articles/<article_id>` | 查询文章详情 |
| `GET` | `/api/articles/<article_id>/analytics` | 查询文章运营分析 |
| `DELETE` | `/api/articles/<article_id>` | 删除文章 |
| `PATCH` | `/api/articles/<article_id>` | 更新文章 |
| `GET` | `/api/drafts` | 查询草稿列表 |
| `DELETE` | `/api/drafts/<draft_id>` | 删除草稿 |
| `GET` | `/api/assets` | 查询素材列表 |

#### 5. API 管理

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/openapi/catalog` | 获取接口注册表 |
| `POST` | `/api/openapi/quota/query` | 查询接口配额 |
| `POST` | `/api/openapi/quota/reset` | 重置接口配额 |
| `POST` | `/api/openapi/call` | 通用 OpenAPI 调用入口 |

#### 6. MarkTrans 工作台

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/workbench` | MarkTrans 工作台首页 |
| `GET` | `/styles` | 风格管理页 |
| `GET` | `/admin` | 规则与数据库管理页 |
| `GET` | `/api/style/list` | 获取风格列表 |
| `GET` | `/api/style/active` | 获取当前激活风格 |
| `POST` | `/api/style/activate` | 激活风格 |
| `POST` | `/api/style/clone` | 复制风格 |
| `POST` | `/api/db/query` | 执行只读 SQL |

### 0x0307: 接口设计约束

为了避免后面接口越来越乱，建议统一遵守下面这些约束：

- 插件主入口接口统一返回 `dict[str, Any]`，至少包含 `ok`、`message`、`result`
- HTTP 接口统一返回 JSON，成功和失败结构保持一致
- 长耗时任务统一支持 `task_id`，避免页面阻塞
- 浏览器实例、标签页实例只在 Python 服务层暴露，不直接通过 HTTP 返回
- 账号信息的持久化真源由宿主平台统一管理，插件只维护运行时账号上下文与会话
- 凭据类数据只允许在服务层读写，Web 层不直接操作敏感字段
- 错误队列统一沉淀到 `storage` / `common.errors`，不要散落在各模块
- 插件对外暴露“消息回调”时，不直接返回 Python 函数对象，而是统一返回 `callback_name + callback_payload`

## 0x04: 推荐目录结构

为了支撑上面的目标能力，建议在当前项目结构上逐步收敛为下面这种目录组织方式：

```text
plugin-mp.weixin.qq.com/           # 插件根目录
|-- app.py                         # 本地 Web 控制台启动入口
|-- manifest.json                  # 插件清单，声明平台、版本与能力
|-- README.md                      # 插件说明文档
|-- requirements.txt               # Python 依赖列表
|-- config/                        # 配置目录
|   |-- default.json               # 默认静态配置
|   |-- .env.example               # 环境变量示例模板
|   `-- templates/                 # 预留的配置模板目录
|-- res/                           # 运行时资源目录
|   |-- tmp/                       # 临时文件目录，例如二维码截图 - 插件运行结束后自动清除
|   |-- cache/                     # 缓存目录，例如接口缓存、页面缓存 - 插件运行结束后自动清除
|   `-- data/                      # 运行时数据目录，不存宿主平台账号真源
|-- lib/                           # 第三方或 vendored 依赖目录
|   `-- marktrans/                 # 内嵌的 MarkTrans 项目
|-- src/                           # 插件源码目录
|   |-- plugin.py                  # 插件统一主入口
|   |-- common/                    # 通用基础模块
|   |   |-- config.py              # 配置加载与构建逻辑
|   |   |-- constants.py           # 常量定义
|   |   |-- errors.py              # 统一错误定义
|   |   |-- models.py              # 通用数据模型
|   |   `-- result.py              # 通用返回结果封装
|   |-- account/                   # 账号上下文适配层
|   |   |-- schema.py              # 账号字段定义
|   |   |-- context.py             # 宿主平台账号数据 -> 插件内部上下文
|   |   |-- runtime.py             # 当前进程中的账号运行态
|   |   `-- session_registry.py    # account_id -> 浏览器/Token/会话映射
|   |-- browser/                   # 浏览器封装层
|   |   |-- chromium.py            # Chromium/Chrome 启动与配置
|   |   `-- session.py             # 浏览器会话对象管理
|   |-- login/                     # 登录模块
|   |   |-- service.py             # 登录统一服务入口
|   |   |-- state.py               # 登录状态定义与状态流转
|   |   |-- error_queue.py         # 登录错误队列
|   |   |-- cookie_login.py        # Cookie 注入登录
|   |   |-- password_login.py      # 账号密码登录
|   |   |-- qrcode_login.py        # 二维码登录
|   |   `-- monitor_app.py         # 登录监控小型 Flask 应用
|   |-- publish/                   # 发布模块
|   |   |-- service.py             # 发布统一服务入口
|   |   |-- validator.py           # 发布参数校验
|   |   |-- transformer.py         # Markdown/AST/HTML 转换编排
|   |   |-- preview.py             # 预发布检查
|   |   |-- draft.py               # 发布到草稿箱逻辑
|   |   |-- direct.py              # 直接正式发布逻辑
|   |   |-- automation.py          # 自动化发布流程
|   |   `-- assets.py              # 图片与附件素材处理
|   |-- article/                   # 文章管理模块
|   |   |-- service.py             # 文章管理统一服务入口
|   |   |-- query.py               # 文章查询逻辑
|   |   |-- delete.py              # 文章删除逻辑
|   |   |-- update.py              # 文章更新逻辑
|   |   `-- analytics.py           # 文章运营分析数据查询
|   |-- api/                       # 微信 OpenAPI 封装层
|   |   |-- wechat_client.py       # 微信 API 基础客户端
|   |   |-- registry.py            # API 注册表
|   |   |-- quota.py               # API 配额查询
|   |   |-- reset.py               # API 配额重置
|   |   `-- dispatcher.py          # 通用 API 调度入口
|   |-- marktrans/                 # MarkTrans 集成层
|   |   |-- integration.py         # 与 MarkTrans 的底层集成
|   |   |-- service.py             # MarkTrans 统一服务入口
|   |   `-- web.py                 # MarkTrans Web 路由与页面桥接
|   |-- storage/                   # 本地运行时存储封装层
|   |   |-- env_store.py           # .env 配置存取
|   |   |-- token_store.py         # Token 存取
|   |   |-- cookie_store.py        # Cookie 存取
|   |   `-- runtime_store.py       # 非账号真源的运行时缓存与索引
|   |-- web/                       # 本地 Web 控制台
|   |   |-- app.py                 # Flask 应用入口
|   |   |-- schemas.py             # Web 请求/响应结构定义
|   |   |-- routes/                # 分模块路由定义
|   |   |   |-- settings.py        # 系统设置接口
|   |   |   |-- login.py           # 登录管理接口
|   |   |   |-- publish.py         # 发布中心接口
|   |   |   |-- article.py         # 文章管理接口
|   |   |   |-- openapi.py         # OpenAPI 管理接口
|   |   |   `-- marktrans.py       # MarkTrans 管理接口
|   |   |-- templates/             # Web 页面模板
|   |   `-- static/                # Web 静态资源
`-- test/                          # 测试目录
    |-- unit/                      # 单元测试
    |-- integration/               # 集成测试
    `-- e2e/                       # 端到端测试
```

### 0x0401: 目录职责说明

| 目录 | 作用 |
| --- | --- |
| `src/plugin.py` | 插件统一入口，给宿主系统调用 |
| `src/account/` | 账号上下文适配层，负责接收宿主平台传入的多账号配置，并维护运行时会话 |
| `src/login/` | 登录能力，负责多策略登录和会话维护 |
| `src/publish/` | 发布能力，负责校验、转换、预发布、正式发布 |
| `src/article/` | 文章管理能力，负责查询、删除、更新 |
| `src/api/` | 对微信公众号 OpenAPI 的统一封装 |
| `src/web/` | 本地 Web 控制台和 HTTP 接口 |
| `src/marktrans/` | MarkTrans 集成层 |
| `src/storage/` | `.env`、Token、Cookie、运行时缓存等本地存储封装，但不保存宿主平台账号真源 |
| `src/common/` | 通用配置、常量、错误、返回模型 |
| `test/` | 单元测试、集成测试、端到端测试 |

### 0x0402: 与当前代码的收敛建议

为了减少重构成本，建议按下面的顺序逐步靠拢：

1. 保留现有 `login`、`publish`、`api`、`web`、`marktrans` 目录不动，先补齐缺失接口
2. 新增 `account/`、`article/`、`storage/`、`web/routes/`，把后续新增能力放进去
3. 等接口稳定后，再把 `web/app.py` 中过于集中的路由逐步拆分到 `web/routes/`
4. 最后再补 `publish_one_click`、文章管理和 API 重置这些目标态功能

## 0x05: Template 标准规范

如果这个插件未来要作为“所有文章发布系统插件模板”，那么除了当前微信公众号场景，还需要再补一层真正的平台抽象。  
这一层的目标不是让所有平台功能完全一致，而是让所有平台都能用同一套调用方式接入宿主系统。

建议把模板标准拆成 5 个部分：

1. 必选接口：所有平台插件都必须实现
2. 建议接口：大多数文章平台都应该实现
3. 可选接口：只有部分平台才会支持
4. 统一返回协议：不管哪个平台，返回结构都一致
5. 标准目录分层：所有平台插件都按同一套目录布局组织

### 0x0501: 所有平台插件都必须实现的接口

以下接口建议定义为 Template 的必选接口，只要是“文章发布平台插件”就必须实现：

| 接口名 | 为什么必须有 | 用来解决什么问题 |
| --- | --- | --- |
| `get_manifest()` | 宿主系统必须先知道这个插件是什么 | 返回插件 ID、平台名、版本、入口能力 |
| `get_capabilities()` | 不同平台支持的功能不同，必须先做能力发现 | 告诉宿主系统该平台支持登录、草稿、正式发布、文章管理、素材管理等哪些能力 |
| `get_config_schema()` | 不同平台配置项不同，但宿主系统需要统一生成配置界面 | 返回字段定义、默认值、是否必填、字段说明 |
| `get_account_schema()` | 模板要求插件必须支持多账号配置 | 告诉宿主平台这个平台账号需要哪些字段 |
| `validate_config(payload)` | 避免带着错误配置进入后续流程 | 校验凭据、浏览器、附件目录、默认发布配置是否合法 |
| `validate_account_context(payload)` | 账号由平台管理，但插件仍需要校验注入的账号上下文 | 校验 `account_id`、Cookie、Token、AppID、AppSecret 等账号级字段 |
| `activate_account(payload)` | 宿主系统需要切换当前工作账号 | 激活当前运行时账号上下文与会话 |
| `get_active_account()` | Web 控制台和宿主系统需要知道当前账号 | 返回当前激活账号的元信息与会话摘要 |
| `login(payload)` | 所有平台都存在认证或会话问题 | 获取当前平台的可用登录会话 |
| `get_session_state()` | 宿主系统需要随时感知会话状态 | 判断是否已登录、是否过期、是否需要重新认证 |
| `transform_content(payload)` | 所有文章平台都存在内容适配问题 | 把 Markdown / HTML / AST 转成平台可接受的内容格式 |
| `get_publish_schema()` | 不同平台的发布字段差异很大 | 返回标题、摘要、封面、标签、栏目、发布时间等字段要求 |
| `validate_publish_payload(payload)` | 发布前必须统一做预校验 | 校验文章内容、元信息、素材、权限和长度限制 |
| `create_draft(payload)` | 几乎所有文章系统都需要草稿能力 | 创建草稿或等价的待发布记录 |
| `publish(payload)` | 发布是模板的核心动作 | 统一触发发布动作，内部再决定草稿发布或直接发布 |
| `upload_asset(payload)` | 所有文章平台都涉及图片或附件 | 上传图片、封面、正文素材、附件 |
| `get_task(task_id)` | 很多平台的发布与审核是异步的 | 查询任务执行状态 |
| `resolve_challenge(payload)` | 很多平台会出现扫码、验证码、人工确认 | 统一处理发布中的挑战流程 |
| `poll_messages(payload)` | 宿主平台需要统一轮询插件运行时消息 | 从插件消息队列拉取新消息 |
| `ack_messages(payload)` | 宿主平台展示消息后需要回执 | 确认、解决或忽略插件消息 |
| `invoke_action_callback(payload)` | 某些消息需要把用户带回插件专用处理页 | 根据回调名和参数返回可执行动作或页面描述 |
| `create_web_app()` | 模板插件需要可单独调试和演示 | 暴露本地 Web 控制台 |

建议这组必选接口统一抽象成一个基类，例如：

```python
class ArticlePlatformPlugin:
    def get_manifest(self) -> dict[str, Any]: ...
    def get_capabilities(self) -> dict[str, Any]: ...
    def get_config_schema(self) -> dict[str, Any]: ...
    def get_account_schema(self) -> dict[str, Any]: ...
    def validate_config(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def validate_account_context(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def activate_account(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def get_active_account(self) -> dict[str, Any]: ...
    def login(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def get_session_state(self) -> dict[str, Any]: ...
    def transform_content(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def get_publish_schema(self) -> dict[str, Any]: ...
    def validate_publish_payload(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def create_draft(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def publish(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def upload_asset(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def get_task(self, task_id: str) -> dict[str, Any]: ...
    def resolve_challenge(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def poll_messages(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def ack_messages(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def invoke_action_callback(self, payload: dict[str, Any]) -> dict[str, Any]: ...
    def create_web_app(self): ...
```

### 0x0502: 建议所有平台尽量实现的接口

下面这些接口不是每个平台都绝对必须，但如果做了，宿主系统的统一能力会强很多：

| 接口名 | 为什么建议有 | 用途 |
| --- | --- | --- |
| `list_runtime_sessions()` | 插件内部通常会同时保留多个账号的运行时会话 | 查看当前进程中有哪些账号会话已建立 |
| `clear_account_session(account_id)` | 多账号切换时需要清理单个账号的运行时登录态 | 清除某个账号的浏览器会话、Token、Cookie 缓存 |
| `export_auth_state()` | 便于复用登录状态 | 导出 Cookie / Token / Storage |
| `import_auth_state(payload)` | 便于跨会话恢复 | 导入现有登录态 |
| `list_articles(payload)` | 大多数平台都支持已发布文章管理 | 查询文章列表 |
| `get_article(article_id)` | 便于查看详情与同步状态 | 获取单篇文章详情 |
| `delete_article(article_id)` | 很多平台支持撤回或删除 | 删除文章 |
| `update_article(payload)` | 很多平台支持有限次修改 | 更新文章 |
| `list_drafts(payload)` | 便于管理草稿箱 | 查询草稿列表 |
| `delete_draft(draft_id)` | 避免草稿堆积 | 删除草稿 |
| `list_assets(payload)` | 素材库是通用能力 | 查询已上传素材 |
| `delete_asset(asset_id)` | 管理素材占用 | 删除素材 |
| `query_api_quota(payload)` | 有 OpenAPI 的平台通常有额度限制 | 查询接口额度 |
| `call_platform_api(payload)` | 方便做扩展调试 | 通用平台原始接口调用 |
| `schedule_publish(payload)` | 很多平台支持定时发布 | 安排未来发布时间 |
| `cancel_publish(task_id)` | 异步或定时任务需要取消能力 | 取消发布任务 |

### 0x0503: 只有部分平台需要实现的可选接口

这部分能力不应该作为模板的硬性要求，而应该交给能力发现接口声明：

| 接口名 | 适用场景 |
| --- | --- |
| `reset_api_quota(payload)` | 只有支持重置额度的平台才需要 |
| `submit_for_review(payload)` | 有审核流的平台才需要 |
| `approve_publish(payload)` | 有多级审批的系统才需要 |
| `list_comments(payload)` | 支持评论管理的平台才需要 |
| `reply_comment(payload)` | 支持评论回复的平台才需要 |
| `list_categories()` | 支持分类/专栏的平台才需要 |
| `list_tags()` | 支持标签的平台才需要 |
| `set_cover_layout(payload)` | 对封面布局有要求的平台才需要 |
| `set_original_declaration(payload)` | 支持原创声明的平台才需要 |
| `sync_article_analytics(payload)` | 有完整数据分析接口的平台才需要 |

补充说明：这里不建议在模板层默认使用笼统的 `metrics` 命名。

- API 调用额度相关能力建议统一放到 `src/api/quota.py`
- 文章阅读、点赞、评论、转发等运营数据建议统一放到 `src/article/analytics.py`
- 只有当你确实要做跨模块运行指标采集时，才单独建立 `src/observability/`

### 0x0504: 统一返回协议

如果模板想覆盖所有平台，接口名统一还不够，返回结构也必须统一。  
建议所有 Python 接口和 HTTP 接口都使用同一套返回格式：

```json
{
  "ok": true,
  "code": "OK",
  "message": "操作成功",
  "result": {},
  "task": null,
  "challenge": null,
  "errors": [],
  "meta": {}
}
```

各字段建议约定如下：

| 字段 | 作用 | 为什么必须统一 |
| --- | --- | --- |
| `ok` | 是否成功 | 宿主系统无需猜测状态 |
| `code` | 机器可读错误码/状态码 | 便于统一分支处理 |
| `message` | 人类可读说明 | 便于前端提示 |
| `result` | 业务结果主体 | 成功返回的核心数据 |
| `task` | 异步任务信息 | 避免同步阻塞 |
| `challenge` | 挑战信息 | 统一处理验证码、扫码确认等交互 |
| `errors` | 细粒度错误列表 | 便于一次返回多个校验失败项 |
| `meta` | 扩展元信息 | 放分页、平台差异信息 |

建议预定义一组模板级错误码：

- `OK`
- `INVALID_CONFIG`
- `AUTH_REQUIRED`
- `AUTH_EXPIRED`
- `CAPTCHA_REQUIRED`
- `QRCODE_CONFIRM_REQUIRED`
- `RATE_LIMITED`
- `PERMISSION_DENIED`
- `INVALID_PAYLOAD`
- `ASSET_UPLOAD_FAILED`
- `PUBLISH_FAILED`
- `TASK_PENDING`
- `TASK_FAILED`
- `PLATFORM_UNSUPPORTED`

### 0x0505: 统一任务模型与挑战模型

“文章发布平台”最大的共性之一，就是很多动作都不是同步完成的，所以模板必须内置任务模型。

建议 `task` 统一返回：

```json
{
  "task_id": "publish-123",
  "task_type": "publish",
  "status": "pending",
  "progress": 35,
  "created_at": 0,
  "updated_at": 0
}
```

建议任务状态统一为：

- `pending`
- `running`
- `waiting_challenge`
- `success`
- `failed`
- `cancelled`

建议 `challenge` 统一返回：

```json
{
  "challenge_id": "challenge-123",
  "type": "qrcode",
  "message": "请扫码确认发布",
  "payload": {}
}
```

建议挑战类型统一为：

- `qrcode`
- `captcha`
- `sms_code`
- `email_code`
- `manual_confirm`
- `password_confirm`

之所以必须定义这一层，是因为：

- 微信公众号可能出现扫码确认发布
- 某些平台可能出现短信验证码
- 某些后台系统可能需要管理员人工确认
- 宿主系统只有读懂统一的 `challenge` 结构，才能用同一套 UI 处理所有平台

### 0x0505A: 统一消息队列与操作回调协议

除了同步返回 `task` 和 `challenge`，插件还应该维护自己的运行时消息队列，供宿主平台轮询。

建议插件至少暴露 3 个接口：

- `poll_messages(payload)`
- `ack_messages(payload)`
- `invoke_action_callback(payload)`

推荐 `poll_messages(payload)` 输入：

- `cursor`
- `limit`
- `account_id`
- `task_id`
- `levels`

推荐返回：

```json
{
  "messages": [
    {
      "message_id": "msg-123",
      "plugin_id": "plugin-mp.weixin.qq.com",
      "account_id": "wechat-main",
      "task_id": "publish-123",
      "level": "error",
      "category": "challenge",
      "code": "WECHAT_QRCODE_CONFIRM_REQUIRED",
      "title": "需要扫码确认发布",
      "message": "公众号平台要求扫码确认后才能继续。",
      "detail": "当前草稿已创建，等待用户扫码。",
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
          "task_id": "publish-123",
          "account_id": "wechat-main"
        }
      }
    }
  ],
  "next_cursor": "cursor-124",
  "has_more": false,
  "queue_state": {
    "pending_count": 1,
    "working": true
  }
}
```

推荐消息字段：

- `level`: `info` / `warning` / `error` / `critical`
- `category`: `log` / `error` / `challenge` / `publish` / `review`
- `status`: `pending` / `acknowledged` / `resolved` / `expired`
- `display.channel`: `toast` / `notification` / `modal`

推荐 `ack_messages(payload)` 输入：

- `message_ids`
- `status`

推荐 `status` 至少支持：

- `acknowledged`
- `resolved`
- `dismissed`

如果消息需要用户进入插件专用页面处理，插件不要直接把函数对象暴露给平台，而要返回：

- `callback_name`
- `callback_payload`

再由宿主平台统一调用：

- `invoke_action_callback(payload)`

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
    "url": "http://127.0.0.1:9010/publish/challenge/publish-123"
  }
}
```

这套结构的目的，是让宿主平台可以：

- 统一轮询所有正在工作的插件
- 统一展示错误通知和模态框
- 统一在点击按钮后把用户带回插件自己的处理页

### 0x0506: 统一能力发现协议

模板插件不应该让宿主系统“猜”功能是否存在，而应该明确声明能力。  
建议 `get_capabilities()` 至少返回：

```json
{
  "auth_modes": ["cookie", "password", "qrcode"],
  "content_inputs": ["markdown", "html", "ast", "file_path"],
  "publish_modes": ["draft", "direct", "schedule", "one_click"],
  "article_ops": ["list", "get", "delete", "update"],
  "draft_ops": ["create", "list", "delete"],
  "asset_ops": ["upload", "list", "delete"],
  "quota_ops": ["query", "reset"],
  "analytics_ops": ["article_analytics"],
  "challenge_types": ["qrcode", "captcha", "sms_code"],
  "message_queue": {
    "poll": true,
    "ack": true,
    "action_callback": true
  },
  "web_console": true
}
```

之所以要单独规定这一层，是因为：

- 不同平台并不一定支持“正式发布”
- 有的平台没有“草稿箱”，但有“待审核”
- 有的平台没有 OpenAPI，只能自动化操作
- 有的平台可以上传素材，但不能查询素材列表

如果没有这一层，宿主系统就无法真正做到“一套模板接多个平台”。

### 0x0507: 标准目录分层规范

为了让所有平台插件都保持一致，建议把目录分成“必选目录、建议目录、可选目录”三类。

#### 1. 必选目录

| 目录 | 为什么必须有 | 这个目录用来干嘛 |
| --- | --- | --- |
| `src/` | 所有源代码必须有统一入口 | 放插件的全部业务代码 |
| `src/plugin.py` | 宿主系统必须知道从哪里加载插件 | 放插件主类和统一对外接口 |
| `src/common/` | 每个平台都会有配置、常量、错误、返回模型 | 放跨模块公共逻辑 |
| `src/account/` | 模板要求插件支持多账号配置，但账号真源由宿主平台管理 | 放账号字段定义、账号上下文适配、运行时账号会话映射 |
| `src/web/` | 模板要求插件必须可单独调试 | 放本地 Web 控制台和 HTTP 接口 |
| `config/` | 所有平台都需要默认配置和环境变量模板 | 放默认配置和 `.env.example` |
| `README.md` | 模板插件必须自解释 | 放功能说明、接口、目录和使用方式 |
| `manifest.json` | 宿主系统必须先读取插件元数据 | 放插件清单和能力声明 |

#### 2. 建议目录

| 目录 | 为什么建议有 | 这个目录用来干嘛 |
| --- | --- | --- |
| `src/login/` | 大多数内容平台都存在登录流程 | 放认证与会话管理逻辑 |
| `src/publish/` | 发布是平台插件核心能力 | 放校验、转换、预发布、发布逻辑 |
| `src/article/` | 大多数平台会需要文章管理 | 放文章查询、删除、更新逻辑 |
| `src/api/` | 只要平台有 OpenAPI，就应该隔离一层客户端 | 放接口封装、注册表、配额逻辑 |
| `src/storage/` | 插件仍然需要管理 `.env`、Token、Cookie、运行时缓存 | 放本地运行时数据封装，但不存宿主平台账号真源 |
| `res/` | 运行时总会有临时文件和缓存 | 放截图、缓存、SQLite 等运行时数据 |
| `test/` | 模板如果没有测试目录，后续复用成本会很高 | 放单元、集成、端到端测试 |

#### 3. 可选目录

| 目录 | 为什么可选 | 这个目录用来干嘛 |
| --- | --- | --- |
| `src/marktrans/` | 不是所有平台都依赖 MarkTrans | 放内容转换引擎集成层 |
| `src/browser/` | 只有需要自动化时才需要浏览器封装 | 放 Chromium/Playwright/DrissionPage 适配 |
| `src/observability/` | 只有需要跨模块记录运行指标时才需要单独拆分 | 放发布耗时、失败率、重试次数、运行日志汇总 |
| `lib/` | 只有引入 vendored 第三方项目时才需要 | 放内嵌依赖或二进制组件 |
| `src/comments/` | 只有支持评论管理的平台才需要 | 放评论查询、回复、删除逻辑 |
| `src/review/` | 只有有审核流的平台才需要 | 放送审、审核、审批逻辑 |

### 0x0508: 为什么要这样规定目录

目录规范不是为了“看起来工整”，而是为了让模板真正可复用。

| 设计目标 | 为什么需要目录规范 |
| --- | --- |
| 宿主系统统一加载 | 每个平台都知道从 `manifest.json` 和 `src/plugin.py` 进入 |
| 后续插件复制成本低 | 新平台直接复制模板目录，不需要重新设计骨架 |
| 模块职责清楚 | 登录、发布、文章、API、存储各自归位，不会越写越乱 |
| 便于并行开发 | 不同模块可由不同人并行实现，减少冲突 |
| 便于测试 | 每个模块天然有清晰的测试边界 |
| 便于替换实现 | 例如某个平台只有自动化，没有 API，也能只替换 `login/`、`publish/`、`browser/` 的内部实现 |
| 便于宿主系统做自动发现 | 宿主系统可以按约定路径自动读取配置、路由、能力和文档 |

### 0x0509: 推荐的 Template 目录骨架

下面这份目录骨架，更适合作为“以后所有平台插件”的统一模板：

```text
platform-plugin-template/          # 文章平台插件模板根目录
|-- app.py                         # 独立调试入口
|-- manifest.json                  # 插件清单与能力声明
|-- README.md                      # 模板说明与平台说明
|-- requirements.txt               # Python 依赖
|-- config/                        # 配置目录
|   |-- default.json               # 默认配置
|   `-- .env.example               # 环境变量模板
|-- res/                           # 运行时资源目录
|   |-- tmp/                       # 临时文件 - 例如二维码截图、临时下载素材
|   |-- cache/                     # 缓存文件
|   `-- data/                      # 本地运行时数据 - 不存宿主平台账号真源
|-- src/                           # 源码目录
|   |-- plugin.py                  # 插件统一入口
|   |-- common/                    # 公共基础设施
|   |-- account/                   # 账号上下文适配与运行时会话管理
|   |-- login/                     # 登录与认证
|   |-- publish/                   # 发布与草稿
|   |-- article/                   # 文章管理与文章运营分析
|   |-- api/                       # 平台 API 封装
|   |-- storage/                   # 本地运行时存储
|   |-- web/                       # Web 控制台
|   |-- browser/                   # 浏览器自动化适配
|   |-- marktrans/                 # 可选的内容转换引擎集成
|   |-- comments/                  # 评论管理
|   |-- review/                    # 审核流管理
|   |-- observability/             # 可选的运行指标与日志聚合
|   `-- extensions/                # 平台特有扩展能力
`-- test/                          # 测试目录
    |-- unit/                      # 单元测试
    |-- integration/               # 集成测试
    `-- e2e/                       # 端到端测试
```

### 0x0510: 每个目录下建议存放的具体内容

这一节不是讲“目录名叫什么”，而是讲“这个目录里面到底应该放什么，不应该放什么”。

#### 1. 根目录

- `app.py`
  用来放独立调试入口，例如 `python app.py` 启动本地控制台。
  不要把核心业务逻辑堆在这里，核心逻辑应全部进入 `src/`。
- `manifest.json`
  用来放插件标识、平台名、版本号、入口路径、能力声明。
  宿主系统会优先读取这个文件，所以不要把业务配置放进去。
- `README.md`
  用来放插件定位、接口协议、目录规范、使用说明、当前边界。
  这是模板复用时最重要的说明文件。
- `requirements.txt`
  用来放 Python 依赖。
  不要把账号、环境变量或运行时参数写进这里。

#### 2. `config/`

- `default.json`
  放非敏感默认配置，例如浏览器默认模式、默认超时、默认发布策略。
- `.env.example`
  放环境变量模板和字段示例。
  这里只能放示例键名，不能放真实账号凭据。
- `templates/`
  放可复用的配置模板、平台默认表单模板、调试模板。

这个目录的核心作用是“定义配置结构”，而不是“保存账号真源”。

#### 3. `res/`

- `tmp/`
  放临时文件，例如二维码截图、页面截图、临时下载图片、临时导出结果。
- `cache/`
  放缓存文件，例如接口目录缓存、预览 HTML 缓存、临时 Token 缓存。
- `data/`
  放插件运行时内部使用的 SQLite、索引文件、临时状态文件。
  这里不应该存放宿主平台托管的账号真源。

这个目录的核心作用是“放运行时资源”，不是“长期托管业务主数据”。

#### 4. `src/common/`

- `config.py`
  放配置加载、配置合并、配置校验入口。
- `constants.py`
  放跨模块共享常量，例如路径、默认超时、状态码常量。
- `errors.py`
  放统一错误类型和错误码映射。
- `models.py`
  放跨模块通用模型，例如 `TaskInfo`、`ChallengeInfo`、`PluginManifest`。
- `result.py`
  放统一返回协议封装。

凡是多个模块都可能复用的基础逻辑，都应该优先归到这里。

#### 5. `src/account/`

- `schema.py`
  定义平台账号需要哪些字段，例如 `account_id`、`appid`、`appsecret`、`cookie`。
- `context.py`
  把宿主平台传入的账号数据转换成插件内部统一可用的账号上下文。
- `runtime.py`
  存放当前进程里“当前激活账号”的运行态对象。
- `session_registry.py`
  按 `account_id` 维护浏览器实例、标签页、Token、Cookie 等运行时会话映射。

这个目录只负责“账号上下文”和“运行时会话”，不负责“账号持久化真源”。

#### 6. `src/login/`

- `service.py`
  放登录模块统一入口。
- `state.py`
  放登录状态定义，例如 `WAIT_SCAN`、`LOGGED_IN`、`EXPIRED`。
- `error_queue.py`
  放登录错误队列和错误确认逻辑。
- `cookie_login.py`
  放 Cookie 注入登录策略。
- `password_login.py`
  放账号密码登录策略。
- `qrcode_login.py`
  放二维码登录策略。
- `monitor_app.py`
  放登录调试和状态展示页面。

这个目录的核心职责是“认证”和“会话建立”。

#### 7. `src/publish/`

- `service.py`
  放发布统一入口。
- `validator.py`
  放发布前参数校验、长度限制校验、素材存在性校验。
- `transformer.py`
  放 Markdown / HTML / AST 等内容适配编排逻辑。
- `preview.py`
  放预发布检查逻辑。
- `draft.py`
  放草稿创建与草稿箱交互。
- `direct.py`
  放正式发布逻辑。
- `automation.py`
  放自动化发布流程，例如扫码确认发布。
- `assets.py`
  放图片、封面图、附件上传与替换逻辑。

这个目录的核心职责是“从内容输入到发布完成”的整条链路。

#### 8. `src/article/`

- `service.py`
  放文章管理统一入口。
- `query.py`
  放文章列表、详情查询逻辑。
- `delete.py`
  放删除、撤回、隐藏等逻辑。
- `update.py`
  放文章更新逻辑。
- `analytics.py`
  放文章阅读、点赞、评论、转发等运营分析数据查询。

如果只是文章运营数据，建议放这里，不要单独开一个模糊的 `metrics/` 目录。

#### 9. `src/api/`

- `wechat_client.py` 或平台客户端
  放底层请求封装。
- `registry.py`
  放支持的 API 列表、接口分类、文档链接、权限状态。
- `quota.py`
  放接口配额查询与额度读取。
- `reset.py`
  放额度重置或接口状态刷新。
- `dispatcher.py`
  放统一 OpenAPI 调用入口。

这个目录的核心职责是“平台接口封装”，不是文章业务本身。

#### 10. `src/storage/`

- `env_store.py`
  放 `.env` 的读取、写入和合并逻辑。
- `token_store.py`
  放 Access Token / Stable Token 的缓存逻辑。
- `cookie_store.py`
  放 Cookie 的导入、导出、过期校验逻辑。
- `runtime_store.py`
  放非账号真源的运行时索引、缓存状态、临时映射。

这个目录可以存“运行时缓存”，但不应该替代宿主平台做“账号主存储”。

#### 11. `src/web/`

- `app.py`
  放 Flask/FastAPI 应用入口和路由注册。
- `schemas.py`
  放请求体、响应体、表单结构定义。
- `routes/`
  按模块拆路由，例如 `settings.py`、`login.py`、`publish.py`。
- `templates/`
  放 HTML 模板。
- `static/`
  放前端脚本、样式、图片资源。

这个目录的核心职责是“把插件能力以本地控制台方式暴露出来”。

#### 12. `src/browser/`

- `chromium.py`
  放浏览器启动与配置。
- `session.py`
  放浏览器对象、标签页对象、生命周期管理。

这个目录只有在插件依赖自动化操作时才需要。

#### 13. `src/marktrans/`

- `integration.py`
  放与 MarkTrans 的底层集成逻辑。
- `service.py`
  放对外统一的内容转换服务。
- `web.py`
  放 MarkTrans 页面桥接与路由。

这个目录只有在模板明确依赖 MarkTrans 之类的内容转换引擎时才需要。

#### 14. `src/comments/`

- 放评论查询、评论回复、评论删除、评论审核逻辑。

只有平台支持评论管理时才需要建立这个目录。

#### 15. `src/review/`

- 放送审、审批、审核状态查询、审核驳回原因处理等逻辑。

只有平台存在审核流时才需要这个目录。

#### 16. `src/observability/`

- 放运行日志汇总、发布耗时统计、失败率统计、重试统计等横切指标。

这个目录和文章运营分析不是一回事；它关注的是“插件运行情况”，不是“文章业务数据”。

#### 17. `src/extensions/`

- 放平台特有扩展能力，例如公众号原创声明、专栏挂载、定制封面布局、私有 API 适配。

这个目录的作用是“容纳平台差异”，避免把模板主干污染掉。

#### 18. `test/`

- `unit/`
  放纯逻辑单元测试。
- `integration/`
  放模块之间联调测试，例如发布模块和 API 模块联调。
- `e2e/`
  放真实或半真实场景下的端到端测试，例如登录 -> 转换 -> 发布草稿。

这个目录的核心作用是保证模板被复制到新平台后仍然可验证、可回归。

### 0x0511: 对你当前插件的落地建议

如果你准备把这个微信公众号插件直接升级成模板，我建议按下面顺序演进：

1. 先把 `get_manifest()`、`get_capabilities()`、`get_config_schema()`、`get_account_schema()`、`get_publish_schema()` 定下来
2. 再把 `publish()` 从“微信专属实现”抽象成模板接口，内部再映射到 `publish_draft()` / `publish_one_click()`
3. 然后补统一返回协议、任务模型、挑战模型
4. 再补账号上下文激活、运行时会话注册、登录态导入导出
5. 最后再补文章管理、素材管理、评论管理、审核流这些平台差异能力

这样做的好处是：

- 第一阶段先统一协议
- 第二阶段再统一实现
- 后面做其他平台时，就不需要重新设计插件骨架
- 你现在这个插件也不会因为一次性大重构而失控

## 当前功能总览

### 1. 系统配置管理

- 读取 `config/default.json` 和 `config/.env`
- 支持把运行配置持久化到本地 `config/.env`
- 支持仅保存到当前浏览器会话，关闭浏览器后自动失效
- 支持配置 AppID、AppSecret、作者、封面图、正文配图、附件目录、浏览器路径、默认 MarkTrans 风格
- 支持 `stable_token` 开关、强制刷新和本地缓存

### 2. 微信公众号扫码登录辅助

- 基于 `DrissionPage` 启动 Chromium/Chrome 访问 `https://mp.weixin.qq.com/`
- 自动定位登录二维码
- 提供二维码截图与登录面板截图
- 识别登录状态：
  - `WAIT_SCAN`
  - `SCANNED`
  - `EXPIRED`
  - `LOGGED_IN`
- 支持二维码失效后刷新重扫
- 提供独立登录监控 Flask 应用能力

### 3. Markdown 转换与预览

- 支持直接输入 Markdown 文本
- 支持传入本地 Markdown 文件路径并自动读取内容
- 通过 vendored `MarkTrans` 完成 Markdown 到 AST、再到 HTML 的转换
- 支持指定 `marktrans_style_id` 切换转换样式
- 返回转换后的 HTML、AST 和当前激活样式信息
- 自动推断 Markdown 附件目录，方便解析相对图片资源

### 4. 微信草稿发布

- 调用微信公众号 OpenAPI 获取 `access_token`
- 支持优先使用 `stable_token`
- 上传封面图到素材库
- 可选上传正文配图并插入到正文顶部
- 自动把正文中的本地图片、远程图片、嵌入图片上传到微信并替换为微信图片 URL
- 自动从 Markdown 一级标题提取文章标题；若没有标题则回退到文件名
- 调用 `/draft/add` 创建图文草稿

### 5. API 配额查询

- 支持直接传入 CGI 路径查询 OpenAPI 配额
- 支持从 Markdown 文档中批量提取 CGI 路径
- 默认至少可查询 `/cgi-bin/token`

### 6. 内嵌 MarkTrans 工作台

插件内嵌了 `lib/marktrans`，并开放了完整的本地工作台入口：

- `/workbench`：Markdown 转换工作台
- `/docs`：中文文档
- `/docs/en`：英文文档
- `/styles`：风格管理
- `/admin`：规则与数据库管理

同时还提供了一组 MarkTrans 管理接口：

- 查询全部风格、查询当前激活风格
- 激活某个风格
- 复制已有风格
- 查询 `mapping_base`、`mapping_style`、`mapping_rule`
- 执行只读 SQL 查询（仅允许 `SELECT` / `PRAGMA`）
- 对映射表做新增、更新、删除
- 通过本地文件选择器挑选 Markdown 文件或附件目录

## Web 控制台说明

启动后默认访问：

```text
http://127.0.0.1:9010
```

控制台分为 5 个区域：

- 系统设置：维护公众号 API 凭据、默认素材和默认风格
- 登录管理：启动登录会话、查看二维码、查看页面截图、刷新二维码
- 发布中心：加载 Markdown、预览转换结果、发布到草稿箱
- MarkTrans 工作台：直接嵌入 MarkTrans 原始页面
- API 配额：查询 OpenAPI 配额信息

## 内容处理流程

发布中心当前的实际处理流程如下：

1. 接收 Markdown 文本，或读取 `article_path` 指向的 Markdown 文件
2. 调用 MarkTrans 解析出 AST
3. 如有图片资源，按需上传到微信并回写 AST
4. 把 AST 翻译成 HTML
5. 上传封面图和正文配图
6. 调用微信公众号草稿接口创建草稿

## 配置说明

复制示例配置：

```bash
copy config\.env.example config\.env
```

至少建议配置以下项：

- `WECHAT_APPID`
- `WECHAT_APPSECRET`
- `WECHAT_AUTHOR`
- `WECHAT_THUMB_IMAGE`
- `WECHAT_BODY_IMAGE`
- `WECHAT_ATTACHMENT_DIRECTORY`
- `WECHAT_BROWSER_PATH`
- `WECHAT_MARKTRANS_STYLE_ID`

示例 `config/.env`：

```env
WECHAT_APPID=
WECHAT_APPSECRET=
WECHAT_USE_STABLE_TOKEN=1
WECHAT_STABLE_FORCE_REFRESH=0
WECHAT_AUTHOR=ObsidianReleaseTools
WECHAT_THUMB_IMAGE=
WECHAT_ARTICLE_DIGEST=
WECHAT_BODY_IMAGE=
WECHAT_ATTACHMENT_DIRECTORY=
WECHAT_MARKTRANS_STYLE_ID=0
WECHAT_BROWSER_PATH=
WECHAT_HEADLESS=0
```

说明：

- 如果未配置 `WECHAT_BROWSER_PATH`，插件会尝试寻找仓库内的便携版 Chrome
- `WECHAT_THUMB_IMAGE` 是发布草稿时的必填资源；不传本次封面图时会回退到这个默认值
- `WECHAT_ATTACHMENT_DIRECTORY` 可作为 Markdown 相对资源的默认查找目录
- `WECHAT_MARKTRANS_STYLE_ID` 用于指定默认转换风格

## 运行方式

安装依赖：

```bash
pip install -r requirements.txt
```

启动本地控制台：

```bash
python app.py
```

## 项目结构

```text
plugin-mp.weixin.qq.com/           # 插件根目录
|-- app.py                         # 本地控制台启动入口
|-- manifest.json                  # 插件清单文件
|-- config/                        # 配置目录
|-- lib/                           # 第三方依赖目录
|   `-- marktrans/                 # 内嵌的 MarkTrans 项目
|-- res/                           # 运行时资源目录
|-- src/                           # 核心源码目录
|   |-- api/                       # 微信 OpenAPI 封装
|   |-- browser/                   # 浏览器驱动与封装
|   |-- common/                    # 公共配置与常量
|   |-- converter/                 # 内容转换辅助模块
|   |-- login/                     # 登录模块
|   |-- marktrans/                 # MarkTrans 集成模块
|   |-- metrics/                   # 指标与配额模块
|   |-- publish/                   # 发布模块
|   |-- web/                       # Web 控制台模块
|   `-- plugin.py                  # 插件统一入口
`-- test/                          # 测试目录
```

## 当前实现边界

这部分建议在接入其他系统时重点留意：

- 当前发布主链路以 Markdown 输入为主，`article_markdown` 和 Markdown 文件路径是最稳定的输入方式
- 虽然接口层保留了 `article_html`、`article_ast` 参数，但当前 `build_article_html()` 的实际实现没有把它们作为主路径启用
- 当前代码里已经实现的是“发布到草稿箱”，没有保留直接一键正式发布的接口
- API 配额查询已经可用，但文章阅读量、点赞量、评论量等运营指标尚未接入
- 登录能力依赖本地可用的 Chromium/Chrome 以及 `DrissionPage`

## manifest 能力声明

`manifest.json` 当前声明的插件能力如下：

```json
[
  "login",
  "publish_draft",
  "publish_one_click",
  "query_api_quota",
  "collect_metrics",
  "web_console"
]
```

其中：

- `login`
- `publish_draft`
- `query_api_quota`
- `collect_metrics`
- `web_console`

都能在当前代码中找到对应实现。

这里需要特别说明：

- `collect_metrics` 是当前代码里的历史命名
- 从 Template 规范视角，更建议把它拆解理解为 `query_api_quota()`、`get_article_analytics()`、`call_openapi()` 这几类更明确的能力

`publish_one_click` 仍保留在声明中，但当前代码主实现已经收敛到“草稿发布”链路，后续如果需要恢复正式发布能力，建议基于现有草稿发布结果继续补全。
