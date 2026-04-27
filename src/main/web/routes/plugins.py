from __future__ import annotations

import hashlib
import json
import tempfile
import time
import zipfile
from copy import deepcopy
from pathlib import Path
from shutil import rmtree

from flask import Flask, request

from src.main.common.errors import ConflictError, NotFoundError, ValidationError
from src.main.web.routes.utils import api_error, api_success, get_json_payload, get_services

# Whitelist validation switch
# Set to True to enable MD5 whitelist validation (requires entries in plugin_whitelist table)
# Set to False to allow all plugin uploads (for testing/development)
PLUGIN_WHITELIST_ENABLED = False


def _build_plugin_management_page_data() -> dict:
    """Build plugin management page data compatible with V1 contract.

    Returns page data structure matching plugins V1 schema frozen at P4-L3.
    """
    services = get_services()
    snapshot = services.plugin_manager.snapshot()

    # Extract plugin list from snapshot
    plugins = snapshot.get("plugins", [])
    failures = snapshot.get("failures", [])
    runtime_state = snapshot.get("runtime_state", {})

    # Calculate summary stats
    running_count = runtime_state.get("enabled_plugins", 0)
    issue_count = len(failures)
    pending_update_count = 0  # TODO: Track updates when implemented

    # Build installed section cards
    installed_cards = []
    for plugin in plugins:
        plugin_id = plugin.get("plugin_id", "")
        status = plugin.get("status", "unknown")

        # Map internal status to UI status
        if status == "loaded":
            status_label = "运行中"
            status_tone = "green"
            status_dot_tone = "green"
            toggle_active = True
        elif status == "disabled":
            status_label = "已停用"
            status_tone = "muted"
            status_dot_tone = "gray"
            toggle_active = False
        else:
            status_label = "异常"
            status_tone = "red"
            status_dot_tone = "red"
            toggle_active = False

        # Map platform to icon
        platform = plugin.get("platform", "unknown")
        icon_map = {
            "mp.weixin.qq.com": "wechat",
            "zhihu": "zhihu",
            "juejin": "juejin",
            "csdn": "csdn",
        }
        icon = icon_map.get(platform, "plugin")

        # Map platform to icon tone
        icon_tone_map = {
            "wechat": "green",
            "zhihu": "blue",
            "juejin": "blue",
            "csdn": "red",
        }
        icon_tone = icon_tone_map.get(icon, "gray")

        card = {
            "id": plugin_id,
            "configRef": plugin_id,
            "name": plugin.get("name", plugin_id),
            "summary": f"{plugin.get('version', 'v1.0.0')} · {plugin.get('platform', 'unknown')}",
            "icon": icon,
            "iconTone": icon_tone,
            "statusLabel": status_label,
            "statusTone": status_tone,
            "statusDotTone": status_dot_tone,
            "statusPulse": status == "loaded",
            "toggleActive": toggle_active,
            "topMetaLabel": plugin.get("version", "v1.0.0"),
            "topMetaTone": "purple",
        }
        installed_cards.append(card)

    # Build plugin configs
    plugin_configs = {}
    for plugin in plugins:
        plugin_id = plugin.get("plugin_id", "")
        try:
            config_schema = services.plugin_manager.get_config_schema(plugin_id)
        except Exception:
            config_schema = {}

        # Find matching card for icon info
        matching_card = next((c for c in installed_cards if c.get("id") == plugin_id), None)
        icon = matching_card.get("icon", "plugin") if matching_card else "plugin"
        icon_tone = matching_card.get("iconTone", "gray") if matching_card else "gray"

        # Build plugin config structure
        plugin_configs[plugin_id] = {
            "title": plugin.get("name", plugin_id),
            "version": plugin.get("version", "v1.0.0"),
            "icon": icon,
            "iconTone": icon_tone,
            "fields": _build_config_fields(config_schema),
            "toggles": _build_config_toggles(config_schema),
            "advancedConfig": config_schema.get("advancedConfig", {}),
            "saveActionLabel": "保存配置",
            "dangerActionLabel": "卸载插件",
        }

    try:
        marketplace_data = services.plugin_manager.get_marketplace()
        marketplace_cards = [
            _build_marketplace_card(card)
            for card in marketplace_data.get("cards", [])
        ]
        pending_update_count = int(marketplace_data.get("summary", {}).get("updates", 0) or 0)
    except Exception:
        marketplace_cards = []

    return {
        "page": {
            "title": "插件管理",
            "subtitle": "安装、配置和管理发布插件",
            "installLocalLabel": "安装本地插件",
            "checkUpdateLabel": "检查更新",
            "emptyText": "未找到匹配的插件",
            "loadMoreLabel": "加载更多",
        },
        "summary": {
            "runningCount": running_count,
            "pendingUpdateCount": pending_update_count,
            "issueCount": issue_count,
        },
        "installedSection": {
            "title": "已安装插件",
            "issueLabelTemplate": "{count} 个问题",
            "cards": installed_cards,
        },
        "marketplaceSection": {
            "title": "插件市场",
            "searchPlaceholder": "搜索插件名称、标签...",
            "sortOptions": [
                {"value": "comprehensive", "label": "综合排序"},
                {"value": "updated", "label": "最近更新"},
                {"value": "downloads", "label": "下载量"},
                {"value": "rating", "label": "评分"},
            ],
            "categories": [
                {"value": "all", "label": "全部"},
                {"value": "publisher", "label": "发布平台"},
                {"value": "utility", "label": "实用工具"},
            ],
            "initialVisibleCount": 6,
            "cards": marketplace_cards,
        },
        "pluginConfigs": plugin_configs,
        "uploadModal": {
            "title": "上传本地插件",
            "dropzoneTitle": "拖拽插件文件到此处",
            "dropzoneHint": "支持 .zip 格式",
            "accept": ".zip",
            "maxSizeMb": 10,
            "gitInstallLabel": "或从 Git 仓库安装",
            "gitPlaceholder": "https://github.com/user/repo",
            "cloneLabel": "克隆",
            "cancelLabel": "取消",
        },
        "developerCallout": {
            "title": "开发你的插件",
            "description": "创建自定义插件扩展发布功能",
            "docLabel": "查看文档",
            "createLabel": "创建插件",
        },
        "messages": {
            "loadFailed": "插件管理数据加载失败，请稍后重试。",
            "refreshDone": "插件列表已刷新",
            "toggleOn": "插件已启用",
            "toggleOff": "插件已停用",
            "installDone": "插件安装成功",
            "uninstallConfirmTemplate": "确定要卸载「{name}」插件吗？",
            "uninstallDoneTemplate": "插件「{name}」已卸载",
            "saveConfigDone": "配置已保存",
            "cloneStarted": "开始从 Git 仓库克隆插件...",
            "documentationHint": "插件开发文档即将上线",
            "createHint": "插件创建向导即将开放",
            "uploadSelected": "已选择文件：",
        },
        "meta": {
            "frozenAt": "P4-L3",
            "schemaVersion": "1.0.0",
            "apiEndpoint": "/api/plugins/page-data",
            "api": {
                "list": "/api/plugins",
                "refresh": "/api/plugins/refresh",
                "enable": "/api/plugins/{plugin_id}/enable",
                "disable": "/api/plugins/{plugin_id}/disable",
                "install": "/api/plugins/install",
                "uninstall": "/api/plugins/uninstall",
            },
        },
    }


def _build_config_fields(config_schema: dict) -> list:
    """Build config fields from schema."""
    fields = []
    properties = config_schema.get("properties", {})

    for key, prop in properties.items():
        field_type = "text"
        if prop.get("type") == "string" and prop.get("format") == "password":
            field_type = "password"

        field = {
            "id": key,
            "label": prop.get("title", key),
            "value": prop.get("default", ""),
            "type": field_type,
            "readonly": prop.get("readOnly", False),
            "hint": prop.get("description", ""),
        }
        fields.append(field)

    return fields


def _build_config_toggles(config_schema: dict) -> list:
    """Build config toggles from schema."""
    toggles = []
    properties = config_schema.get("properties", {})

    for key, prop in properties.items():
        if prop.get("type") == "boolean":
            toggle = {
                "id": key,
                "label": prop.get("title", key),
                "description": prop.get("description", ""),
                "active": prop.get("default", False),
            }
            toggles.append(toggle)

    return toggles


def _build_marketplace_card(card: dict) -> dict:
    """Transform service marketplace cards into the plugin UI contract."""

    plugin_id = str(card.get("plugin_id") or "")
    platform = str(card.get("platform") or "")
    capability_text = " ".join(str(item) for item in card.get("capabilities") or [])
    category = "publisher" if platform or "publish" in capability_text else "utility"
    icon_map = {
        "mp.weixin.qq.com": "wechat",
        "zhihu": "zhihu",
        "juejin": "juejin",
        "csdn": "csdn",
    }
    icon = icon_map.get(platform, "document" if category == "publisher" else "developer")
    icon_tone = "green" if icon == "wechat" else ("blue" if category == "publisher" else "purple")
    badges = [
        {"label": "已安装", "tone": "green", "style": "outlined"},
        {"label": "本地", "tone": "cyan", "style": "soft"},
    ]
    if card.get("has_update"):
        badges.insert(0, {"label": "可更新", "tone": "yellow", "style": "outlined"})

    return {
        "id": plugin_id,
        "configRef": plugin_id,
        "name": card.get("display_name") or card.get("name") or plugin_id,
        "description": card.get("description") or "",
        "category": category,
        "icon": icon,
        "iconTone": icon_tone,
        "installed": bool(card.get("installed")),
        "updatedAt": card.get("updated_at") or card.get("checked_at") or "",
        "badges": badges,
        "stats": {
            "downloads": 0,
            "downloadsText": "本地",
            "rating": 5,
            "ratingText": "5.0",
            "versionText": f"v{card.get('latest_version') or card.get('version') or '0.0.0'}",
        },
    }


def register_plugin_routes(app: Flask) -> None:
    @app.get("/api/plugins")
    def api_list_plugins():
        services = get_services()
        return api_success(services.plugin_manager.snapshot())

    @app.post("/api/plugins/refresh")
    def api_refresh_plugins():
        services = get_services()
        return api_success(services.plugin_manager.refresh())

    @app.get("/api/plugins/<plugin_id>")
    def api_get_plugin(plugin_id: str):
        services = get_services()
        try:
            return api_success(services.plugin_manager.get_plugin_details(plugin_id))
        except Exception as exc:
            return api_error(str(exc), status_code=404, code="plugin_not_found")

    @app.get("/api/plugins/<plugin_id>/style-templates")
    def api_get_plugin_style_templates(plugin_id: str):
        services = get_services()
        try:
            return api_success(services.plugin_manager.get_style_templates(plugin_id))
        except Exception as exc:
            return api_error(str(exc), status_code=404, code="plugin_style_templates_not_found")

    @app.post("/api/plugins/<plugin_id>/enable")
    def api_enable_plugin(plugin_id: str):
        services = get_services()
        try:
            return api_success(services.plugin_manager.enable_plugin(plugin_id))
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="plugin_enable_failed")

    @app.post("/api/plugins/<plugin_id>/disable")
    def api_disable_plugin(plugin_id: str):
        services = get_services()
        try:
            return api_success(services.plugin_manager.disable_plugin(plugin_id))
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="plugin_disable_failed")

    @app.get("/api/mock/plugins/page-data")
    def api_plugins_page_data():
        """Get plugin management page data (V1 contract endpoint)."""
        return api_success(deepcopy(_build_plugin_management_page_data()))

    @app.get("/api/plugins/page-data")
    def api_plugins_page_data_real():
        """Get plugin management page data (real endpoint)."""
        return api_success(deepcopy(_build_plugin_management_page_data()))

    @app.get("/api/plugins/marketplace")
    def api_plugins_marketplace():
        """Get local marketplace cards from installed plugin metadata."""
        services = get_services()
        return api_success(services.plugin_manager.get_marketplace())

    @app.post("/api/plugins/install-from-marketplace")
    def api_plugins_install_from_marketplace():
        """Install a plugin from the local marketplace MVP."""
        services = get_services()
        payload = get_json_payload()
        plugin_id = payload.get("plugin_id") or payload.get("pluginId")
        if not plugin_id:
            return api_error("plugin_id is required", status_code=400, code="plugin_id_required")
        result = services.plugin_manager.install_from_marketplace(str(plugin_id))
        status_code = 404 if result.get("status") == "not_found" else 200
        if status_code == 404:
            return api_error(result.get("message", "Plugin not found"), status_code=404, code="plugin_not_found")
        return api_success(result)

    @app.post("/api/plugins/check-updates")
    def api_plugins_check_updates():
        """Check plugin updates against the local marketplace state."""
        services = get_services()
        payload = get_json_payload()
        plugin_id = payload.get("plugin_id") or payload.get("pluginId")
        return api_success(services.plugin_manager.check_updates(plugin_id=str(plugin_id) if plugin_id else None))

    @app.post("/api/plugins/<plugin_id>/update")
    def api_plugins_update(plugin_id: str):
        """Update a plugin from marketplace when a newer package exists."""
        services = get_services()
        return api_success(services.plugin_manager.update_plugin_from_marketplace(plugin_id))

    @app.post("/api/plugins/<plugin_id>/config")
    def api_plugins_save_config(plugin_id: str):
        """Save a plugin configuration through the plugin management API."""
        services = get_services()
        payload = get_json_payload()
        config_payload = payload.get("config") if isinstance(payload.get("config"), dict) else payload
        updated = services.config.update_plugin_config(plugin_id, config_payload)
        return api_success({"plugin_id": plugin_id, "config": updated})

    @app.get("/api/plugins/whitelist")
    def api_plugins_whitelist():
        """List plugin package whitelist entries."""
        services = get_services()
        return api_success({"items": services.plugin_manager.list_whitelist_entries()})

    @app.post("/api/plugins/whitelist")
    def api_plugins_whitelist_add():
        """Add a package MD5 hash to the plugin whitelist."""
        services = get_services()
        payload = get_json_payload()
        entry = services.plugin_manager.add_whitelist_entry(payload)
        return api_success({"entry": entry}, status_code=201)

    @app.delete("/api/plugins/whitelist/<md5_hash>")
    def api_plugins_whitelist_delete(md5_hash: str):
        """Remove a package MD5 hash from the plugin whitelist."""
        services = get_services()
        removed = services.plugin_manager.remove_whitelist_entry(md5_hash)
        if not removed:
            return api_error("Whitelist entry not found", status_code=404, code="whitelist_entry_not_found")
        return api_success({"removed": True, "md5Hash": md5_hash})

    @app.post("/api/mock/plugins/install")
    def api_plugins_install():
        """Install a plugin (placeholder for future implementation)."""
        payload = get_json_payload()
        plugin_id = payload.get("pluginId", "")
        return api_success(
            {
                "message": f"插件安装请求已接收: {plugin_id}",
                "pluginId": plugin_id,
            }
        )

    @app.post("/api/mock/plugins/uninstall")
    def api_plugins_uninstall():
        """Uninstall a plugin (placeholder for future implementation)."""
        payload = get_json_payload()
        plugin_id = payload.get("pluginId", "")
        return api_success(
            {
                "message": f"插件卸载请求已接收: {plugin_id}",
                "pluginId": plugin_id,
            }
        )

    # Real plugin action endpoints
    @app.post("/api/plugins/install")
    def api_plugins_install_real():
        """Install a plugin from uploaded zip file.

        Accepts multipart/form-data with 'file' field containing a .zip archive.
        The zip must contain a valid plugin with manifest.json and README.md.

        Query params:
            replace: If 'true', allow overwriting existing plugin

        Returns:
            On success: {ok: true, plugin_id, plugin_name, message}
            On conflict: {ok: true, status: 'conflict', plugin_id, plugin_name}
        """
        if "file" not in request.files:
            return api_error("No file uploaded", code="no_file", status_code=400)

        uploaded_file = request.files["file"]
        if not uploaded_file.filename:
            return api_error("No file selected", code="no_file_selected", status_code=400)

        filename = uploaded_file.filename.lower()
        if not filename.endswith(".zip"):
            return api_error("Only .zip files are supported", code="invalid_file_type", status_code=400)

        replace = request.form.get("replace", "").lower() == "true"
        print(f"[Plugin Install] replace={replace}, file={uploaded_file.filename}")

        # Save to temp file
        temp_dir = Path(tempfile.mkdtemp(prefix="plugin_upload_"))
        temp_zip = temp_dir / "upload.zip"

        try:
            uploaded_file.save(temp_zip)
            print(f"[Plugin Install] File saved to {temp_zip}, size={temp_zip.stat().st_size} bytes")

            # Compute MD5 hash of uploaded file
            md5_hash = _compute_file_md5(temp_zip)

            # Validate against whitelist if enabled
            if PLUGIN_WHITELIST_ENABLED:
                if not get_services().plugin_manager.is_plugin_package_hash_allowed(md5_hash):
                    return api_error(
                        f"插件包不在白名单中 (MD5: {md5_hash})",
                        code="whitelist_rejected",
                        status_code=403,
                    )

            # Validate zip structure and extract plugin metadata
            plugin_info = _validate_plugin_zip(temp_zip)
            plugin_id = plugin_info["plugin_id"]
            plugin_name = plugin_info["name"]
            print(f"[Plugin Install] plugin_id={plugin_id}, plugin_name={plugin_name}")

            services = get_services()
            plugins_root = Path(services.plugin_manager.plugins_root)
            target_dir = plugins_root / plugin_id
            print(f"[Plugin Install] target_dir={target_dir}, exists={target_dir.exists()}, replace={replace}")

            if target_dir.exists() and not replace:
                print(f"[Plugin Install] Returning conflict response")
                return api_success({
                    "status": "conflict",
                    "plugin_id": plugin_id,
                    "plugin_name": plugin_name,
                    "message": f"插件「{plugin_name}」已安装，是否覆盖？",
                })

            # Extract plugin to plugins directory
            plugins_root.mkdir(parents=True, exist_ok=True)

            # Remove existing plugin directory if it exists (for overwrite)
            if target_dir.exists():
                # First, unload the plugin from memory to release file locks on Windows
                try:
                    services = get_services()
                    services.plugin_manager.loader.unload_plugin(target_dir)
                    print(f"[Plugin Install] Plugin unloaded from memory")
                except Exception as unload_error:
                    print(f"[Plugin Install] Warning: Failed to unload plugin: {unload_error}")

                try:
                    print(f"[Plugin Install] Removing existing directory: {target_dir}")
                    rmtree(target_dir)
                    print(f"[Plugin Install] Directory removed successfully")
                    # Wait for Windows to fully release the directory
                    time.sleep(0.5)
                except PermissionError as perm_error:
                    # On Windows, files might still be locked. Try alternate approach.
                    print(f"[Plugin Install] Permission error: {perm_error}")
                    raise Exception(
                        f"无法删除插件目录，文件可能被占用。请重启服务后重试。\n错误: {perm_error}"
                    )
                except Exception as rm_error:
                    print(f"[Plugin Install] Error removing directory: {rm_error}")
                    raise

            # Create target directory with retry logic for Windows
            for retry in range(3):
                try:
                    target_dir.mkdir(parents=True, exist_ok=True)
                    print(f"[Plugin Install] Created target directory: {target_dir}")
                    break
                except PermissionError as e:
                    if retry < 2:
                        print(f"[Plugin Install] mkdir failed, retrying... ({retry + 1}/3)")
                        time.sleep(0.5)
                    else:
                        raise Exception(
                            f"无法创建插件目录。文件可能被占用。请稍后重试。\n错误: {e}"
                        )

            with zipfile.ZipFile(temp_zip, "r") as zf:
                namelist = zf.namelist()

                # Detect if all files share a common root directory prefix
                root_prefix = _detect_zip_root_prefix(namelist)

                if root_prefix:
                    # Zip has a root directory, strip it during extraction
                    for member in namelist:
                        # Skip the root directory itself
                        if member == root_prefix:
                            continue
                        if not member.startswith(root_prefix):
                            continue

                        # Get relative path after root prefix
                        relative_path = member[len(root_prefix):]
                        if not relative_path:
                            continue

                        target_path = target_dir / relative_path

                        if member.endswith("/"):
                            # It's a directory
                            target_path.mkdir(parents=True, exist_ok=True)
                        else:
                            # It's a file - use streaming to handle large files
                            target_path.parent.mkdir(parents=True, exist_ok=True)
                            with zf.open(member) as src, open(target_path, "wb") as dst:
                                # Stream in chunks to avoid memory issues with large files
                                while True:
                                    chunk = src.read(65536)  # 64KB chunks
                                    if not chunk:
                                        break
                                    dst.write(chunk)
                else:
                    # Flat zip (no common root), extract file by file with streaming
                    for member in namelist:
                        if member.endswith("/"):
                            # Directory
                            (target_dir / member).mkdir(parents=True, exist_ok=True)
                        else:
                            # File
                            target_path = target_dir / member
                            target_path.parent.mkdir(parents=True, exist_ok=True)
                            with zf.open(member) as src, open(target_path, "wb") as dst:
                                while True:
                                    chunk = src.read(65536)
                                    if not chunk:
                                        break
                                    dst.write(chunk)

            refreshed_snapshot = services.plugin_manager.refresh()
            print(f"[Plugin Install] Extraction complete, returning success")
            return api_success({
                "plugin_id": plugin_id,
                "plugin_name": plugin_name,
                "plugins_root": str(plugins_root),
                "snapshot": refreshed_snapshot,
                "message": f"插件「{plugin_name}」安装成功",
            })

        except zipfile.BadZipFile as e:
            print(f"[Plugin Install] BadZipFile error: {e}")
            return api_error("Invalid zip file", code="invalid_zip", status_code=400)
        except ValidationError as e:
            print(f"[Plugin Install] ValidationError: {e}")
            return api_error(str(e), code="validation_error", status_code=400)
        except Exception as e:
            print(f"[Plugin Install] Unexpected error: {e}")
            import traceback
            traceback.print_exc()
            return api_error(f"Installation failed: {e}", code="install_failed", status_code=500)
        finally:
            # Cleanup temp directory
            print(f"[Plugin Install] Cleaning up temp directory: {temp_dir}")
            try:
                rmtree(temp_dir)
            except Exception as cleanup_error:
                print(f"[Plugin Install] Cleanup error: {cleanup_error}")

    def _compute_file_md5(file_path: Path) -> str:
        """Compute MD5 hash of a file.

        Args:
            file_path: Path to the file

        Returns:
            Lowercase hex MD5 hash string
        """
        md5_hash = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                md5_hash.update(chunk)
        return md5_hash.hexdigest().lower()

    def _detect_zip_root_prefix(namelist: list[str]) -> str | None:
        """Detect if all files in zip share a common root directory prefix.

        Args:
            namelist: List of file paths in the zip

        Returns:
            The root prefix (e.g., "my-plugin/") if found, None otherwise
        """
        if not namelist:
            return None

        # Get all top-level entries
        top_levels = set()
        for name in namelist:
            # Normalize path separators
            normalized = name.replace("\\", "/")
            parts = normalized.split("/")
            if parts:
                top_levels.add(parts[0] + "/")

        # If there's exactly one top-level directory and all files are under it
        if len(top_levels) == 1:
            root = list(top_levels)[0]
            # Verify all entries start with this root
            for name in namelist:
                normalized = name.replace("\\", "/")
                if not normalized.startswith(root) and normalized != root.rstrip("/"):
                    return None
            return root

        return None

    def _validate_plugin_zip(zip_path: Path) -> dict:
        """Validate plugin zip and extract metadata from manifest.json.

        Returns:
            dict with plugin_id, name, version, platform

        Raises:
            ValidationError: If zip is missing required files or manifest is invalid
        """
        with zipfile.ZipFile(zip_path, "r") as zf:
            namelist = zf.namelist()

            # Find manifest.json (may be in root or subdirectory)
            manifest_path = None
            readme_path = None
            root_prefix = ""

            # Check if there's a single root directory
            first_part = namelist[0].split("/")[0] if namelist else ""
            has_root_dir = all(n.startswith(first_part + "/") or n == first_part + "/" for n in namelist)

            if has_root_dir:
                root_prefix = first_part + "/"
                manifest_candidate = root_prefix + "manifest.json"
                readme_candidate = root_prefix + "README.md"
            else:
                manifest_candidate = "manifest.json"
                readme_candidate = "README.md"

            # Find manifest
            for name in namelist:
                normalized = name
                if has_root_dir and name.startswith(root_prefix):
                    normalized = name[len(root_prefix):]

                if normalized == "manifest.json":
                    manifest_path = name
                elif normalized.upper() == "README.MD":
                    readme_path = name

            if not manifest_path:
                raise ValidationError(
                    "Plugin zip must contain manifest.json",
                    details={"required": "manifest.json"},
                )

            if not readme_path:
                raise ValidationError(
                    "Plugin zip must contain README.md",
                    details={"required": "README.md"},
                )

            # Parse manifest
            import json
            with zf.open(manifest_path) as f:
                try:
                    manifest = json.load(f)
                except json.JSONDecodeError as e:
                    raise ValidationError(f"Invalid manifest.json: {e}")

            # Validate required fields
            plugin_id = manifest.get("id", "")
            if not plugin_id:
                raise ValidationError("manifest.json must contain 'id' field")

            if not plugin_id.startswith("plugin-"):
                raise ValidationError(
                    "Plugin id must start with 'plugin-'",
                    details={"plugin_id": plugin_id},
                )

            return {
                "plugin_id": plugin_id,
                "name": manifest.get("name", plugin_id),
                "version": manifest.get("version", "0.0.0"),
                "platform": manifest.get("platform", "unknown"),
            }

    @app.post("/api/plugins/uninstall")
    def api_plugins_uninstall_real():
        """Uninstall a plugin (real endpoint)."""
        payload = get_json_payload()
        services = get_services()
        requested_plugin_id = payload.get("plugin_id") or payload.get("pluginId")
        if not requested_plugin_id:
            return api_error("plugin_id is required", status_code=400, code="plugin_id_required")
        try:
            removed_path = services.plugin_manager.uninstall_plugin(str(requested_plugin_id))
            return api_success({
                "message": "插件已卸载",
                "pluginId": requested_plugin_id,
                "removedPath": str(removed_path),
                "snapshot": services.plugin_manager.snapshot(),
            })
        except NotFoundError:
            return api_success({
                "message": "插件不存在或已卸载",
                "pluginId": requested_plugin_id,
                "status": "not_found",
                "snapshot": services.plugin_manager.snapshot(),
            })
        except Exception as exc:
            return api_error(str(exc), status_code=400, code="plugin_uninstall_failed")
