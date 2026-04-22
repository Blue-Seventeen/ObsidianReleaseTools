"""Filesystem scanning and dynamic plugin loading for the platform side."""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import sys
import uuid
from pathlib import Path
from typing import Any
from zipfile import BadZipFile, ZipFile

from src.main.common.enums import PluginStatus
from src.main.common.errors import ConflictError, PlatformError, PluginLoadError
from src.main.common.models import PluginRecord
from src.main.infra.fs import FileSystemService

from src.main.plugin_manager.contracts import (
    LoadedPluginBundle,
    PluginCandidate,
    PluginLoadFailure,
    PluginRegistration,
    PluginSource,
    PLUGIN_SOURCE_DIRECTORY,
    PLUGIN_SOURCE_ZIP,
)
from src.main.plugin_manager.validator import validate_manifest, validate_plugin_instance


class PluginLoader:
    """Scan plugin roots, resolve sources, and load plugin entry objects."""

    def __init__(
        self,
        plugins_root: str | Path = "plugins",
        cache_root: str | Path = "res/cache/plugin_manager",
        *,
        fs: FileSystemService | None = None,
    ) -> None:
        self.plugins_root = Path(plugins_root)
        self.cache_root = Path(cache_root)
        self.fs = fs or FileSystemService()

    def scan_candidates(self) -> list[PluginCandidate]:
        """Return directory and archive candidates under the plugins root."""

        if not self.plugins_root.exists():
            return []

        candidates: list[PluginCandidate] = []
        for child in sorted(self.plugins_root.iterdir(), key=lambda item: item.name.lower()):
            if child.is_dir() and child.name.startswith("plugin-"):
                candidates.append(
                    PluginCandidate(
                        source_type=PLUGIN_SOURCE_DIRECTORY,
                        source_path=child,
                    )
                )
                continue

            if child.is_file() and child.suffix.lower() == ".zip" and child.stem.startswith("plugin-"):
                candidates.append(
                    PluginCandidate(
                        source_type=PLUGIN_SOURCE_ZIP,
                        source_path=child,
                    )
                )

        return sorted(candidates, key=lambda candidate: (candidate.priority, candidate.source_path.name.lower()))

    def load_all(self) -> tuple[list[LoadedPluginBundle], list[PluginLoadFailure]]:
        """Load every discovered plugin and collect per-source failures."""

        loaded_by_plugin_id: dict[str, LoadedPluginBundle] = {}
        failures: list[PluginLoadFailure] = []

        for candidate in self.scan_candidates():
            try:
                bundle = self.load_candidate(candidate)
            except PlatformError as error:
                failures.append(self._build_failure(candidate, error))
                continue
            except Exception as exc:
                failures.append(
                    self._build_failure(
                        candidate,
                        PluginLoadError(
                            "Plugin loading failed with an unexpected error.",
                            details={"error": repr(exc)},
                        ),
                    )
                )
                continue

            plugin_id = bundle.registration.manifest.plugin_id
            existing = loaded_by_plugin_id.get(plugin_id)
            if existing is not None:
                kept, rejected = self._resolve_duplicate(existing, bundle)
                loaded_by_plugin_id[plugin_id] = kept
                failures.append(
                    PluginLoadFailure(
                        source_type=rejected.registration.source.source_type,
                        source_path=rejected.registration.source.source_path,
                        error_code="conflict",
                        message=f"Duplicate plugin_id '{plugin_id}' was found. The higher-priority source was kept.",
                        details={
                            "plugin_id": plugin_id,
                            "kept_source_type": kept.registration.source.source_type,
                            "kept_source_path": str(kept.registration.source.source_path),
                            "rejected_source_type": rejected.registration.source.source_type,
                            "rejected_source_path": str(rejected.registration.source.source_path),
                        },
                    )
                )
                continue

            loaded_by_plugin_id[plugin_id] = bundle

        bundles = sorted(
            loaded_by_plugin_id.values(),
            key=lambda bundle: bundle.registration.manifest.plugin_id.lower(),
        )
        return bundles, failures

    def load_candidate(self, candidate: PluginCandidate) -> LoadedPluginBundle:
        """Load a single candidate into a runtime plugin bundle."""

        source = self.resolve_source(candidate)
        manifest = self._read_manifest(source)
        if not source.readme_path.exists() or not source.readme_path.is_file():
            raise PluginLoadError(
                "Plugin README.md was not found.",
                details={
                    "plugin_id": manifest.plugin_id,
                    "readme_path": str(source.readme_path),
                },
            )
        entry_path = source.root_path / manifest.entry_path
        if not entry_path.exists():
            raise PluginLoadError(
                "Plugin entry file declared in manifest.json was not found.",
                details={
                    "plugin_id": manifest.plugin_id,
                    "entry": manifest.entry,
                    "entry_path": str(entry_path),
                },
            )

        plugin = self._instantiate_plugin(entry_path, source)
        validation = validate_plugin_instance(plugin, manifest=manifest)

        registration = PluginRegistration(
            manifest=manifest,
            source=source,
            record=PluginRecord(
                plugin_id=manifest.plugin_id,
                platform=manifest.platform,
                version=manifest.version,
                entry=manifest.entry,
                status=PluginStatus.LOADED.value,
                capabilities=dict(validation.capabilities),
            ),
            manifest_capabilities=list(manifest.capabilities),
            runtime_manifest=dict(validation.runtime_manifest),
            capabilities=dict(validation.capabilities),
            config_schema=dict(validation.config_schema),
            account_schema=dict(validation.account_schema),
            style_templates=dict(validation.style_templates),
            publish_schema=dict(validation.publish_schema),
        )
        return LoadedPluginBundle(registration=registration, plugin=plugin)

    def resolve_source(self, candidate: PluginCandidate) -> PluginSource:
        """Resolve a candidate into a root directory and manifest path."""

        if candidate.source_type == PLUGIN_SOURCE_DIRECTORY:
            return PluginSource(
                source_type=candidate.source_type,
                source_path=candidate.source_path,
                root_path=candidate.source_path,
                manifest_path=candidate.source_path / "manifest.json",
                readme_path=candidate.source_path / "README.md",
            )

        if candidate.source_type == PLUGIN_SOURCE_ZIP:
            return self._prepare_zip_source(candidate)

        raise PluginLoadError(
            "Plugin source type is not supported.",
            details={"source_type": candidate.source_type, "source_path": str(candidate.source_path)},
        )

    def _prepare_zip_source(self, candidate: PluginCandidate) -> PluginSource:
        archive_path = candidate.source_path
        if not archive_path.exists():
            raise PluginLoadError(
                "Plugin archive was not found.",
                details={"source_path": str(archive_path)},
            )

        self.fs.ensure_dir(self.cache_root)
        archive_hash = self.fs.compute_md5(archive_path)
        extract_root = self.cache_root / f"{archive_path.stem}-{archive_hash[:8]}"

        if not extract_root.exists() or not any(extract_root.iterdir()):
            if extract_root.exists():
                shutil.rmtree(extract_root)
            self.fs.ensure_dir(extract_root)
            try:
                with ZipFile(archive_path) as archive:
                    archive.extractall(extract_root)
            except BadZipFile as exc:
                raise PluginLoadError(
                    "Plugin archive is not a valid zip file.",
                    details={"source_path": str(archive_path)},
                ) from exc

        root_path = self._resolve_extracted_root(extract_root)
        return PluginSource(
            source_type=candidate.source_type,
            source_path=archive_path,
            root_path=root_path,
            manifest_path=root_path / "manifest.json",
            readme_path=root_path / "README.md",
            extracted_path=extract_root,
        )

    def _resolve_extracted_root(self, extract_root: Path) -> Path:
        manifest_path = extract_root / "manifest.json"
        if manifest_path.exists():
            return extract_root

        nested_roots = sorted(
            [child for child in extract_root.iterdir() if child.is_dir() and (child / "manifest.json").exists()],
            key=lambda item: item.name.lower(),
        )
        if len(nested_roots) == 1:
            return nested_roots[0]
        if len(nested_roots) > 1:
            raise PluginLoadError(
                "Plugin archive contains multiple plugin roots.",
                details={
                    "extract_root": str(extract_root),
                    "candidate_roots": [str(item) for item in nested_roots],
                },
            )
        return extract_root

    def _read_manifest(self, source: PluginSource):
        if not source.manifest_path.exists():
            raise PluginLoadError(
                "Plugin manifest was not found.",
                details={"manifest_path": str(source.manifest_path)},
            )

        try:
            manifest_payload = json.loads(self.fs.read_text(source.manifest_path))
        except json.JSONDecodeError as exc:
            raise PluginLoadError(
                "Plugin manifest.json is not valid JSON.",
                details={
                    "manifest_path": str(source.manifest_path),
                    "line": exc.lineno,
                    "column": exc.colno,
                    "message": exc.msg,
                },
            ) from exc

        return validate_manifest(manifest_payload, manifest_path=source.manifest_path)

    def _instantiate_plugin(self, entry_path: Path, source: PluginSource):
        before_modules = set(sys.modules)
        before_sys_path = list(sys.path)
        module_name = self._build_module_name(source)

        # Add plugin root and entry parent directory to sys.path for intra-plugin imports
        # This allows plugin entry files to import sibling modules
        plugin_root = str(source.root_path.resolve())
        entry_parent = str(entry_path.parent.resolve())
        if plugin_root not in sys.path:
            sys.path.insert(0, plugin_root)
        if entry_parent not in sys.path and entry_parent != plugin_root:
            sys.path.insert(0, entry_parent)

        spec = importlib.util.spec_from_file_location(module_name, entry_path)
        if spec is None or spec.loader is None:
            raise PluginLoadError(
                "Could not create an import spec for the plugin entry.",
                details={"entry_path": str(entry_path)},
            )

        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module

        try:
            spec.loader.exec_module(module)
            factory = getattr(module, "get_plugin", None)
            if not callable(factory):
                raise PluginLoadError(
                    "Plugin entry module must expose a callable get_plugin().",
                    details={"entry_path": str(entry_path)},
                )

            plugin = factory()
            if plugin is None:
                raise PluginLoadError(
                    "Plugin entry returned no plugin instance.",
                    details={"entry_path": str(entry_path)},
                )
            return plugin
        except PlatformError:
            raise
        except Exception as exc:
            raise PluginLoadError(
                "Plugin entry import failed.",
                details={
                    "entry_path": str(entry_path),
                    "error": repr(exc),
                },
            ) from exc
        finally:
            self._cleanup_plugin_import_artifacts(before_modules, before_sys_path, source.root_path)

    def _cleanup_plugin_import_artifacts(
        self,
        before_modules: set[str],
        before_sys_path: list[str],
        source_root: Path,
    ) -> None:
        root = source_root.resolve()

        for index in range(len(sys.path) - 1, -1, -1):
            candidate = sys.path[index]
            if candidate in before_sys_path:
                continue
            if self._path_under_root(Path(candidate), root):
                sys.path.pop(index)

        for module_name, module in list(sys.modules.items()):
            if module_name in before_modules:
                continue
            if self._module_under_root(module, root):
                sys.modules.pop(module_name, None)

    def _module_under_root(self, module: Any, root: Path) -> bool:
        module_file = getattr(module, "__file__", None)
        if module_file and self._path_under_root(Path(module_file), root):
            return True

        module_paths = getattr(module, "__path__", None)
        if module_paths:
            for item in module_paths:
                if self._path_under_root(Path(item), root):
                    return True
        return False

    def _path_under_root(self, path: Path, root: Path) -> bool:
        try:
            return path.resolve().is_relative_to(root)
        except AttributeError:
            try:
                path.resolve().relative_to(root)
                return True
            except ValueError:
                return False
        except OSError:
            return False

    def unload_plugin(self, plugin_path: Path) -> None:
        """Unload a plugin from memory by removing its modules from sys.modules.

        This is necessary on Windows to release file locks before overwriting.

        Args:
            plugin_path: Path to the plugin directory
        """
        plugin_root = Path(plugin_path).resolve()

        # Find and remove all modules that were loaded from this plugin
        modules_to_remove = []
        for module_name, module in list(sys.modules.items()):
            if self._module_under_root(module, plugin_root):
                modules_to_remove.append(module_name)

        for module_name in modules_to_remove:
            sys.modules.pop(module_name, None)
            print(f"[PluginLoader] Unloaded module: {module_name}")

        # Remove any sys.path entries pointing to this plugin
        paths_to_remove = []
        for i, path_entry in enumerate(sys.path):
            try:
                if Path(path_entry).resolve().is_relative_to(plugin_root):
                    paths_to_remove.append(i)
            except (OSError, ValueError):
                pass

        # Remove in reverse order to preserve indices
        for i in reversed(paths_to_remove):
            sys.path.pop(i)
            print(f"[PluginLoader] Removed sys.path entry: {i}")

        print(f"[PluginLoader] Unloaded {len(modules_to_remove)} modules from {plugin_path}")

    def _build_module_name(self, source: PluginSource) -> str:
        stem = re.sub(r"[^0-9a-zA-Z_]+", "_", source.source_path.stem)
        return f"_ort_plugin_{stem}_{uuid.uuid4().hex}"

    def _resolve_duplicate(
        self,
        existing: LoadedPluginBundle,
        candidate: LoadedPluginBundle,
    ) -> tuple[LoadedPluginBundle, LoadedPluginBundle]:
        if candidate.registration.source.priority < existing.registration.source.priority:
            return candidate, existing

        if candidate.registration.source.priority > existing.registration.source.priority:
            return existing, candidate

        if candidate.registration.source.source_path.name.lower() < existing.registration.source.source_path.name.lower():
            return candidate, existing

        return existing, candidate

    def _build_failure(self, candidate: PluginCandidate, error: PlatformError) -> PluginLoadFailure:
        return PluginLoadFailure(
            source_type=candidate.source_type,
            source_path=candidate.source_path,
            error_code=error.code,
            message=error.message,
            details=dict(error.details),
        )
