import json
import os
from typing import Any


class AppConfig:
    """应用配置管理器（单例，懒加载）"""

    _instance = None
    _config: dict = {}
    _path: str = ""

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def load(self, path: str = None) -> None:
        if path is None:
            path = os.path.join(os.path.dirname(__file__), '..', 'config.json')
        path = os.path.abspath(path)
        with open(path, 'r', encoding='utf-8') as f:
            self._config = json.load(f)
        self._path = path

    def _ensure_loaded(self) -> None:
        """首次访问时自动加载配置（懒加载）"""
        if not self._config and not self._path:
            self.load()

    def save(self) -> None:
        self._ensure_loaded()
        with open(self._path, 'w', encoding='utf-8') as f:
            json.dump(self._config, f, ensure_ascii=False, indent=2)

    def get(self, *keys: str, default: Any = None) -> Any:
        self._ensure_loaded()
        value = self._config
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
                if value is None:
                    return default
            else:
                return default
        return value

    def set(self, *keys, value: Any) -> None:
        self._ensure_loaded()
        target = self._config
        for key in keys[:-1]:
            if key not in target:
                target[key] = {}
            target = target[key]
        target[keys[-1]] = value
