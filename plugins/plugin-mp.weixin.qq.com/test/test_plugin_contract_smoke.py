"""
插件契约冒烟测试

验证最小可验证链路：
1. manifest 可加载
2. entry 可调用
3. 能力声明可读
4. 至少一个平台能力可通过宿主契约触达
"""
import json
import sys
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from plugin import get_plugin


REQUIRED_PLUGIN_METHODS = [
    "get_manifest",
    "get_capabilities",
    "get_config_schema",
    "get_account_schema",
    "get_style_templates",
    "validate_config",
    "validate_account_context",
    "activate_account",
    "get_active_account",
    "get_session_state",
    "login",
    "start_qrcode_login",
    "poll_qrcode_login",
    "refresh_qrcode_login",
    "cancel_qrcode_login",
    "transform_content",
    "get_publish_schema",
    "validate_publish_payload",
    "create_draft",
    "publish",
    "upload_asset",
    "get_task",
    "resolve_challenge",
    "poll_messages",
    "ack_messages",
    "invoke_action_callback",
]

STANDARD_ENVELOPE_KEYS = {"ok", "code", "message", "result", "task", "challenge", "errors", "meta"}


class TestPluginContractSmoke:
    """插件契约冒烟测试套件"""

    @staticmethod
    def _check_manifest_loadable() -> dict:
        """验证 manifest.json 可被正确加载和解析"""
        manifest_path = Path(__file__).resolve().parents[1] / "manifest.json"

        try:
            with open(manifest_path, "r", encoding="utf-8") as f:
                manifest_data = json.load(f)

            required_fields = ["id", "name", "version", "platform", "entry", "capabilities"]
            missing_fields = [f for f in required_fields if f not in manifest_data]

            if missing_fields:
                return {
                    "ok": False,
                    "test": "manifest_loadable",
                    "error": f"Missing required fields: {missing_fields}",
                    "manifest": manifest_data
                }

            return {
                "ok": True,
                "test": "manifest_loadable",
                "manifest": manifest_data
            }
        except Exception as e:
            return {
                "ok": False,
                "test": "manifest_loadable",
                "error": str(e)
            }

    @staticmethod
    def test_manifest_loadable() -> None:
        result = TestPluginContractSmoke._check_manifest_loadable()
        assert result["ok"], result

    @staticmethod
    def _check_entry_callable() -> dict:
        """验证插件入口可被调用"""
        try:
            plugin = get_plugin()

            if plugin is None:
                return {
                    "ok": False,
                    "test": "entry_callable",
                    "error": "get_plugin() returned None"
                }

            return {
                "ok": True,
                "test": "entry_callable",
                "plugin_id": plugin.metadata.plugin_id,
                "platform": plugin.metadata.platform
            }
        except Exception as e:
            return {
                "ok": False,
                "test": "entry_callable",
                "error": str(e)
            }

    @staticmethod
    def test_entry_callable() -> None:
        result = TestPluginContractSmoke._check_entry_callable()
        assert result["ok"], result

    @staticmethod
    def _check_capabilities_readable() -> dict:
        """验证能力声明可读"""
        try:
            plugin = get_plugin()
            capabilities = plugin.get_capabilities()

            if not isinstance(capabilities, dict):
                return {
                    "ok": False,
                    "test": "capabilities_readable",
                    "error": f"get_capabilities() should return dict, got {type(capabilities)}"
                }

            required_capability_groups = [
                "auth_modes",
                "content_inputs",
                "publish_modes",
                "web_console"
            ]

            missing_groups = [g for g in required_capability_groups if g not in capabilities]

            if missing_groups:
                return {
                    "ok": False,
                    "test": "capabilities_readable",
                    "error": f"Missing capability groups: {missing_groups}",
                    "capabilities": capabilities
                }

            return {
                "ok": True,
                "test": "capabilities_readable",
                "capabilities": capabilities
            }
        except Exception as e:
            return {
                "ok": False,
                "test": "capabilities_readable",
                "error": str(e)
            }

    @staticmethod
    def test_capabilities_readable() -> None:
        result = TestPluginContractSmoke._check_capabilities_readable()
        assert result["ok"], result

    @staticmethod
    def _check_platform_capability_reachable() -> dict:
        """验证至少一个平台能力可通过宿主契约触达"""
        try:
            plugin = get_plugin()

            # 测试链：通过宿主契约调用插件接口
            test_cases = []

            # 测试 1: get_manifest 接口
            try:
                manifest = plugin.get_manifest()
                if manifest.get("id") == plugin.metadata.plugin_id:
                    test_cases.append({
                        "capability": "get_manifest",
                        "ok": True,
                        "result": manifest
                    })
                else:
                    test_cases.append({
                        "capability": "get_manifest",
                        "ok": False,
                        "error": "manifest id mismatch"
                    })
            except Exception as e:
                test_cases.append({
                    "capability": "get_manifest",
                    "ok": False,
                    "error": str(e)
                })

            # 测试 2: get_capabilities 接口
            try:
                capabilities = plugin.get_capabilities()
                if isinstance(capabilities, dict) and len(capabilities) > 0:
                    test_cases.append({
                        "capability": "get_capabilities",
                        "ok": True,
                        "result": f"found {len(capabilities)} capability groups"
                    })
                else:
                    test_cases.append({
                        "capability": "get_capabilities",
                        "ok": False,
                        "error": "empty or invalid capabilities"
                    })
            except Exception as e:
                test_cases.append({
                    "capability": "get_capabilities",
                    "ok": False,
                    "error": str(e)
                })

            # 测试 3: get_config_schema 接口
            try:
                config_schema = plugin.get_config_schema()
                if isinstance(config_schema, dict) and "properties" in config_schema:
                    test_cases.append({
                        "capability": "get_config_schema",
                        "ok": True,
                        "result": f"found {len(config_schema.get('properties', {}))} config properties"
                    })
                else:
                    test_cases.append({
                        "capability": "get_config_schema",
                        "ok": False,
                        "error": "invalid config schema"
                    })
            except Exception as e:
                test_cases.append({
                    "capability": "get_config_schema",
                    "ok": False,
                    "error": str(e)
                })

            # 测试 4: get_account_schema 接口
            try:
                account_schema = plugin.get_account_schema()
                if isinstance(account_schema, dict):
                    test_cases.append({
                        "capability": "get_account_schema",
                        "ok": True,
                        "result": f"schema type: {account_schema.get('type', 'unknown')}"
                    })
                else:
                    test_cases.append({
                        "capability": "get_account_schema",
                        "ok": False,
                        "error": "invalid account schema"
                    })
            except Exception as e:
                test_cases.append({
                    "capability": "get_account_schema",
                    "ok": False,
                    "error": str(e)
                })

            # 统计测试结果
            passed = sum(1 for t in test_cases if t.get("ok"))
            total = len(test_cases)

            return {
                "ok": passed > 0,
                "test": "platform_capability_reachable",
                "passed": passed,
                "total": total,
                "test_cases": test_cases
            }
        except Exception as e:
            return {
                "ok": False,
                "test": "platform_capability_reachable",
                "error": str(e)
            }

    @staticmethod
    def test_platform_capability_reachable() -> None:
        result = TestPluginContractSmoke._check_platform_capability_reachable()
        assert result["ok"], result

    @staticmethod
    def test_required_plugin_methods_are_callable() -> None:
        plugin = get_plugin()
        missing = [name for name in REQUIRED_PLUGIN_METHODS if not callable(getattr(plugin, name, None))]

        assert missing == []

    @staticmethod
    def test_publish_validation_returns_standard_envelope() -> None:
        plugin = get_plugin()
        response = plugin.validate_publish_payload(
            {
                "title": "Contract Smoke",
                "article_markdown": "# Contract Smoke",
                "thumb_image": "cover.png",
            }
        )

        assert STANDARD_ENVELOPE_KEYS.issubset(response.keys())
        assert response["ok"] is True
        assert response["code"] == "WECHAT_PUBLISH_PAYLOAD_VALID"
        assert isinstance(response["result"], dict)

    @staticmethod
    def test_qrcode_login_contract_is_declared() -> None:
        plugin = get_plugin()
        capabilities = plugin.get_capabilities()
        qrcode_login = capabilities.get("qrcode_login") or {}
        response = plugin.cancel_qrcode_login({"task_id": "contract-missing"})

        assert qrcode_login.get("start") is True
        assert qrcode_login.get("poll") is True
        assert qrcode_login.get("refresh") is True
        assert qrcode_login.get("cancel") is True
        assert STANDARD_ENVELOPE_KEYS.issubset(response.keys())
        assert response["ok"] is True
        assert response["task"]["status"] == "cancelled"


def run_smoke_tests() -> dict:
    """运行所有冒烟测试并返回汇总结果"""
    smoke = TestPluginContractSmoke()

    tests = [
        smoke._check_manifest_loadable(),
        smoke._check_entry_callable(),
        smoke._check_capabilities_readable(),
        smoke._check_platform_capability_reachable(),
    ]

    passed = sum(1 for t in tests if t.get("ok"))
    total = len(tests)

    return {
        "overall_ok": passed == total,
        "passed": passed,
        "total": total,
        "tests": tests
    }


if __name__ == "__main__":
    import pprint

    print("=" * 60)
    print("插件契约冒烟测试")
    print("=" * 60)

    result = run_smoke_tests()

    print(f"\n总体结果: {'[PASS]' if result['overall_ok'] else '[FAIL]'} ({result['passed']}/{result['total']})")
    print("\n详细结果:")
    pprint.pprint(result, width=100)

    # 返回非零退出码表示测试失败
    sys.exit(0 if result["overall_ok"] else 1)
