"""Install and uninstall plugin packages inside the shared plugins root."""

from __future__ import annotations

import shutil
from pathlib import Path

from src.main.common.errors import ConflictError, NotFoundError, ValidationError
from src.main.infra.fs import FileSystemService


class PluginInstaller:
    """Copy plugin directories or zip archives into the managed plugins root."""

    def __init__(
        self,
        plugins_root: str | Path = "plugins",
        *,
        fs: FileSystemService | None = None,
    ) -> None:
        self.plugins_root = Path(plugins_root)
        self.fs = fs or FileSystemService()

    def install(self, source_path: str | Path, *, replace: bool = False) -> Path:
        source = Path(source_path)
        if not source.exists():
            raise NotFoundError(
                "Plugin source path does not exist.",
                details={"source_path": str(source)},
            )

        if not source.is_dir() and source.suffix.lower() != ".zip":
            raise ValidationError(
                "Plugin installation source must be a plugin directory or a .zip archive.",
                details={"source_path": str(source)},
            )

        self.fs.ensure_dir(self.plugins_root)
        target_path = self.plugins_root / source.name
        self._prepare_target(target_path, replace=replace)

        if source.is_dir():
            shutil.copytree(source, target_path)
        else:
            shutil.copy2(source, target_path)
        return target_path

    def uninstall(self, target_path: str | Path) -> Path:
        target = Path(target_path)
        if not target.exists():
            raise NotFoundError(
                "Plugin target path does not exist.",
                details={"target_path": str(target)},
            )

        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        return target

    def _prepare_target(self, target_path: Path, *, replace: bool) -> None:
        if not target_path.exists():
            return

        if not replace:
            raise ConflictError(
                "A plugin with the same source name already exists in the plugins root.",
                details={"target_path": str(target_path)},
            )

        if target_path.is_dir():
            shutil.rmtree(target_path)
        else:
            target_path.unlink()
