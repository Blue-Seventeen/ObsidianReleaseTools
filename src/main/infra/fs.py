"""Filesystem helpers shared by platform-side services."""

from __future__ import annotations

import hashlib
import os
import tempfile
from pathlib import Path

from src.main.common.constants import DEFAULT_ENCODING


class FileSystemService:
    """Small filesystem facade with predictable text and hashing helpers."""

    def ensure_dir(self, path: str | Path) -> Path:
        directory = Path(path)
        directory.mkdir(parents=True, exist_ok=True)
        return directory

    def exists(self, path: str | Path) -> bool:
        return Path(path).exists()

    def read_text(self, path: str | Path, encoding: str = DEFAULT_ENCODING) -> str:
        return Path(path).read_text(encoding=encoding)

    def write_text(self, path: str | Path, content: str, encoding: str = DEFAULT_ENCODING) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding=encoding)
        return target

    def atomic_write_text(self, path: str | Path, content: str, encoding: str = DEFAULT_ENCODING) -> Path:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", encoding=encoding, delete=False, dir=target.parent) as handle:
            handle.write(content)
            temp_path = Path(handle.name)
        os.replace(temp_path, target)
        return target

    def remove_file(self, path: str | Path, missing_ok: bool = True) -> None:
        target = Path(path)
        try:
            target.unlink()
        except FileNotFoundError:
            if not missing_ok:
                raise

    def compute_md5(self, path: str | Path) -> str:
        digest = hashlib.md5()
        with Path(path).open("rb") as handle:
            for chunk in iter(lambda: handle.read(8192), b""):
                digest.update(chunk)
        return digest.hexdigest()
