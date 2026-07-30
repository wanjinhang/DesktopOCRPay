import json
import os


class AppConfig:
    """应用配置管理器，从 config.json 加载配置"""

    _instance = None
    _config = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._config is None:
            self._load_config()

    def _load_config(self):
        config_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "config.json"
        )
        with open(config_path, "r", encoding="utf-8") as f:
            self._config = json.load(f)

    def get(self, section: str, key: str, default=None):
        """获取配置值，支持多层嵌套"""
        try:
            return self._config[section][key]
        except (KeyError, TypeError):
            return default
