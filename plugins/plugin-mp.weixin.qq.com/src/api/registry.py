from __future__ import annotations


WECHAT_OPENAPI_REGISTRY: list[dict[str, str]] = [
    {
        "name": "获取 access_token",
        "category": "auth",
        "cgi_path": "/cgi-bin/token",
        "method": "GET",
        "doc_url": "https://developers.weixin.qq.com/doc/offiaccount/Basic_Information/Get_access_token.html",
    },
    {
        "name": "查询 API 配额",
        "category": "quota",
        "cgi_path": "/cgi-bin/openapi/quota/get",
        "method": "POST",
        "doc_url": "https://developers.weixin.qq.com/doc/offiaccount/openApi/clear_quota.html",
    },
    {
        "name": "新增草稿",
        "category": "draft",
        "cgi_path": "/cgi-bin/draft/add",
        "method": "POST",
        "doc_url": "https://developers.weixin.qq.com/doc/offiaccount/Draft_Box/Add_draft.html",
    },
]
