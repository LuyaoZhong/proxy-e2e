"""
Egress E2E Test Framework

Modules:
    proxy   - proxy configuration (ProxyConfig)
    client  - HTTP proxy client (ProxyClient, ProxyClientFactory)
    utils   - assertion helpers (AssertHelper)

Usage:
    from framework import ProxyClientFactory, ProxyClient, AssertHelper
"""

from .proxy import ProxyConfig
from .client import ProxyClient, ProxyClientFactory
from .utils import AssertHelper

__all__ = [
    "ProxyConfig",
    "ProxyClient",
    "ProxyClientFactory",
    "AssertHelper",
]

__version__ = "2.0.0"
