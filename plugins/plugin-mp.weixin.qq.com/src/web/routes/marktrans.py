from __future__ import annotations

from flask import Flask

from marktrans.web import register_marktrans_routes


def register_marktrans_console_routes(app: Flask) -> None:
    """注册 MarkTrans 工作台路由。"""
    register_marktrans_routes(app)
