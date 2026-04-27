from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from browser.chromium import create_browser, resolve_browser_path, resolve_browser_profile_path
from common.config import WechatPluginSettings, load_settings
from common.constants import LOGIN_SUCCESS_URL_KEYWORDS


HOME_URL = "https://mp.weixin.qq.com/cgi-bin/home?t=home/index&lang=zh_CN"
DRAFT_LIST_URL = "https://mp.weixin.qq.com/cgi-bin/appmsg?begin=0&count=10&type=77&action=list_card&lang=zh_CN"
NEW_DRAFT_URL = "https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit_v2&action=edit&isNew=1&type=10"


class BrowserLoginRequired(RuntimeError):
    """Raised when browser automation needs a logged-in WeChat backend."""


class BrowserDraftPublisher:
    """Best-effort WeChat backend draft creator using a persistent browser profile."""

    def __init__(
        self,
        settings: WechatPluginSettings | None = None,
        *,
        browser_factory: Any = create_browser,
        browser_provider: Any | None = None,
        plugin_id: str = "plugin-mp.weixin.qq.com",
    ) -> None:
        self.settings = settings or load_settings()
        self.browser_factory = browser_factory
        self.browser_provider = browser_provider
        self.plugin_id = str(plugin_id or "plugin-mp.weixin.qq.com").strip() or "plugin-mp.weixin.qq.com"

    def create_draft(self, payload: dict[str, Any]) -> dict[str, Any]:
        account_id = str(payload.get("account_id") or "default").strip() or "default"
        profile_path = str(payload.get("browser_profile_path") or "").strip() or resolve_browser_profile_path(
            self.settings,
            account_id,
        )
        Path(profile_path).mkdir(parents=True, exist_ok=True)

        browser, owns_browser = self._create_browser(account_id=account_id, profile_path=profile_path, incognito=False)
        close_on_success = owns_browser and bool(payload.get("close_browser_on_success", True))
        try:
            tab = self._latest_tab(browser)
            self._inject_cookie_if_available(tab, str(payload.get("cookie") or "").strip())

            if not self._ensure_logged_in(tab):
                raise BrowserLoginRequired("WeChat backend login is required before browser draft automation can continue.")

            title = self._resolve_title(payload)
            digest = str(payload.get("digest") or "").strip()
            article_html = str(payload.get("article_html") or payload.get("html") or "").strip()
            thumb_image = str(payload.get("thumb_image") or payload.get("cover") or "").strip()

            self._open_new_draft_editor(tab)
            self._fill_text_field(tab, title, self._title_selectors())
            author = str(payload.get("author") or self.settings.author or "").strip()
            if author:
                self._fill_text_field(tab, author, self._author_selectors(), required=False)
            if digest:
                self._fill_text_field(tab, digest, self._digest_selectors(), required=False)
            if article_html:
                self._fill_editor_content(tab, article_html)
            if thumb_image:
                self._upload_cover_if_possible(tab, thumb_image)
            self._click_save_draft(tab)

            matched = self.find_draft_by_title(title, tab=tab)
            if not matched:
                raise RuntimeError("Browser automation saved the draft, but it could not be found in the WeChat draft list.")

            result = self._build_result(matched, title, profile_path, payload)
            if close_on_success:
                self._close_browser(browser)
            return result
        except BrowserLoginRequired:
            raise
        except Exception:
            raise

    def open_login_page(self, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        account_id = str(payload.get("account_id") or "default").strip() or "default"
        profile_path = str(payload.get("browser_profile_path") or "").strip() or resolve_browser_profile_path(
            self.settings,
            account_id,
        )
        Path(profile_path).mkdir(parents=True, exist_ok=True)
        browser, _ = self._create_browser(account_id=account_id, profile_path=profile_path, incognito=False)
        tab = self._latest_tab(browser)
        tab.get(self.settings.login_url)
        return {
            "opened": True,
            "login_url": self.settings.login_url,
            "browser_profile_path": profile_path,
            "current_url": str(getattr(tab, "url", "") or ""),
        }

    def open_backend_url(self, url: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        payload = payload or {}
        account_id = str(payload.get("account_id") or "default").strip() or "default"
        profile_path = str(payload.get("browser_profile_path") or "").strip() or resolve_browser_profile_path(
            self.settings,
            account_id,
        )
        Path(profile_path).mkdir(parents=True, exist_ok=True)
        browser, _ = self._create_browser(account_id=account_id, profile_path=profile_path, incognito=False)
        tab = self._latest_tab(browser)
        tab.get(url)
        return {
            "opened": True,
            "target_url": url,
            "browser_profile_path": profile_path,
            "current_url": str(getattr(tab, "url", "") or ""),
        }

    def find_draft_by_title(self, title: str, *, tab: Any | None = None) -> dict[str, Any] | None:
        owns_browser = tab is None
        browser = None
        if tab is None:
            browser, owns_browser = self._create_browser(
                account_id="default",
                profile_path=resolve_browser_profile_path(self.settings),
                incognito=False,
            )
            tab = self._latest_tab(browser)
        try:
            tab.get(self._with_backend_token(DRAFT_LIST_URL, tab))
            time.sleep(1)
            items = self._read_draft_items(tab)
            normalized_title = str(title or "").strip()
            for item in items:
                candidate_title = str(item.get("title") or "").strip()
                if candidate_title == normalized_title:
                    return item
            for item in items:
                multi_items = item.get("multi_item") or item.get("multiItem") or []
                if isinstance(multi_items, list):
                    for nested in multi_items:
                        if str((nested or {}).get("title") or "").strip() == normalized_title:
                            merged = dict(item)
                            merged["matched_item"] = nested
                            return merged
            return None
        finally:
            if owns_browser and browser is not None:
                self._close_browser(browser)

    def _latest_tab(self, browser: Any) -> Any:
        tab = getattr(browser, "latest_tab", None)
        if tab is not None:
            return tab
        new_tab = getattr(browser, "new_tab", None)
        if callable(new_tab):
            return new_tab()
        raise RuntimeError("Browser instance does not expose a usable tab.")

    def _create_browser(self, *, account_id: str, profile_path: str, incognito: bool) -> tuple[Any, bool]:
        if self.browser_provider is not None:
            session = self.browser_provider.get_session(
                plugin_id=self.plugin_id,
                account_id=account_id,
                profile_path=profile_path,
                browser_path=resolve_browser_path(self.settings),
                headless=bool(self.settings.headless),
                incognito=incognito,
            )
            return session.get_browser(), False
        return (
            self.browser_factory(
                self.settings,
                incognito=incognito,
                user_data_path=profile_path,
            ),
            True,
        )

    def _ensure_logged_in(self, tab: Any) -> bool:
        tab.get(self._with_backend_token(HOME_URL, tab))
        time.sleep(1)
        if self._has_login_timeout(tab):
            return False
        current_url = str(getattr(tab, "url", "") or "")
        if self._extract_backend_token(tab) and any(keyword in current_url for keyword in LOGIN_SUCCESS_URL_KEYWORDS):
            return True
        snapshot = self._safe_run_js(
            tab,
            "return JSON.stringify({href: location.href, hasWxData: !!(window.wx && window.wx.cgiData)});",
        )
        if isinstance(snapshot, str) and "cgi-bin/home" in snapshot and "hasWxData\":true" in snapshot:
            return True
        return False

    def _open_new_draft_editor(self, tab: Any) -> None:
        tab.get(self._with_backend_token(NEW_DRAFT_URL, tab))
        time.sleep(2)

    def _with_backend_token(self, url: str, tab: Any) -> str:
        if "token=" in url:
            return url
        token = self._extract_backend_token(tab)
        if not token:
            return url
        separator = "&" if "?" in url else "?"
        return f"{url}{separator}token={token}"

    def _extract_backend_token(self, tab: Any) -> str:
        token = self._safe_run_js(
            tab,
            """
            const fromUrl = new URL(location.href).searchParams.get('token');
            if (fromUrl) return String(fromUrl);
            const data = window.wx && window.wx.cgiData ? window.wx.cgiData : {};
            return String(data.token || data.t || '');
            """,
        )
        return str(token or "").strip()

    def _has_login_timeout(self, tab: Any) -> bool:
        return bool(
            self._safe_run_js(
                tab,
                """
                const text = document.body && document.body.innerText ? document.body.innerText : '';
                return text.includes('\\u767b\\u5f55\\u8d85\\u65f6') || text.includes('\\u8bf7\\u91cd\\u65b0\\u767b\\u5f55');
                """,
            )
        )

    def _fill_text_field(self, tab: Any, value: str, selectors: list[str], *, required: bool = True) -> bool:
        script = """
        const value = __VALUE__;
        const selectors = __SELECTORS__;
        for (const selector of selectors) {
          const el = document.querySelector(selector);
          if (!el) continue;
          el.focus();
          el.value = value;
          el.textContent = value;
          el.dispatchEvent(new Event('input', {bubbles: true}));
          el.dispatchEvent(new Event('change', {bubbles: true}));
          return true;
        }
        return false;
        """
        script = script.replace("__VALUE__", json.dumps(value)).replace("__SELECTORS__", json.dumps(selectors))
        ok = bool(self._safe_run_js(tab, script))
        if required and not ok:
            raise RuntimeError(f"Could not locate WeChat editor field for value {value!r}.")
        return ok

    def _fill_editor_content(self, tab: Any, article_html: str) -> bool:
        script = """
        const html = __HTML__;
        const editorIds = ['js_editor', 'ueditor_0', 'editor'];
        if (window.UE && typeof window.UE.getEditor === 'function') {
          for (const id of editorIds) {
            try {
              const editor = window.UE.getEditor(id);
              if (editor && typeof editor.setContent === 'function') {
                editor.setContent(html);
                return true;
              }
            } catch (e) {}
          }
        }
        const iframes = Array.from(document.querySelectorAll('iframe'));
        for (const iframe of iframes) {
          try {
            const doc = iframe.contentDocument || iframe.contentWindow.document;
            if (doc && doc.body && (iframe.id.includes('ueditor') || doc.body.isContentEditable)) {
              doc.body.innerHTML = html;
              doc.body.dispatchEvent(new Event('input', {bubbles: true}));
              return true;
            }
          } catch (e) {}
        }
        const editable = document.querySelector('[contenteditable="true"], .ProseMirror, .ql-editor');
        if (editable) {
          editable.focus();
          const selection = window.getSelection();
          const range = document.createRange();
          range.selectNodeContents(editable);
          range.collapse(false);
          selection.removeAllRanges();
          selection.addRange(range);
          try {
            document.execCommand('insertHTML', false, html);
          } catch (e) {
            editable.innerHTML = html;
          }
          editable.dispatchEvent(new InputEvent('input', {bubbles: true, inputType: 'insertHTML'}));
          return true;
        }
        const textarea = document.querySelector('textarea[name="content"], textarea.js_content');
        if (textarea) {
          textarea.value = html;
          textarea.dispatchEvent(new Event('input', {bubbles: true}));
          return true;
        }
        return false;
        """
        script = script.replace("__HTML__", json.dumps(article_html))
        ok = bool(self._safe_run_js(tab, script))
        if not ok:
            raise RuntimeError("Could not locate WeChat rich text editor content area.")
        return ok

    def _upload_cover_if_possible(self, tab: Any, thumb_image: str) -> bool:
        if self._has_cover_preview(tab):
            return True

        image_path = Path(thumb_image)
        if thumb_image and not image_path.exists():
            raise FileNotFoundError(f"Cover image does not exist: {thumb_image}")

        cover_button = self._safe_ele(tab, "css:.select-cover__btn.js_cover_btn_area", timeout=1)
        if cover_button:
            cover_button.click()
            time.sleep(0.5)

        image_dialog = self._safe_ele(tab, "css:#js_cover_null .js_imagedialog", timeout=1) or self._safe_ele(
            tab,
            "css:.js_imagedialog",
            timeout=1,
        )
        if image_dialog:
            image_dialog.click()
            time.sleep(2)
            item = self._safe_ele(tab, "css:#js_image_dialog_list_wrp .weui-desktop-img-picker__item", timeout=5)
            if item:
                item.click()
                time.sleep(0.5)
                self._click_visible_primary_button(tab)
                time.sleep(2)
                self._click_visible_primary_button(tab)
                time.sleep(2)
                return self._has_cover_preview(tab)

        for selector in ("css:input[type=file][accept*=image]", "css:input[type=file]"):
            element = self._safe_ele(tab, selector, timeout=0.5)
            if not element:
                continue
            try:
                element.input(str(image_path.resolve()))
                time.sleep(3)
                if self._has_cover_preview(tab):
                    return True
            except Exception:
                continue
        return False

    def _click_save_draft(self, tab: Any) -> bool:
        clicked_submit = self._safe_run_js(
            tab,
            """
            const submit = document.querySelector('#js_submit button') || document.querySelector('#js_submit');
            if (submit && (submit.offsetWidth || submit.offsetHeight || submit.getClientRects().length)) {
              submit.click();
              return true;
            }
            return false;
            """,
        )
        if clicked_submit:
            time.sleep(5)
            return True

        safe_script = """
        const labels = [
          '\\u4fdd\\u5b58\\u4e3a\\u8349\\u7a3f',
          '\\u4fdd\\u5b58\\u8349\\u7a3f',
          '\\u4fdd\\u5b58',
          'Save'
        ];
        const blocked = [
          '\\u53d1\\u8868',
          '\\u53d1\\u5e03',
          '\\u7fa4\\u53d1',
          'Publish'
        ];
        const nodes = Array.from(document.querySelectorAll('button, a, span, div'));
        for (const node of nodes) {
          const text = (node.innerText || node.textContent || '').trim();
          if (!text) continue;
          if (blocked.some(label => text.includes(label))) continue;
          if (labels.some(label => text.includes(label))) {
            node.click();
            return true;
          }
        }
        return false;
        """
        ok = bool(self._safe_run_js(tab, safe_script))
        if not ok:
            for selector in ("css:.js_save", "css:[data-action='save']"):
                element = self._safe_ele(tab, selector, timeout=0.5)
                if element:
                    element.click()
                    ok = True
                    break
        if not ok:
            raise RuntimeError("Could not locate the WeChat draft save button.")
        time.sleep(3)
        return True
        script = """
        const labels = ['保存为草稿', '保存草稿', '保存'];
        const nodes = Array.from(document.querySelectorAll('button, a, span, div'));
        for (const node of nodes) {
          const text = (node.innerText || node.textContent || '').trim();
          if (!text) continue;
          if (labels.some(label => text.includes(label))) {
            node.click();
            return true;
          }
        }
        return false;
        """
        ok = bool(self._safe_run_js(tab, script))
        if not ok:
            for selector in ("text:保存为草稿", "text:保存草稿", "text:保存", "css:.js_submit", "css:.js_save"):
                element = self._safe_ele(tab, selector, timeout=0.5)
                if element:
                    element.click()
                    ok = True
                    break
        if not ok:
            raise RuntimeError("Could not locate the WeChat draft save button.")
        time.sleep(3)
        return True

    def _read_draft_items(self, tab: Any) -> list[dict[str, Any]]:
        raw = self._safe_run_js(
            tab,
            """
            const data = (window.wx && window.wx.cgiData) ? (window.wx.cgiData.item || []) : [];
            return JSON.stringify(data);
            """,
        )
        if isinstance(raw, str):
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                data = []
        else:
            data = raw
        if not isinstance(data, list):
            return []
        return [dict(item) for item in data if isinstance(item, dict)]

    def _build_result(
        self,
        item: dict[str, Any],
        title: str,
        profile_path: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        app_id = str(item.get("app_id") or item.get("appmsgid") or item.get("appmsg_id") or "").strip()
        file_id = str(item.get("file_id") or "").strip()
        draft_id = app_id or file_id or f"browser-{abs(hash(title))}"
        edit_url = f"https://mp.weixin.qq.com/cgi-bin/appmsg?t=media/appmsg_edit&action=edit&type=10&appmsgid={app_id}" if app_id else ""
        return {
            "draft_id": draft_id,
            "draft_media_id": draft_id,
            "title": title,
            "article_path": str(payload.get("article_path") or "").strip(),
            "backend_app_id": app_id,
            "backend_file_id": file_id,
            "backend_edit_url": edit_url,
            "browser_profile_path": profile_path,
            "publish_method": "browser",
            "backend_raw": item,
        }

    def _inject_cookie_if_available(self, tab: Any, cookie: str) -> None:
        if not cookie:
            return
        pairs = []
        for part in cookie.split(";"):
            if "=" not in part:
                continue
            name, value = part.split("=", 1)
            name = name.strip()
            value = value.strip()
            if name and value:
                pairs.append((name, value))
        for name, value in pairs:
            try:
                tab.run_cdp(
                    "Network.setCookie",
                    name=name,
                    value=value,
                    url="https://mp.weixin.qq.com/",
                    domain=".qq.com",
                    path="/",
                )
            except Exception:
                continue

    def _resolve_title(self, payload: dict[str, Any]) -> str:
        title = str(payload.get("title") or "").strip()
        if title:
            return title
        article_path = str(payload.get("article_path") or "").strip()
        if article_path:
            return Path(article_path).stem
        return f"WeChat Draft {int(time.time())}"

    def _safe_ele(self, tab: Any, selector: str, *, timeout: float = 0.5) -> Any | None:
        try:
            return tab.ele(selector, timeout=timeout)
        except Exception:
            return None

    def _safe_run_js(self, tab: Any, script: str, *args: Any) -> Any:
        try:
            return tab.run_js(script, *args)
        except Exception:
            return None

    def _has_cover_preview(self, tab: Any) -> bool:
        return bool(
            self._safe_run_js(
                tab,
                """
                const preview = document.querySelector('.js_cover_preview_new');
                return !!(preview && (preview.offsetWidth || preview.offsetHeight || preview.getClientRects().length));
                """,
            )
        )

    def _click_visible_primary_button(self, tab: Any) -> bool:
        return bool(
            self._safe_run_js(
                tab,
                """
                const blocked = ['\\u4fdd\\u5b58', '\\u53d1\\u8868', '\\u53d1\\u5e03', '\\u9884\\u89c8'];
                const buttons = Array.from(document.querySelectorAll('button, a, span'))
                  .filter(node => node.offsetWidth || node.offsetHeight || node.getClientRects().length)
                  .filter(node => String(node.className || '').includes('primary'));
                for (const button of buttons) {
                  const text = (button.innerText || button.textContent || '').trim();
                  if (blocked.some(label => text.includes(label))) continue;
                  button.click();
                  return true;
                }
                return false;
                """,
            )
        )

    def _close_browser(self, browser: Any) -> None:
        for method_name in ("quit", "close"):
            method = getattr(browser, method_name, None)
            if callable(method):
                try:
                    method()
                except Exception:
                    pass
                return

    def _title_selectors(self) -> list[str]:
        return [
            "input[name='title']",
            "textarea[name='title']",
            "input.js_title",
            "textarea.js_title",
            ".js_title",
            "#title",
        ]

    def _digest_selectors(self) -> list[str]:
        return [
            "textarea[name='digest']",
            "input[name='digest']",
            "textarea.js_digest",
            "input.js_digest",
            ".js_digest",
            "#digest",
        ]

    def _author_selectors(self) -> list[str]:
        return [
            "input[name='author']",
            "textarea[name='author']",
            "[name='author']",
            "input.js_author",
            "textarea.js_author",
            ".js_author_input",
            ".js_author",
            "#author",
            "input[placeholder*='作者']",
            "textarea[placeholder*='作者']",
            "[contenteditable='true'][placeholder*='作者']",
            "[aria-label*='作者']",
        ]


__all__ = ["BrowserDraftPublisher", "BrowserLoginRequired"]
