"""Shared shell smoke tests.

These tests verify the basic functionality of the shared shell infrastructure,
including template loading, script loading, and page adapter mechanics.

Target: Verify that pages can stably connect to the shared shell without
duplicating request layer and mounting logic.
"""

import pytest
import re
import json
from pathlib import Path


class TestShellTemplateSmoke:
    """Smoke tests for shared shell templates."""

    def test_shell_html_exists(self):
        """Test that shell.html template exists."""
        shell_path = Path("src/main/web/templates/shell.html")
        assert shell_path.exists(), "shell.html template must exist at src/main/web/templates/shell.html"

    def test_shell_html_structure(self):
        """Test that shell.html has required DOM elements."""
        shell_path = Path("src/main/web/templates/shell.html")
        content = shell_path.read_text(encoding="utf-8")

        # Required root elements
        required_ids = [
            "toast-layer",
            "modal-root",
            "drawer-root",
            "command-root",
            "context-title",
            "context-content",
            "page-actions",
            "shell-running-count",
            "shell-message-count",
            "page-title",
            "page-subtitle",
        ]

        for element_id in required_ids:
            pattern = rf'id=["\']?{re.escape(element_id)}["\']?'
            assert re.search(pattern, content), f"shell.html must contain element with id '{element_id}'"

    def test_shell_html_script_loading_order(self):
        """Test that shell.html loads shared scripts in correct order."""
        shell_path = Path("src/main/web/templates/shell.html")
        content = shell_path.read_text(encoding="utf-8")

        # Scripts must be loaded in this specific order
        # Match Flask url_for syntax: {{ url_for('static', filename='...') }}
        required_scripts = [
            ("shared/utils.js", "utils.js"),
            ("shared/page-adapter.js", "page-adapter.js"),
            ("shared/shell-ui.js", "shell-ui.js"),
            ("shared/app-helpers.js", "app-helpers.js"),
            ("pages/renderers.js", "renderers.js"),
            ("app.js", "app.js"),
        ]

        script_positions = {}
        for full_path, short_name in required_scripts:
            # Match Flask url_for pattern or direct src
            pattern = rf"(filename=['\"]{re.escape(full_path)}['\"]|src=['\"][^'\"]*{re.escape(short_name)})"
            match = re.search(pattern, content)
            assert match, f"shell.html must load {full_path}"
            script_positions[full_path] = match.start()

        # Verify order
        scripts_list = [item[0] for item in required_scripts]
        for i in range(len(scripts_list) - 1):
            assert script_positions[scripts_list[i]] < script_positions[scripts_list[i + 1]], \
                f"{scripts_list[i]} must be loaded before {scripts_list[i + 1]}"

    def test_shell_html_sidebar_include(self):
        """Test that shell.html includes sidebar component."""
        shell_path = Path("src/main/web/templates/shell.html")
        content = shell_path.read_text(encoding="utf-8")

        assert '{% include "sidebar.html" %}' in content or \
               '{{% include "sidebar.html" %}}' in content or \
               'sidebar.html' in content, \
               "shell.html must include sidebar.html component"

    def test_sidebar_html_exists(self):
        """Test that sidebar.html component exists."""
        sidebar_path = Path("src/main/web/templates/sidebar.html")
        assert sidebar_path.exists(), "sidebar.html must exist at src/main/web/templates/sidebar.html"

    def test_sidebar_html_structure(self):
        """Test that sidebar.html has required navigation elements."""
        sidebar_path = Path("src/main/web/templates/sidebar.html")
        content = sidebar_path.read_text(encoding="utf-8")

        # Should have nav-rail and navigation areas
        assert 'nav-rail' in content, "sidebar.html must have nav-rail element"
        assert 'primary_nav_items' in content or 'nav-rail-list' in content, \
            "sidebar.html must render primary navigation items"
        assert 'utility_nav_items' in content or 'nav-rail-footer' in content, \
            "sidebar.html must render utility navigation items"


class TestSharedScriptSmoke:
    """Smoke tests for shared JavaScript modules."""

    def test_shared_utils_js_exists(self):
        """Test that shared/utils.js exists and exports SharedUtils."""
        utils_path = Path("src/main/web/static/shared/utils.js")
        assert utils_path.exists(), "shared/utils.js must exist"

        content = utils_path.read_text(encoding="utf-8")

        # Must export SharedUtils
        assert "global.SharedUtils" in content or "window.SharedUtils" in content, \
            "utils.js must export SharedUtils to global/window"

        # Must log loading
        assert "[SharedUtils]" in content, "utils.js must log loading message"

    def test_shared_utils_exports(self):
        """Test that utils.js exports required functions."""
        utils_path = Path("src/main/web/static/shared/utils.js")
        content = utils_path.read_text(encoding="utf-8")

        required_exports = [
            "escapeHtml",
            "escapeAttr",
            "formatNumber",
            "formatPercent",
            "formatRelativeTime",
            "pill",
            "renderTable",
            "renderSummaryStrip",
            "parseJsonSafe",
        ]

        for export in required_exports:
            assert export in content, f"utils.js must export {export}"

    def test_page_adapter_js_exists(self):
        """Test that shared/page-adapter.js exists and exports PageAdapter."""
        adapter_path = Path("src/main/web/static/shared/page-adapter.js")
        assert adapter_path.exists(), "shared/page-adapter.js must exist"

        content = adapter_path.read_text(encoding="utf-8")

        # Must export PageAdapter
        assert "global.PageAdapter" in content or "window.PageAdapter" in content, \
            "page-adapter.js must export PageAdapter to global/window"

        # Must log loading
        assert "[PageAdapter]" in content, "page-adapter.js must log loading message"

    def test_page_adapter_exports(self):
        """Test that page-adapter.js exports required functions."""
        adapter_path = Path("src/main/web/static/shared/page-adapter.js")
        content = adapter_path.read_text(encoding="utf-8")

        required_exports = [
            "registerPage",
            "loadPage",
            "refreshCurrentPage",
            "getPageContent",
            "normalizeApiResponse",
            "fetchPageData",
        ]

        for export in required_exports:
            assert export in content, f"page-adapter.js must export {export}"

    def test_page_adapter_response_normalization(self):
        """Test that page-adapter.js handles both response formats."""
        adapter_path = Path("src/main/web/static/shared/page-adapter.js")
        content = adapter_path.read_text(encoding="utf-8")

        # Must handle both direct pageData and wrapped responses
        assert "payload.page" in content or 'payload["page"]' in content, \
            "page-adapter.js must handle direct pageData response"
        assert "payload.ok" in content or 'payload["ok"]' in content, \
            "page-adapter.js must handle wrapped {ok, data} response"

    def test_shell_ui_js_exists(self):
        """Test that shared/shell-ui.js exists and exports ShellUI."""
        shell_ui_path = Path("src/main/web/static/shared/shell-ui.js")
        assert shell_ui_path.exists(), "shared/shell-ui.js must exist"

        content = shell_ui_path.read_text(encoding="utf-8")

        # Must export ShellUI
        assert "global.ShellUI" in content or "window.ShellUI" in content, \
            "shell-ui.js must export ShellUI to global/window"

        # Must log loading
        assert "[ShellUI]" in content, "shell-ui.js must log loading message"

    def test_shell_ui_exports(self):
        """Test that shell-ui.js exports required functions."""
        shell_ui_path = Path("src/main/web/static/shared/shell-ui.js")
        content = shell_ui_path.read_text(encoding="utf-8")

        required_exports = [
            "showToast",
            "openModal",
            "closeModal",
            "openDrawer",
            "closeDrawer",
            "registerCommands",
            "openCommandPalette",
            "setContext",
            "clearContext",
            "updateShellStatus",
            "bindEvents",
        ]

        for export in required_exports:
            assert export in content, f"shell-ui.js must export {export}"

    def test_app_helpers_js_exists(self):
        """Test that shared/app-helpers.js exists and exports AppHelpers."""
        helpers_path = Path("src/main/web/static/shared/app-helpers.js")
        assert helpers_path.exists(), "shared/app-helpers.js must exist"

        content = helpers_path.read_text(encoding="utf-8")

        # Must export AppHelpers
        assert "global.AppHelpers" in content or "window.AppHelpers" in content, \
            "app-helpers.js must export AppHelpers to global/window"

        # Must log loading
        assert "[AppHelpers]" in content, "app-helpers.js must log loading message"

    def test_app_helpers_exports(self):
        """Test that app-helpers.js exports required functions."""
        helpers_path = Path("src/main/web/static/shared/app-helpers.js")
        content = helpers_path.read_text(encoding="utf-8")

        required_exports = ["api", "setActions"]

        for export in required_exports:
            assert export in content, f"app-helpers.js must export {export}"

    def test_pages_renderers_js_exists(self):
        """Test that pages/renderers.js exists and exports PageRenderers."""
        renderers_path = Path("src/main/web/static/pages/renderers.js")
        assert renderers_path.exists(), "pages/renderers.js must exist"

        content = renderers_path.read_text(encoding="utf-8")

        # Must export PageRenderers
        assert "global.PageRenderers" in content or "window.PageRenderers" in content, \
            "renderers.js must export PageRenderers to global/window"

        # Must log loading
        assert "[PageRenderers]" in content, "renderers.js must log loading message"


class TestWorkspaceTemplateSmoke:
    """Smoke tests for workspace page templates."""

    def test_workspace_templates_exist(self):
        """Test that all workspace templates exist."""
        workspace_dir = Path("src/main/web/templates/workspace")
        assert workspace_dir.exists(), "workspace templates directory must exist"

        required_templates = [
            "_base.html",
            "overview.html",
            "plugins.html",
            "accounts.html",
            "articles.html",
            "publish.html",
            "messages.html",
            "analytics.html",
            "settings.html",
        ]

        for template in required_templates:
            template_path = workspace_dir / template
            assert template_path.exists(), f"workspace/{template} must exist"

    def test_workspace_templates_extend_shell(self):
        """Test that workspace templates extend shell.html."""
        workspace_dir = Path("src/main/web/templates/workspace")

        for template_path in workspace_dir.glob("*.html"):
            if template_path.name == "_base.html":
                continue

            content = template_path.read_text(encoding="utf-8")

            # Must extend shell.html or use shared structure
            assert 'extends "shell.html"' in content or \
                   'extends "shell.html"' in content.replace("'", '"') or \
                   'data-page-adapter' in content, \
                   f"{template_path.name} must extend shell.html or use shared structure"

    def test_workspace_templates_have_mount_point(self):
        """Test that workspace templates have page adapter mount point."""
        workspace_dir = Path("src/main/web/templates/workspace")

        for template_path in workspace_dir.glob("*.html"):
            if template_path.name == "_base.html":
                continue

            content = template_path.read_text(encoding="utf-8")

            # Must have data-page-adapter attribute
            assert 'data-page-adapter' in content, \
                f"{template_path.name} must have data-page-adapter attribute"

            # Must have loading, error, content states
            assert 'data-page-loading' in content, \
                f"{template_path.name} must have data-page-loading element"
            assert 'data-page-error' in content, \
                f"{template_path.name} must have data-page-error element"
            assert 'data-page-content' in content, \
                f"{template_path.name} must have data-page-content element"

    def test_base_template_structure(self):
        """Test that _base.html has correct structure."""
        base_path = Path("src/main/web/templates/workspace/_base.html")
        content = base_path.read_text(encoding="utf-8")

        # Must have page adapter container
        assert 'data-page-adapter' in content, "_base.html must have data-page-adapter"

        # Must have all three states
        assert 'data-page-loading' in content, "_base.html must have loading state"
        assert 'data-page-error' in content, "_base.html must have error state"
        assert 'data-page-content' in content, "_base.html must have content state"


class TestAppEntrySmoke:
    """Smoke tests for app.js entry point."""

    def test_app_js_exists(self):
        """Test that app.js exists."""
        app_path = Path("src/main/web/static/app.js")
        assert app_path.exists(), "app.js must exist at src/main/web/static/app.js"

    def test_app_js_waits_for_shared(self):
        """Test that app.js waits for shared scripts to load."""
        app_path = Path("src/main/web/static/app.js")
        content = app_path.read_text(encoding="utf-8")

        # Must wait for shared scripts
        assert "waitForShared" in content or "SharedUtils" in content, \
            "app.js must wait for shared scripts to load"

        # Must check for required shared modules
        required_modules = [
            "SharedUtils",
            "PageAdapter",
            "ShellUI",
            "AppHelpers",
            "PageRenderers",
        ]

        for module in required_modules:
            assert module in content, f"app.js must check for {module} availability"

    def test_app_js_registers_pages(self):
        """Test that app.js registers pages with PageAdapter."""
        app_path = Path("src/main/web/static/app.js")
        content = app_path.read_text(encoding="utf-8")

        # Must call PageAdapter.registerPage
        assert "PageAdapter.registerPage" in content or "registerPage" in content, \
            "app.js must register pages with PageAdapter"

        # Must register core pages
        required_pages = [
            "overview",
            "plugins",
            "accounts",
            "articles",
            "publish",
            "messages",
            "analytics",
            "settings",
        ]

        for page in required_pages:
            assert page in content, f"app.js must register '{page}' page"

    def test_app_js_loads_current_page(self):
        """Test that app.js loads current page on init."""
        app_path = Path("src/main/web/static/app.js")
        content = app_path.read_text(encoding="utf-8")

        # Must load page
        assert "loadPage" in content, "app.js must call PageAdapter.loadPage"

        # Must read page key from body data attribute
        assert 'data-page' in content or "dataset.page" in content, \
            "app.js must read page key from body[data-page]"

    def test_app_js_registers_commands(self):
        """Test that app.js registers commands with ShellUI."""
        app_path = Path("src/main/web/static/app.js")
        content = app_path.read_text(encoding="utf-8")

        # Must register commands
        assert "ShellUI.registerCommands" in content or "registerCommands" in content, \
            "app.js must register commands with ShellUI"


class TestContractSmoke:
    """Smoke tests for shared shell contract documentation."""

    def test_shared_readme_exists(self):
        """Test that shared/README.md exists."""
        readme_path = Path("src/main/web/static/shared/README.md")
        assert readme_path.exists(), "shared/README.md must exist"

    def test_shared_contract_exists(self):
        """Test that shared/CONTRACT.md exists."""
        contract_path = Path("src/main/web/static/shared/CONTRACT.md")
        assert contract_path.exists(), "shared/CONTRACT.md must exist"

        content = contract_path.read_text(encoding="utf-8")

        # Must document key interfaces
        required_sections = [
            "PageAdapter",
            "SharedUtils",
            "ShellUI",
            "AppHelpers",
        ]

        for section in required_sections:
            assert section in content, f"CONTRACT.md must document {section}"

    def test_shared_smoke_test_guide_exists(self):
        """Test that shared/SMOKE_TEST.md exists."""
        smoke_path = Path("src/main/web/static/shared/SMOKE_TEST.md")
        assert smoke_path.exists(), "shared/SMOKE_TEST.md must exist"

    def test_shared_migration_guide_exists(self):
        """Test that shared/MIGRATION.md exists."""
        migration_path = Path("src/main/web/static/shared/MIGRATION.md")
        assert migration_path.exists(), "shared/MIGRATION.md must exist"


class TestRouteRegistrationSmoke:
    """Smoke tests for route registration integration."""

    def test_console_route_has_workspace_renderer(self):
        """Test that console.py has _render_workspace function."""
        console_path = Path("src/main/web/routes/console.py")
        assert console_path.exists(), "console.py must exist"

        content = console_path.read_text(encoding="utf-8")

        # Must have _render_workspace function
        assert "_render_workspace" in content, \
            "console.py must have _render_workspace function"

        # Must use render_template with workspace template
        assert 'render_template' in content and 'workspace' in content, \
            "console.py must render workspace templates"

    def test_console_route_registers_page_routes(self):
        """Test that console.py registers page routes."""
        console_path = Path("src/main/web/routes/console.py")
        content = console_path.read_text(encoding="utf-8")

        # Must register core page routes
        required_routes = [
            "@app.get",
            '"/"',
            '"/overview"',
            '"/plugins"',
            '"/accounts"',
            '"/articles"',
            '"/publish"',
            '"/messages"',
            '"/analytics"',
            '"/settings"',
        ]

        for route in required_routes:
            assert route in content, f"console.py must register route {route}"


class TestPageAdapterIntegrationSmoke:
    """Integration smoke tests for page adapter system."""

    def test_renderers_use_page_adapter(self):
        """Test that renderers.js uses PageAdapter methods."""
        renderers_path = Path("src/main/web/static/pages/renderers.js")
        content = renderers_path.read_text(encoding="utf-8")

        # Must use PageAdapter.getPageContent
        assert "PageAdapter.getPageContent" in content, \
            "renderers.js must use PageAdapter.getPageContent"

        # Must use SharedUtils
        assert "SharedUtils" in content, \
            "renderers.js must use SharedUtils"

        # Must use AppHelpers
        assert "AppHelpers" in content, \
            "renderers.js must use AppHelpers"

    def test_renderers_export_required_pages(self):
        """Test that renderers.js exports all required page renderers."""
        renderers_path = Path("src/main/web/static/pages/renderers.js")
        content = renderers_path.read_text(encoding="utf-8")

        required_renderers = [
            "renderOverview",
            "renderPlugins",
            "renderAccounts",
            "renderArticles",
            "renderPublish",
            "renderMessages",
            "renderAnalytics",
            "renderSettings",
        ]

        for renderer in required_renderers:
            assert renderer in content, f"renderers.js must export {renderer}"

        # Must export PageRenderers object
        assert "PageRenderers" in content, "renderers.js must export PageRenderers"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
