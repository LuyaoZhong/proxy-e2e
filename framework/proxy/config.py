"""
Egress proxy configuration manager.

Loads proxy connection settings from config.yaml at project root.
Thread-safe singleton.

config.yaml format:
    proxy:
      host: localhost   # or url: http://localhost:8090
      port: 8090
"""

import logging
import threading
from pathlib import Path
from typing import Any, Dict, Optional

try:
    import yaml
    HAS_YAML = True
except ImportError:
    HAS_YAML = False


logger = logging.getLogger(__name__)


class ConfigurationError(Exception):
    """Raised when configuration is invalid or missing."""
    pass


class ProxyConfig:

    _instance: Optional["ProxyConfig"] = None
    _lock = threading.Lock()
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        with self._lock:
            if self._initialized:
                return
            self._config: Dict[str, Any] = {}
            self._load()
            self._initialized = True

    def _load(self) -> None:
        if not HAS_YAML:
            raise ConfigurationError("PyYAML is required: pip install pyyaml")
        path = self._find_config_file()
        try:
            with open(path, "r", encoding="utf-8") as f:
                self._config = yaml.safe_load(f) or {}
            logger.info(f"Configuration loaded from {path}")
        except yaml.YAMLError as e:
            raise ConfigurationError(f"Invalid YAML in {path}: {e}")

    @staticmethod
    def _find_config_file() -> Path:
        path = Path(__file__).parent / "config.yaml"
        if path.exists():
            return path
        raise ConfigurationError(f"config.yaml not found at {path}")

    def _get(self, *keys, default=None):
        value = self._config
        for key in keys:
            if isinstance(value, dict):
                value = value.get(key)
                if value is None:
                    return default
            else:
                return default
        return value

    @property
    def proxy_url(self) -> str:
        """Proxy URL from proxy.url, or built from proxy.host + proxy.port."""
        url = self._get("proxy", "url")
        if url:
            return url
        host = self._get("proxy", "host", default="localhost")
        port = self._get("proxy", "port", default=8090)
        return f"http://{host}:{port}"



proxy_config = ProxyConfig()
