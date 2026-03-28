# TODO 优先级清单

本文档按“对模板可用性影响”从高到低排列待实现能力。

## P0

- `src/plugin.py`
  - `upload_asset()`
  - `get_task()`
  - `resolve_challenge()`
  说明：这是模板统一协议的核心接口，宿主系统要接多平台，必须先有这三个入口。

- `src/publish/direct.py`
  - `publish_direct()`
  说明：没有正式发布链路，模板只能算“草稿模板”，还不算完整发布模板。

- `src/publish/automation.py`
  - `publish_by_automation()`
  说明：很多平台没有完整 OpenAPI，只能依赖自动化，这个能力决定模板能否覆盖更广的平台。

- `src/publish/preview.py`
  - 完整预发布检查
  说明：发布前长度、封面、摘要、作者等约束不检查，会导致后续各平台重复踩坑。

## P1

- `src/article/query.py`
  - `list_articles()`
  - `get_article()`
- `src/article/analytics.py`
  - `get_article_analytics()`
- `src/article/delete.py`
  - `delete_article()`
- `src/article/update.py`
  - `update_article()`
  说明：文章管理是模板复用后的高频能力，排在正式发布能力之后。

- `src/api/dispatcher.py`
  - 通用 OpenAPI 路由分发
- `src/api/reset.py`
  - `reset_api_quota()`
  说明：API 能力越完整，模板在“有 OpenAPI 的平台”上复用成本越低。

## P2

- `src/login/cookie_login.py`
  - `login_by_cookie()`
- `src/login/password_login.py`
  - `login_by_password()`
  说明：当前二维码登录已能用，但模板要覆盖更多平台，仍需要补全其他认证方式。

- `src/storage/cookie_store.py`
  - Cookie 解析、过期校验、导入导出
  说明：这是多账号与登录态复用的基础设施。

## P3

- `src/comments/service.py`
  说明：评论管理是平台扩展能力，放在基础发布能力之后。

- `src/review/service.py`
  说明：审核流只有部分平台需要。

- `src/observability/metrics.py`
- `src/observability/logger.py`
  说明：观测能力重要，但不阻塞模板的基础发布能力。

- `src/extensions/feature_x.py`
  说明：平台特性应最后补，避免过早污染模板主干。
