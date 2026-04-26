"""
发布配置测试插件

用于测试平台发布配置渲染功能的示例插件。
"""

from flask import Blueprint, jsonify, request

# 创建蓝图
bp = Blueprint("test_publish", __name__, url_prefix="/api/plugins/plugin-test-publish")


@bp.route("/publish/options", methods=["GET"])
def get_publish_options():
    """获取动态选项"""
    field = request.args.get("field")

    if field == "category":
        options = [
            {"value": "tech", "label": "技术"},
            {"value": "life", "label": "生活"},
            {"value": "study", "label": "学习"},
            {"value": "work", "label": "职场"},
            {"value": "other", "label": "其他"}
        ]
    elif field == "activities":
        options = [
            {"value": "activity_001", "label": "2024 年度创作者挑战赛"},
            {"value": "activity_002", "label": "技术征文活动"},
            {"value": "activity_003", "label": "新人扶持计划"},
            {"value": "activity_004", "label": "优质内容激励"}
        ]
    else:
        options = []

    return jsonify({
        "ok": True,
        "data": {
            "options": options
        }
    })


@bp.route("/publish", methods=["POST"])
def publish():
    """执行发布"""
    data = request.get_json()

    # 模拟发布
    return jsonify({
        "ok": True,
        "data": {
            "success": True,
            "platform_article_id": "test_article_001",
            "platform_url": "https://test.example.com/article/test_article_001"
        }
    })


def register_routes(app):
    """注册插件路由"""
    app.register_blueprint(bp)


# 插件元数据
PLUGIN_INFO = {
    "id": "plugin-test-publish",
    "name": "发布配置测试插件",
    "version": "1.0.0",
    "platform": "test.example.com",
    "description": "用于测试平台发布配置渲染的示例插件",
    "capabilities": ["publish_draft", "publish_one_click"]
}
