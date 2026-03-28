from pathlib import Path


PLUGIN_ROOT = Path(__file__).resolve().parents[2]
SRC_DIR = PLUGIN_ROOT / "src"
CONFIG_DIR = PLUGIN_ROOT / "config"
RES_DIR = PLUGIN_ROOT / "res"
TMP_DIR = RES_DIR / "tmp"
REPO_ROOT = Path(__file__).resolve().parents[4]

DEFAULT_CONFIG_FILE = CONFIG_DIR / "default.json"
DEFAULT_ENV_FILE = CONFIG_DIR / ".env"
ENV_TEMPLATE_FILE = CONFIG_DIR / ".env.example"

MARKTRANS_ROOT = PLUGIN_ROOT / "lib" / "marktrans"
MARKTRANS_STATIC_DIR = MARKTRANS_ROOT / "res" / "static"
MARKTRANS_TEMPLATE_DIR = MARKTRANS_ROOT / "res" / "templates"
MARKTRANS_DATABASE_FILE = MARKTRANS_ROOT / "database.py"
MARKTRANS_PARSER_FILE = MARKTRANS_ROOT / "src" / "main" / "markdown_ast_parser" / "markdown_ast_parser.py"
MARKTRANS_TRANSLATOR_FILE = MARKTRANS_ROOT / "src" / "main" / "ast_html_translator" / "ast_html_translator.py"
MARKTRANS_DB_FILE = MARKTRANS_ROOT / "res" / "database.db"

WECHAT_LOGIN_URL = "https://mp.weixin.qq.com/"
WECHAT_API_BASE = "https://api.weixin.qq.com/cgi-bin"

PORTABLE_BROWSER_CANDIDATES = (
    REPO_ROOT / "lib" / "GoogleChromePortable@142.0.7444.135" / "GoogleChromePortable.exe",
    PLUGIN_ROOT / "lib" / "GoogleChromePortable@142.0.7444.135" / "GoogleChromePortable.exe",
)

QR_SELECTORS = (
    "css:img.login__type__container__scan__qrcode",
    "css:img[src*='scanloginqrcode']",
)

SUCCESS_TITLE_SELECTORS = (
    "css:h2.login__type__container__scan__info__title",
    "text:扫码成功",
)

SUCCESS_ICON_SELECTORS = (
    "css:.login__type__container__scan_mask .weui-desktop-icon__success",
    "css:.login__type__container__scan_mask svg",
)

RESCAN_SELECTORS = (
    "text:重新扫码",
    "css:.login__type__container__scan__info a",
)

LOGIN_SUCCESS_URL_KEYWORDS = (
    "cgi-bin/home",
    "cgi-bin/frame",
)
