"""
Assertion helpers for proxy testing.

Example:
    >>> from framework import AssertHelper
    >>> AssertHelper.status(response, 200)
    >>> AssertHelper.header_exists(response, "Content-Type")
    >>> AssertHelper.tls_bumping(response)
"""

import logging
import ssl
from typing import List

import httpx


logger = logging.getLogger(__name__)


class AssertHelper:
    """Static assertion helpers that simplify test case writing."""

    # -------------------------------------------------------------------------
    # HTTP response
    # -------------------------------------------------------------------------

    @staticmethod
    def status(response: httpx.Response, expected: int = 200) -> None:
        """Assert HTTP status code matches expected."""
        assert response.status_code == expected, (
            f"Expected status {expected}, got {response.status_code}. "
            f"Body: {response.text[:500]}"
        )
        logger.info(f"✓ status {response.status_code}")

    @staticmethod
    def http_version(response: httpx.Response, expected: str) -> None:
        """Assert HTTP protocol version. expected: '1.1' or '2'."""
        actual = response.http_version  # e.g. "HTTP/1.1" or "HTTP/2"
        normalized = actual.replace("HTTP/", "")
        assert normalized == expected, (
            f"Expected HTTP/{expected}, got {actual}"
        )
        logger.info(f"✓ HTTP version {actual}")

    @staticmethod
    def header_exists(response: httpx.Response, name: str) -> None:
        """Assert a response header is present."""
        assert name in response.headers, (
            f"Header '{name}' not found. Present: {list(response.headers.keys())}"
        )
        logger.info(f"✓ header '{name}': {response.headers[name]}")

    @staticmethod
    def header_value(response: httpx.Response, name: str, expected: str) -> None:
        """Assert a response header has the expected value."""
        actual = response.headers.get(name)
        assert actual == expected, (
            f"Header '{name}': expected '{expected}', got '{actual}'"
        )
        logger.info(f"✓ header '{name}' = '{expected}'")

    @staticmethod
    def header_absent(response: httpx.Response, name: str) -> None:
        """Assert a response header is not present."""
        assert name not in response.headers, (
            f"Header '{name}' should be absent but is: {response.headers[name]}"
        )
        logger.info(f"✓ header '{name}' correctly absent")

    @staticmethod
    def json_body(response: httpx.Response, expected: dict) -> None:
        """Assert the echoed JSON body matches expected (httpbin-style: response.json()['json'])."""
        actual = response.json().get("json")
        assert actual == expected, (
            f"Expected JSON body {expected}, got {actual}"
        )
        logger.info(f"✓ JSON body matches")

    @staticmethod
    def json_contains(response: httpx.Response, expected_keys: List[str]) -> None:
        """Assert JSON body contains all expected top-level keys."""
        try:
            data = response.json()
        except Exception as e:
            raise AssertionError(f"Failed to parse JSON response: {e}")
        missing = [k for k in expected_keys if k not in data]
        assert not missing, (
            f"Missing JSON keys: {missing}. Present: {list(data.keys())}"
        )
        logger.info(f"✓ JSON contains {expected_keys}")

    @staticmethod
    def response_time(response: httpx.Response, max_ms: float) -> None:
        """Assert response latency is within max_ms milliseconds."""
        actual_ms = response.elapsed.total_seconds() * 1000
        assert actual_ms <= max_ms, (
            f"Response time {actual_ms:.2f}ms exceeds limit {max_ms}ms"
        )
        logger.info(f"✓ response time {actual_ms:.2f}ms (<= {max_ms}ms)")

    # -------------------------------------------------------------------------
    # TLS
    # -------------------------------------------------------------------------

    @staticmethod
    def tls_ok(response: httpx.Response) -> None:
        """Assert TLS handshake succeeded (HTTPS response received)."""
        assert response.url.scheme == "https", (
            f"Expected HTTPS URL, got {response.url}"
        )
        assert response.status_code < 400, (
            f"TLS handshake succeeded but server returned {response.status_code}"
        )
        logger.info("✓ TLS handshake ok")

    @staticmethod
    def tls_failed(exc: Exception) -> None:
        """Assert that an exception is caused by a TLS handshake failure."""
        cause = exc
        while cause is not None:
            if isinstance(cause, ssl.SSLError):
                logger.info(f"✓ TLS handshake failed as expected: {cause.reason}")
                return
            cause = getattr(cause, "__cause__", None) or getattr(cause, "__context__", None)
        raise AssertionError(
            f"Expected a TLS handshake failure, got {type(exc).__name__}: {exc}"
        )

    @staticmethod
    def tls_version(response: httpx.Response, expected: str) -> None:
        """Assert the negotiated TLS version. expected: '1.2' or '1.3'."""
        # Direct connections expose ssl_object; proxy tunnel connections expose
        # it via network_stream.get_extra_info("ssl_object").
        ssl_obj = response.extensions.get("ssl_object")
        if ssl_obj is None:
            ns = response.extensions.get("network_stream")
            if ns is not None:
                ssl_obj = ns.get_extra_info("ssl_object")
        assert ssl_obj is not None, "ssl_object not available — not an HTTPS response?"
        # ssl_object.version() returns e.g. "TLSv1.3"; normalize to "1.3"
        actual = ssl_obj.version().replace("TLSv", "").replace("TLS", "")
        assert actual == expected, f"Expected TLS {expected}, got TLS {actual}"
        logger.info(f"✓ TLS version {actual}")
