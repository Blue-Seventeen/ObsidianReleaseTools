import sys
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from plugin import get_plugin


def test_get_plugin_returns_wechat_plugin() -> None:
    plugin = get_plugin()

    assert plugin.metadata.plugin_id == "plugin-mp.weixin.qq.com"
    assert plugin.metadata.platform == "mp.weixin.qq.com"
