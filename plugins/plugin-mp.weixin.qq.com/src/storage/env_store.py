from __future__ import annotations

from pathlib import Path

from common.config import read_env_file, upsert_env_values


class EnvStore:
    def __init__(self, env_file: Path) -> None:
        """绑定目标 `.env` 文件路径。"""
        self.env_file = env_file

    def read(self) -> dict[str, str]:
        """读取当前 `.env` 文件中的键值。"""
        return read_env_file(self.env_file)

    def write(self, values: dict[str, str]) -> None:
        """把键值写回 `.env` 文件。"""
        upsert_env_values(self.env_file, values)
