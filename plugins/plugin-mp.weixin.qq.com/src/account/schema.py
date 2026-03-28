from __future__ import annotations


def get_wechat_account_schema() -> dict[str, object]:
    """返回微信公众号账号上下文字段定义。"""
    return {
        "title": "WeChat Account Context",
        "required": ["account_id"],
        "properties": {
            "account_id": {"type": "string", "description": "宿主平台分配的账号唯一标识"},
            "display_name": {"type": "string", "description": "账号显示名称"},
            "appid": {"type": "string", "description": "微信公众号 AppID"},
            "appsecret": {"type": "string", "description": "微信公众号 AppSecret"},
            "cookie": {"type": "string", "description": "登录后的 Cookie 字符串"},
            "username": {"type": "string", "description": "账号用户名"},
            "password": {"type": "string", "description": "账号密码"},
            "author": {"type": "string", "description": "默认作者名称"},
            "thumb_image": {"type": "string", "description": "默认封面图路径"},
            "attachment_directory_path": {"type": "string", "description": "默认附件目录"},
        },
    }
