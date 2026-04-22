# 插件 `manifest.json` 字段规范

## 1. 文档目的

本文档用于规范插件根目录下 `manifest.json` 的字段定义、字段含义和推荐写法，作为插件接入平台时的静态清单标准。

`manifest.json` 的定位是：

- 插件的静态说明书
- 平台加载插件前的第一份事实源
- 插件能力、展示信息、发布字段声明的统一入口

本文档不描述运行时状态，不包含账号密钥、实时登录态、实时配额等动态数据。

---

## 2. 基本规则

### 2.1 文件位置

`manifest.json` 必须位于插件根目录，例如：

```text
plugins/
└── plugin-mp.weixin.qq.com/
    ├── manifest.json
    ├── README.md
    └── src/
        └── plugin.py
```

### 2.2 数据格式

- 文件格式必须是合法 JSON 对象
- 编码建议使用 UTF-8
- 顶层必须是对象，不能是数组或其它类型

### 2.3 字段设计原则

适合放进 `manifest.json` 的内容：

- 平台在加载前就应该知道的信息
- 相对稳定的能力声明
- 平台页面展示所需的静态元信息
- 发布页静态字段定义

不适合放进 `manifest.json` 的内容：

- 用户账号数据
- cookie、token、密码、appsecret 等敏感值
- 当前登录状态
- 动态选项列表
- 实时配额
- 用户修改后的配置值

---

## 3. 顶层字段清单

下表中的“状态”分为：

- `必填`：当前平台加载校验已经要求必须存在
- `已支持可选`：当前平台代码已识别，但不是必填
- `建议新增`：建议纳入规范，便于后续扩展

| 字段 | 类型 | 状态 | 含义 |
| --- | --- | --- | --- |
| `id` | `string` | 必填 | 插件唯一标识 |
| `name` | `string` | 必填 | 插件显示名称 |
| `version` | `string` | 必填 | 插件版本号 |
| `platform` | `string` | 必填 | 插件所对应的平台标识 |
| `description` | `string` | 建议新增 | 插件详细说明 |
| `short_description` | `string` | 建议新增 | 插件短摘要，用于卡片和列表 |
| `entry` | `string` | 必填 | 插件入口文件相对路径 |
| `capabilities` | `string[]` | 必填 | 插件能力标签列表 |
| `interface_version` | `string` | 已支持可选 | 插件契约版本 |
| `min_platform_version` | `string` | 已支持可选 | 插件要求的平台最低版本 |
| `category` | `string` | 建议新增 | 插件分类 |
| `tags` | `string[]` | 建议新增 | 插件标签 |
| `vendor` | `string` | 建议新增 | 插件作者或组织名 |
| `homepage` | `string` | 建议新增 | 插件主页或文档地址 |
| `repository` | `string` | 建议新增 | 插件源码仓库地址 |
| `logo` | `object` | 建议新增 | 插件图标声明 |
| `auth_modes` | `string[]` | 建议新增 | 插件支持的认证方式 |
| `api_credentials_schema` | `object` | 建议新增 | API 调用所需密钥字段及获取引导 |
| `supports_multi_account` | `boolean` | 建议新增 | 是否支持多账号 |
| `supported_content_types` | `string[]` | 建议新增 | 支持发布的内容类型 |
| `content_type_configs` | `object` | 建议新增 | 针对内容类型的细粒度配置 |
| `supported_asset_types` | `string[]` | 建议新增 | 支持上传的素材类型 |
| `publish_modes` | `string[]` | 建议新增 | 支持的发布模式 |
| `runtime_requirements` | `object` | 建议新增 | 插件运行环境要求 |
| `publishConfig` | `object` | 当前已使用 | 发布页字段声明配置 |

---

## 4. 当前平台必填字段

以下字段当前已经被平台侧校验逻辑要求存在。

### 4.1 `id`

- 类型：`string`
- 是否必填：是
- 规则：
  - 必须非空
  - 必须以 `plugin-` 开头
  - 应保持全局唯一

示例：

```json
"id": "plugin-mp.weixin.qq.com"
```

说明：

- 这是平台内部识别插件的主键
- 目录名建议与 `id` 保持一致

### 4.2 `name`

- 类型：`string`
- 是否必填：是
- 规则：
  - 必须非空
  - 用于页面展示

示例：

```json
"name": "微信公众号"
```

### 4.3 `version`

- 类型：`string`
- 是否必填：是
- 规则：
  - 必须非空
  - 建议使用语义化版本号

示例：

```json
"version": "0.1.0"
```

### 4.4 `platform`

- 类型：`string`
- 是否必填：是
- 规则：
  - 必须非空
  - 表示插件对应的平台标识

示例：

```json
"platform": "mp.weixin.qq.com"
```

### 4.5 `entry`

- 类型：`string`
- 是否必填：是
- 规则：
  - 必须非空
  - 必须是插件根目录内的相对路径
  - 不能是绝对路径
  - 不能包含 `..`

示例：

```json
"entry": "src/plugin.py"
```

说明：

- 平台会先读 `entry`，再去导入插件入口模块
- 运行时 `plugin.get_manifest().entry` 也必须与这里一致

### 4.6 `capabilities`

- 类型：`string[]`
- 是否必填：是
- 规则：
  - 必须是数组
  - 数组项必须都是非空字符串

示例：

```json
"capabilities": [
  "login",
  "publish_draft",
  "publish_one_click",
  "web_console"
]
```

说明：

- 这是 manifest 层的静态能力标签
- 它和运行时 `get_capabilities()` 不是一回事，但会一起参与平台能力索引

---

## 5. 当前平台已识别的可选字段

### 5.1 `interface_version`

- 类型：`string`
- 是否必填：否
- 当前状态：平台 `validator.py` 已识别
- 含义：插件所遵循的平台契约版本

示例：

```json
"interface_version": "1.0"
```

建议：

- 平台未来如果有契约升级，优先用这个字段做兼容分流

### 5.2 `min_platform_version`

- 类型：`string`
- 是否必填：否
- 当前状态：平台 `validator.py` 已识别
- 含义：插件要求的平台最低版本

示例：

```json
"min_platform_version": "0.1.0"
```

建议：

- 平台后续可以在加载时据此阻断不兼容插件

---

## 6. 建议新增的展示与元信息字段

### 6.1 `description`

- 类型：`string`
- 是否必填：否
- 含义：插件详细说明，用于详情页或发布页介绍

示例：

```json
"description": "发布文章到微信公众号草稿箱"
```

### 6.2 `short_description`

- 类型：`string`
- 是否必填：否
- 含义：插件卡片摘要

示例：

```json
"short_description": "发布内容到微信公众号草稿箱或正式渠道"
```

建议：

- 长度控制在一行或两行摘要范围内

### 6.3 `category`

- 类型：`string`
- 是否必填：否
- 含义：插件分类

建议取值：

- `publisher`
- `analytics`
- `utility`
- `integration`
- `workflow`

示例：

```json
"category": "publisher"
```

### 6.4 `tags`

- 类型：`string[]`
- 是否必填：否
- 含义：插件标签

示例：

```json
"tags": ["wechat", "publish", "article"]
```

### 6.5 `vendor`

- 类型：`string`
- 是否必填：否
- 含义：插件作者或组织名

示例：

```json
"vendor": "ObsidianReleaseTools"
```

### 6.6 `homepage`

- 类型：`string`
- 是否必填：否
- 含义：插件主页或文档地址

示例：

```json
"homepage": "https://example.com/plugins/wechat"
```

### 6.7 `repository`

- 类型：`string`
- 是否必填：否
- 含义：插件源码仓库地址

示例：

```json
"repository": "https://github.com/example/wechat-plugin"
```

---

## 7. 建议新增的能力声明字段

### 7.1 `auth_modes`

- 类型：`string[]`
- 是否必填：否
- 含义：插件支持的认证方式

建议取值：

- `cookie`
- `password`
- `qrcode`
- `token`
- `oauth`

示例：

```json
"auth_modes": ["cookie", "password", "qrcode"]
```

说明：

- 用于账号管理页和平台引导逻辑
- 不应在这里放真实凭证

### 7.2 `supports_multi_account`

- 类型：`boolean`
- 是否必填：否
- 含义：是否支持多账号

示例：

```json
"supports_multi_account": true
```

### 7.3 `api_credentials_schema`

- 类型：`object`
- 是否必填：否
- 含义：声明插件调用平台 API 所需的密钥字段，以及引导用户去哪里获取这些字段

推荐结构：

```json
"api_credentials_schema": {
  "enabled": true,
  "doc_url": "https://developers.weixin.qq.com/doc/offiaccount/Basic_Information/Get_access_token.html",
  "fields": [
    {
      "key": "appid",
      "label": "AppID",
      "type": "text",
      "required": true,
      "secret": false,
      "description": "公众号开发者 AppID",
      "placeholder": "请输入 AppID",
      "obtain_url": "https://mp.weixin.qq.com/"
    },
    {
      "key": "appsecret",
      "label": "AppSecret",
      "type": "password",
      "required": true,
      "secret": true,
      "description": "公众号开发者 AppSecret",
      "placeholder": "请输入 AppSecret",
      "obtain_url": "https://mp.weixin.qq.com/"
    }
  ]
}
```

字段说明：

| 子字段 | 类型 | 含义 |
| --- | --- | --- |
| `enabled` | `boolean` | 是否启用 API 密钥引导 |
| `doc_url` | `string` | API 文档或获取 token 的文档地址 |
| `fields` | `object[]` | 密钥字段定义列表 |
| `fields[].key` | `string` | 字段唯一键，如 `appid`、`appsecret` |
| `fields[].label` | `string` | 平台展示名称 |
| `fields[].type` | `string` | 输入类型，建议 `text` 或 `password` |
| `fields[].required` | `boolean` | 是否必填 |
| `fields[].secret` | `boolean` | 是否按敏感字段处理 |
| `fields[].description` | `string` | 字段说明 |
| `fields[].placeholder` | `string` | 输入提示 |
| `fields[].obtain_url` | `string` | 获取该字段的页面地址 |

说明：

- 这个字段描述的是“该收集什么”，不是“真实值是什么”。
- 它适合用于平台渲染 API 密钥填写界面、文档跳转入口、字段说明提示。
- 真实的 `appid`、`appsecret` 仍然应该保存在账号系统或配置系统，不应该写进 manifest。

和 `get_account_schema()` 的边界：

- `api_credentials_schema`：偏静态引导，告诉平台“需要哪些 API 密钥字段、去哪里获取”。
- `get_account_schema()`：偏运行时契约，告诉平台“插件最终需要哪些账号上下文字段”。

### 7.4 `supported_content_types`

- 类型：`string[]`
- 是否必填：否
- 含义：插件支持发布的内容类型

建议取值：

- `article`
- `video`
- `image_text`
- `attachment`
- `short_post`
- `audio`

示例：

```json
"supported_content_types": ["article", "video", "image_text", "attachment"]
```

说明：

- 这是插件静态能力声明，适合做平台筛选、页面引导、表单切换

### 7.5 `content_type_configs`

- 类型：`object`
- 是否必填：否
- 含义：对 `supported_content_types` 的细粒度补充描述

推荐结构：

```json
"content_type_configs": {
  "article": {
    "label": "文章",
    "enabled": true,
    "default_publish_mode": "draft"
  },
  "video": {
    "label": "视频",
    "enabled": true,
    "default_publish_mode": "direct_publish"
  }
}
```

字段说明：

| 子字段 | 类型 | 含义 |
| --- | --- | --- |
| `label` | `string` | 平台展示名称 |
| `enabled` | `boolean` | 当前是否启用此内容类型 |
| `default_publish_mode` | `string` | 默认发布模式 |

### 7.6 `supported_asset_types`

- 类型：`string[]`
- 是否必填：否
- 含义：插件支持上传或消费的素材类型

建议取值：

- `image`
- `video`
- `audio`
- `file`
- `cover`
- `thumbnail`

示例：

```json
"supported_asset_types": ["image", "cover", "file"]
```

### 7.7 `publish_modes`

- 类型：`string[]`
- 是否必填：否
- 含义：插件支持的发布模式

建议取值：

- `draft`
- `direct_publish`
- `scheduled_publish`

示例：

```json
"publish_modes": ["draft", "direct_publish"]
```

### 7.8 `runtime_requirements`

- 类型：`object`
- 是否必填：否
- 含义：插件运行环境要求

推荐结构：

```json
"runtime_requirements": {
  "python": ">=3.11",
  "browser": ["chromium"],
  "os": ["windows", "macos"]
}
```

---

## 8. `logo` 字段规范

### 8.1 设计原则

`logo` 建议承载“图标语义 + SVG 数据”，不建议直接塞整段 HTML 或平台 CSS class。

推荐原因：

1. 平台可以统一控制外层视觉风格。
2. 不把插件契约绑定到具体前端 class 命名。
3. 更适合跨 Web / Electron / 后续其它端复用。
4. 避免原始 HTML 注入带来的维护和安全问题。

### 8.2 不推荐的写法

```json
"logo_html": "<div class='w-10 h-10 rounded-xl bg-accent-green/20 ...'>...</div>"
```

不推荐原因：

- 耦合 Tailwind 和具体平台实现
- 后续样式系统变化时难维护
- 不利于复用

### 8.3 推荐方案一：预置图标

优先推荐用平台预置图标 key。

```json
"logo": {
  "type": "preset",
  "key": "wechat",
  "tone": "green"
}
```

字段说明：

| 子字段 | 类型 | 含义 |
| --- | --- | --- |
| `type` | `string` | 固定为 `preset` |
| `key` | `string` | 平台图标库中的图标名 |
| `tone` | `string` | 图标主色语义值 |

### 8.4 推荐方案二：SVG 描述

当平台没有预置图标时，允许插件声明 SVG 数据。

```json
"logo": {
  "type": "svg",
  "viewBox": "0 0 24 24",
  "paths": [
    {
      "d": "M8.691 2.188C3.891 2.188 0 5.476 0 9.53...",
      "fill": "currentColor"
    }
  ],
  "tone": "green",
  "backgroundTone": "green",
  "shape": "rounded-xl"
}
```

字段说明：

| 子字段 | 类型 | 含义 |
| --- | --- | --- |
| `type` | `string` | 固定为 `svg` |
| `viewBox` | `string` | SVG viewBox |
| `paths` | `object[]` | SVG path 列表 |
| `paths[].d` | `string` | SVG path 的 `d` 值 |
| `paths[].fill` | `string` | 建议使用 `currentColor` |
| `tone` | `string` | 图标前景色语义值 |
| `backgroundTone` | `string` | 背景色语义值 |
| `shape` | `string` | 容器形状语义值 |

### 8.5 `logo` 字段约束建议

- `tone`、`backgroundTone`、`shape` 应使用语义枚举值
- 不建议写平台具体 CSS class
- 图标大小、边框、阴影、hover 效果由平台统一控制

建议语义值示例：

- `tone`: `green`、`blue`、`red`、`yellow`、`cyan`、`muted`
- `shape`: `rounded-xl`、`rounded-full`、`square`

---

## 9. `publishConfig` 字段规范

`publishConfig` 当前已经是平台发布页实际消费的静态字段入口。

### 9.1 顶层结构

推荐结构：

```json
"publishConfig": {
  "defaultContentType": "article",
  "standardFields": ["title", "cover", "digest"],
  "extendedFields": [],
  "platformExtensions": {},
  "fieldMapping": {},
  "requiredFields": [],
  "hints": {}
}
```

### 9.2 子字段说明

#### `defaultContentType`

- 类型：`string`
- 含义：默认内容类型

示例：

```json
"defaultContentType": "article"
```

#### `standardFields`

- 类型：`string[]`
- 含义：启用的平台标准字段

常见值：

- `title`
- `cover`
- `digest`
- `category`
- `tags`
- `comments`
- `visibility`
- `original_url`

示例：

```json
"standardFields": ["title", "cover", "digest"]
```

#### `extendedFields`

- 类型：`object[]`
- 含义：插件自定义字段，使用平台统一字段模板渲染

单个字段推荐结构：

```json
{
  "key": "author",
  "label": "作者",
  "type": "text",
  "placeholder": "请输入作者名称",
  "description": "文章作者名称",
  "default": "",
  "required": false
}
```

可用类型建议：

- `text`
- `textarea`
- `select`
- `radio`
- `toggle`
- `tag-input`
- `number`
- `info-block`

#### `platformExtensions`

- 类型：`object`
- 含义：平台增强字段声明

说明：

- 当前平台发布页最终仍以平台侧统一扩展为主
- manifest 中声明的 `platformExtensions` 更适合作为插件建议值，而不是强绑定平台 UI

#### `fieldMapping`

- 类型：`object`
- 含义：平台字段到插件内部字段的映射关系

示例：

```json
"fieldMapping": {
  "title": "title",
  "cover": "thumb_image",
  "digest": "digest"
}
```

#### `requiredFields`

- 类型：`string[]`
- 含义：插件要求的必填字段

示例：

```json
"requiredFields": ["cover"]
```

#### `hints`

- 类型：`object`
- 含义：字段提示文案

示例：

```json
"hints": {
  "cover": "封面图片是必需的",
  "title": "标题可从 Markdown 文件中自动提取"
}
```

---

## 10. 完整示例

```json
{
  "id": "plugin-mp.weixin.qq.com",
  "name": "微信公众号",
  "version": "0.1.0",
  "platform": "mp.weixin.qq.com",
  "description": "发布文章到微信公众号草稿箱",
  "short_description": "发布内容到微信公众号草稿箱或正式渠道",
  "entry": "src/plugin.py",
  "capabilities": [
    "login",
    "publish_draft",
    "publish_one_click",
    "web_console"
  ],
  "interface_version": "1.0",
  "min_platform_version": "0.1.0",

  "category": "publisher",
  "tags": ["wechat", "publish", "article"],
  "vendor": "ObsidianReleaseTools",
  "homepage": "https://example.com/plugins/wechat",
  "repository": "https://github.com/example/wechat-plugin",

  "logo": {
    "type": "preset",
    "key": "wechat",
    "tone": "green"
  },

  "auth_modes": ["cookie", "password", "qrcode"],
  "api_credentials_schema": {
    "enabled": true,
    "doc_url": "https://developers.weixin.qq.com/doc/offiaccount/Basic_Information/Get_access_token.html",
    "fields": [
      {
        "key": "appid",
        "label": "AppID",
        "type": "text",
        "required": true,
        "secret": false,
        "description": "公众号开发者 AppID",
        "obtain_url": "https://mp.weixin.qq.com/"
      },
      {
        "key": "appsecret",
        "label": "AppSecret",
        "type": "password",
        "required": true,
        "secret": true,
        "description": "公众号开发者 AppSecret",
        "obtain_url": "https://mp.weixin.qq.com/"
      }
    ]
  },
  "supports_multi_account": true,

  "supported_content_types": ["article", "image_text", "attachment"],
  "content_type_configs": {
    "article": {
      "label": "文章",
      "enabled": true,
      "default_publish_mode": "draft"
    }
  },
  "supported_asset_types": ["image", "cover", "file"],
  "publish_modes": ["draft", "direct_publish"],

  "runtime_requirements": {
    "python": ">=3.11",
    "browser": ["chromium"],
    "os": ["windows", "macos"]
  },

  "publishConfig": {
    "defaultContentType": "article",
    "standardFields": ["title", "cover", "digest"],
    "extendedFields": [
      {
        "key": "author",
        "label": "作者",
        "type": "text",
        "placeholder": "请输入作者名称",
        "description": "文章作者名称"
      }
    ],
    "fieldMapping": {
      "title": "title",
      "cover": "thumb_image",
      "digest": "digest"
    },
    "requiredFields": ["cover"],
    "hints": {
      "cover": "封面图片是必需的"
    }
  }
}
```

---

## 11. 当前平台实现说明

截至当前代码实现：

1. 平台加载校验真正强制要求的是：
   - `id`
   - `name`
   - `version`
   - `platform`
   - `entry`
   - `capabilities`

2. 平台当前已识别但非必填的字段：
   - `interface_version`
   - `min_platform_version`

3. 发布页当前实际消费的静态字段主要是：
   - `publishConfig.standardFields`
   - `publishConfig.extendedFields`

4. `fieldMapping`、`requiredFields`、`hints` 虽然适合纳入规范，但当前平台前端还没有完全透传和消费。

5. `logo`、`supported_content_types`、`auth_modes`、`api_credentials_schema` 等字段目前属于建议扩展字段，适合作为下一阶段规范和实现目标。

---

## 12. 相关文件

- [插件管理.md](G:\ObsidianReleaseTools\GitManage\ObsidianReleaseTools\doc\模块说明\插件管理.md)
- [plugins\README.md](G:\ObsidianReleaseTools\GitManage\ObsidianReleaseTools\plugins\README.md)
- [validator.py](G:\ObsidianReleaseTools\GitManage\ObsidianReleaseTools\src\main\plugin_manager\validator.py)
- [微信插件 manifest.json](G:\ObsidianReleaseTools\GitManage\ObsidianReleaseTools\plugins\plugin-mp.weixin.qq.com\manifest.json)
