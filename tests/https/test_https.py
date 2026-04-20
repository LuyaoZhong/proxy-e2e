"""
HTTPS proxy tests, organized by client type.

Each class corresponds to one ProxyClientFactory.Get*Client() configuration.
"""

import concurrent.futures
import logging

import pytest
from framework import ProxyClientFactory, AssertHelper


logger = logging.getLogger(__name__)

HTTPBIN = "https://httpbin.org"

TEST_HEADER_KEY = "X-Egress-E2E-Test"
TEST_HEADER_VALUE = "egress-e2e"


# =============================================================================
# HTTP/1.1 + TLS 1.2
# =============================================================================

@pytest.mark.https
class TestHttp11Tls12:
    """HTTP/1.1 pinned to TLS 1.2."""

    def test_get(self, proxy_factory: ProxyClientFactory):
        client = proxy_factory.GetHttp11Tls12Client()
        resp = client.get(f"{HTTPBIN}/get")
        AssertHelper.status(resp, 200)
        AssertHelper.tls_ok(resp)
        AssertHelper.tls_version(resp, "1.2")
        AssertHelper.http_version(resp, "1.1")

    def test_post(self, proxy_factory: ProxyClientFactory):
        payload = {"method": "post"}
        client = proxy_factory.GetHttp11Tls12Client()
        resp = client.post(f"{HTTPBIN}/post", json=payload)
        AssertHelper.status(resp, 200)
        AssertHelper.json_body(resp, payload)

    def test_put(self, proxy_factory: ProxyClientFactory):
        payload = {"method": "put"}
        client = proxy_factory.GetHttp11Tls12Client()
        resp = client.put(f"{HTTPBIN}/put", json=payload)
        AssertHelper.status(resp, 200)
        AssertHelper.json_body(resp, payload)

    def test_delete(self, proxy_factory: ProxyClientFactory):
        client = proxy_factory.GetHttp11Tls12Client()
        resp = client.delete(f"{HTTPBIN}/delete")
        AssertHelper.status(resp, 200)

    def test_headers_forwarding(self, proxy_factory: ProxyClientFactory):
        """Custom headers are forwarded and echoed back by httpbin."""
        client = proxy_factory.GetHttp11Tls12Client()
        resp = client.get(
            f"{HTTPBIN}/headers",
            headers={TEST_HEADER_KEY: TEST_HEADER_VALUE},
        )
        AssertHelper.status(resp, 200)
        # Envoy normalizes header names to lowercase.
        echoed = {k.lower(): v for k, v in resp.json()["headers"].items()}
        assert echoed[TEST_HEADER_KEY.lower()] == TEST_HEADER_VALUE

    @pytest.mark.slow
    def test_concurrent_requests(self, proxy_factory: ProxyClientFactory):
        """Multiple concurrent requests share the connection pool."""
        client = proxy_factory.GetHttp11Tls12Client()
        urls = [
            f"{HTTPBIN}/get",
            f"{HTTPBIN}/headers",
            f"{HTTPBIN}/user-agent",
            f"{HTTPBIN}/ip",
        ]
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            results = list(executor.map(client.get, urls))
        for resp in results:
            AssertHelper.status(resp, 200)

    @pytest.mark.slow
    def test_keepalive_100(self, proxy_factory: ProxyClientFactory):
        """Long connection: 100 sequential requests reusing TCP+TLS connection."""
        client = proxy_factory.GetHttp11Tls12Client(keepalive=True)
        for _ in range(100):
            AssertHelper.status(client.get(f"{HTTPBIN}/get"), 200)

    @pytest.mark.slow
    def test_no_keepalive_100(self, proxy_factory: ProxyClientFactory):
        """Short connection: 100 sequential requests each with a new TCP+TLS handshake."""
        client = proxy_factory.GetHttp11Tls12Client(keepalive=False)
        for _ in range(100):
            AssertHelper.status(client.get(f"{HTTPBIN}/get"), 200)


# =============================================================================
# HTTP/2 + TLS 1.2
# =============================================================================

@pytest.mark.https
class TestHttp2Tls12:
    """HTTP/2 pinned to TLS 1.2."""

    def test_get(self, proxy_factory: ProxyClientFactory):
        client = proxy_factory.GetHttp2Tls12Client()
        resp = client.get(f"{HTTPBIN}/get")
        AssertHelper.status(resp, 200)
        AssertHelper.tls_ok(resp)
        AssertHelper.tls_version(resp, "1.2")
        AssertHelper.http_version(resp, "2")

    def test_post(self, proxy_factory: ProxyClientFactory):
        payload = {"method": "post", "protocol": "h2"}
        client = proxy_factory.GetHttp2Tls12Client()
        resp = client.post(f"{HTTPBIN}/post", json=payload)
        AssertHelper.status(resp, 200)
        AssertHelper.json_body(resp, payload)

    @pytest.mark.slow
    def test_keepalive_100(self, proxy_factory: ProxyClientFactory):
        """Long connection: 100 sequential requests reusing TCP+TLS connection."""
        client = proxy_factory.GetHttp2Tls12Client(keepalive=True)
        for _ in range(100):
            AssertHelper.status(client.get(f"{HTTPBIN}/get"), 200)

    @pytest.mark.slow
    def test_no_keepalive_100(self, proxy_factory: ProxyClientFactory):
        """Short connection: 100 sequential requests each with a new TCP+TLS handshake."""
        client = proxy_factory.GetHttp2Tls12Client(keepalive=False)
        for _ in range(100):
            AssertHelper.status(client.get(f"{HTTPBIN}/get"), 200)


# =============================================================================
# HTTP/1.1 + TLS 1.3
# =============================================================================

@pytest.mark.https
class TestHttp11Tls13:
    """HTTP/1.1 pinned to TLS 1.3."""

    def test_get(self, proxy_factory: ProxyClientFactory):
        client = proxy_factory.GetHttp11Tls13Client()
        resp = client.get(f"{HTTPBIN}/get")
        AssertHelper.status(resp, 200)
        AssertHelper.tls_ok(resp)
        AssertHelper.tls_version(resp, "1.3")
        AssertHelper.http_version(resp, "1.1")

    def test_post(self, proxy_factory: ProxyClientFactory):
        payload = {"method": "post"}
        client = proxy_factory.GetHttp11Tls13Client()
        resp = client.post(f"{HTTPBIN}/post", json=payload)
        AssertHelper.status(resp, 200)
        AssertHelper.json_body(resp, payload)

    @pytest.mark.slow
    def test_keepalive_100(self, proxy_factory: ProxyClientFactory):
        """Long connection: 100 sequential requests reusing TCP+TLS connection."""
        client = proxy_factory.GetHttp11Tls13Client(keepalive=True)
        for _ in range(100):
            AssertHelper.status(client.get(f"{HTTPBIN}/get"), 200)

    @pytest.mark.slow
    def test_no_keepalive_100(self, proxy_factory: ProxyClientFactory):
        """Short connection: 100 sequential requests each with a new TCP+TLS handshake."""
        client = proxy_factory.GetHttp11Tls13Client(keepalive=False)
        for _ in range(100):
            AssertHelper.status(client.get(f"{HTTPBIN}/get"), 200)


# =============================================================================
# HTTP/2 + TLS 1.3
# =============================================================================

@pytest.mark.https
class TestHttp2Tls13:
    """HTTP/2 pinned to TLS 1.3."""

    def test_get(self, proxy_factory: ProxyClientFactory):
        client = proxy_factory.GetHttp2Tls13Client()
        resp = client.get(f"{HTTPBIN}/get")
        AssertHelper.status(resp, 200)
        AssertHelper.tls_ok(resp)
        AssertHelper.tls_version(resp, "1.3")
        AssertHelper.http_version(resp, "2")

    def test_post(self, proxy_factory: ProxyClientFactory):
        payload = {"method": "post", "protocol": "h2"}
        client = proxy_factory.GetHttp2Tls13Client()
        resp = client.post(f"{HTTPBIN}/post", json=payload)
        AssertHelper.status(resp, 200)
        AssertHelper.json_body(resp, payload)

    @pytest.mark.slow
    def test_keepalive_100(self, proxy_factory: ProxyClientFactory):
        """Long connection: 100 sequential requests reusing TCP+TLS connection."""
        client = proxy_factory.GetHttp2Tls13Client(keepalive=True)
        for _ in range(100):
            AssertHelper.status(client.get(f"{HTTPBIN}/get"), 200)

    @pytest.mark.slow
    def test_no_keepalive_100(self, proxy_factory: ProxyClientFactory):
        """Short connection: 100 sequential requests each with a new TCP+TLS handshake."""
        client = proxy_factory.GetHttp2Tls13Client(keepalive=False)
        for _ in range(100):
            AssertHelper.status(client.get(f"{HTTPBIN}/get"), 200)
