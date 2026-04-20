"""
Plain HTTP proxy forwarding tests (no TLS).

Each class corresponds to one ProxyClientFactory.Get*Client() configuration.

Note: this proxy only allows plain HTTP to specific destinations.
      HTTP method coverage (POST/PUT/DELETE) is handled in test_https.py.
"""

import logging

import pytest
from framework import ProxyClientFactory, AssertHelper


logger = logging.getLogger(__name__)

EXAMPLE = "http://www.example.com"


# =============================================================================
# HTTP/1.1
# =============================================================================

@pytest.mark.http
class TestHttp11:
    """Plain HTTP/1.1 forwarding."""

    def test_get(self, proxy_factory: ProxyClientFactory):
        client = proxy_factory.GetHttp11Client()
        resp = client.get(EXAMPLE)
        AssertHelper.status(resp, 200)
        AssertHelper.http_version(resp, "1.1")

    @pytest.mark.slow
    def test_keepalive_100(self, proxy_factory: ProxyClientFactory):
        """Long connection: 100 sequential requests reusing TCP connection."""
        client = proxy_factory.GetHttp11Client(keepalive=True)
        for _ in range(100):
            AssertHelper.status(client.get(EXAMPLE), 200)

    @pytest.mark.slow
    def test_no_keepalive_100(self, proxy_factory: ProxyClientFactory):
        """Short connection: 100 sequential requests each on a new TCP connection."""
        client = proxy_factory.GetHttp11Client(keepalive=False)
        for _ in range(100):
            AssertHelper.status(client.get(EXAMPLE), 200)


# =============================================================================
# HTTP/2
# =============================================================================

@pytest.mark.http
class TestHttp2:
    """
    HTTP/2 client over plain HTTP.

    h2c (HTTP/2 cleartext) is not widely supported via proxy, so the
    connection falls back to HTTP/1.1. Verifies the client operates
    correctly in that scenario.
    """

    def test_get(self, proxy_factory: ProxyClientFactory):
        client = proxy_factory.GetHttp2Client()
        resp = client.get(EXAMPLE)
        AssertHelper.status(resp, 200)
        AssertHelper.http_version(resp, "1.1")

    @pytest.mark.slow
    def test_keepalive_100(self, proxy_factory: ProxyClientFactory):
        """Long connection: 100 sequential requests reusing TCP connection."""
        client = proxy_factory.GetHttp2Client(keepalive=True)
        for _ in range(100):
            AssertHelper.status(client.get(EXAMPLE), 200)

    @pytest.mark.slow
    def test_no_keepalive_100(self, proxy_factory: ProxyClientFactory):
        """Short connection: 100 sequential requests each on a new TCP connection."""
        client = proxy_factory.GetHttp2Client(keepalive=False)
        for _ in range(100):
            AssertHelper.status(client.get(EXAMPLE), 200)
