"""
Framework-level pytest fixtures.

Registered via pytest_plugins = ["framework.pytest_plugin"] in conftest.py.
"""

import pytest

from .proxy.config import proxy_config
from .client.proxy_client import ProxyClientFactory


@pytest.fixture(scope="function")
def proxy_factory():
    """Fresh ProxyClientFactory per test. Call Get*Client() to obtain a client."""
    factory = ProxyClientFactory(proxy_url=proxy_config.proxy_url)
    yield factory
    factory.close()
