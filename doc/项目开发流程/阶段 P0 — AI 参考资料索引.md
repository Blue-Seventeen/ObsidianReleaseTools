# 阶段 P0 — AI 参考资料索引

## 目的

这份索引文档给所有协同开发 AI 使用。

目标只有一个：

- 让 AI 在开始改代码前，先知道这个项目有哪些“必须读的文档”和“必须看的示例实现”

---

## 一、全局必读资料

所有 AI 在开始任何阶段前，至少要先看下面这些文件：

1. [README.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/README.md)
2. [doc/platform_implementation/README.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/README.md)
3. [doc/platform_implementation/contracts.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/contracts.md)
4. [doc/platform_implementation/workstreams.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/workstreams.md)
5. [doc/前台界面参考/前端界面模块拆分 — 模块接口文档/最终数据存储方案.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/前台界面参考/前端界面模块拆分%20—%20模块接口文档/最终数据存储方案.md)
6. [doc/项目开发流程/README.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/README.md)
7. [doc/项目开发流程/01-阶段总览.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/01-阶段总览.md)
8. [doc/项目开发流程/02-并行工作流矩阵.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/02-并行工作流矩阵.md)
9. **[doc/项目开发流程/阶段 P0 — 基线冻结与协同边界规则.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/阶段%20P0%20—%20基线冻结与协同边界规则.md)** ← P0-L1 产出，所有 AI 必读
10. [doc/项目开发流程/阶段 P0 — 平台侧与插件侧交互规则.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/阶段%20P0%20—%20平台侧与插件侧交互规则.md)
11. [doc/项目开发流程/阶段 P0 — 插件开发与接入规则.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/阶段%20P0%20—%20插件开发与接入规则.md)
12. [doc/项目开发流程/阶段 P0 — 插件目录与平台对接规范.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/项目开发流程/阶段%20P0%20—%20插件目录与平台对接规范.md)

---

## 二、平台侧核心资料

如果你主要在平台侧工作，重点再看这些：

1. [src/main/services.py](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/src/main/services.py)
2. [src/main/config/](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/src/main/config)
3. [src/main/accounts/](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/src/main/accounts)
4. [src/main/articles/](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/src/main/articles)
5. [src/main/plugin_manager/](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/src/main/plugin_manager)
6. [src/main/publish/](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/src/main/publish)
7. [src/main/web/](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/src/main/web)

---

## 三、插件侧核心资料

如果你主要在插件侧或平台-插件交互边界工作，重点再看这些：

1. [plugins/README.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/plugins/README.md)
2. [plugins/plugin-mp.weixin.qq.com/README.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/plugins/plugin-mp.weixin.qq.com/README.md)
3. [plugins/plugin-mp.weixin.qq.com/manifest.json](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/plugins/plugin-mp.weixin.qq.com/manifest.json)
4. [src/main/plugin_manager/contracts.py](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/src/main/plugin_manager/contracts.py)
5. [src/main/plugin_manager/validator.py](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/src/main/plugin_manager/validator.py)

---

## 四、前端模板资料

如果你主要负责页面 API 或前端替换，重点再看这些目录：

1. [doc/前台界面参考/前端界面模块拆分/templates/](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/前台界面参考/前端界面模块拆分/templates)
2. [doc/前台界面参考/前端界面模块拆分/static/js/](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/前台界面参考/前端界面模块拆分/static/js)
3. [doc/前台界面参考/前端界面模块拆分/static/css/](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/前台界面参考/前端界面模块拆分/static/css)
4. [doc/前台界面参考/前端界面模块拆分/tmp-backed/](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/前台界面参考/前端界面模块拆分/tmp-backed)
5. [doc/前台界面参考/前端界面模块拆分 — 模块接口文档/界面回馈.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/前台界面参考/前端界面模块拆分%20—%20模块接口文档/界面回馈.md)

---

## 五、按主题补充阅读

### 配置 / 账号 / 系统设置

- [doc/platform_implementation/ws04-config-accounts.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/ws04-config-accounts.md)

### 插件管理

- [doc/platform_implementation/ws02-plugin-manager.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/ws02-plugin-manager.md)

### 文章身份 / 资源仓库

- [doc/platform_implementation/ws03-article-identity.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/ws03-article-identity.md)

### 发布 / 消息 / 挑战流

- [doc/platform_implementation/ws05-publish-messages.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/ws05-publish-messages.md)

### Web 集成

- [doc/platform_implementation/ws06-web-integration.md](G:/ObsidianReleaseTools/GitManage/ObsidianReleaseTools/doc/platform_implementation/ws06-web-integration.md)

---

## 六、阅读顺序建议

建议所有 AI 按下面顺序读：

1. 全局必读资料
2. 平台侧与插件侧交互规则
3. 插件开发与接入规则
4. 自己负责领域的专项资料
5. 自己负责页面对应的模板和 mock backend
