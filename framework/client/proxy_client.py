"""
HTTP Proxy Client and Factory.

Factory usage::

    with ProxyClientFactory("http://proxy:8090") as factory:
        client = factory.GetHttp11Client()
        resp   = client.get("https://httpbin.org/get")

        client = factory.GetHttp2Tls13Client()
        resp   = client.get("https://httpbin.org/get")
"""

import logging
import ssl
from typing import Any, List, Optional

import httpx


logger = logging.getLogger(__name__)


class ProxyClient:
    """
    Proxy-aware HTTP client with a fixed configuration.

    Created by ProxyClientFactory — do not instantiate directly.
    """

    def __init__(
        self,
        proxy_url: str,
        *,
        http_version: str = "1.1",
        tls_verify: bool = False,
        ca_cert: Optional[str] = None,
        tls_version: Optional[str] = None,
        keepalive: bool = True,
        timeout: int = 30,
    ):
        self.proxy_url = proxy_url
        self._http_version = http_version
        self._tls_version = tls_version
        self._keepalive = keepalive

        # Shared kwargs used when building any httpx.Client for this config.
        self._client_kwargs = dict(
            proxy=proxy_url,
            http2=(http_version == "2"),
            verify=self._build_ssl_context(tls_verify, ca_cert, tls_version),
            timeout=timeout,
        )

        if keepalive:
            # Long-connection mode: one persistent client, connection pool enabled.
            self._client: Optional[httpx.Client] = httpx.Client(
                **self._client_kwargs,
                limits=httpx.Limits(max_keepalive_connections=10, max_connections=100),
            )
        else:
            # Short-connection mode: no persistent client.
            # Each request creates its own httpx.Client (new TCP+TLS per request).
            self._client = None

    # -------------------------------------------------------------------------
    # SSL context
    # -------------------------------------------------------------------------

    @staticmethod
    def _build_ssl_context(
        tls_verify: bool,
        ca_cert: Optional[str],
        tls_version: Optional[str],
    ) -> Any:
        if ca_cert is None and tls_version is None:
            return tls_verify  # fast path

        ctx = ssl.create_default_context()
        if not tls_verify:
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
        elif ca_cert:
            ctx.load_verify_locations(cafile=ca_cert)

        if tls_version == "1.2":
            ctx.minimum_version = ssl.TLSVersion.TLSv1_2
            ctx.maximum_version = ssl.TLSVersion.TLSv1_2
        elif tls_version == "1.3":
            ctx.minimum_version = ssl.TLSVersion.TLSv1_3

        return ctx

    # -------------------------------------------------------------------------
    # Introspection
    # -------------------------------------------------------------------------

    @property
    def http_version(self) -> str:
        return self._http_version

    def __repr__(self) -> str:
        tls = f" TLS{self._tls_version}" if self._tls_version else ""
        return f"ProxyClient(HTTP/{self._http_version}{tls}, proxy={self.proxy_url!r})"

    def _log_tag(self) -> str:
        tag = f"HTTP/{self._http_version}"
        if self._tls_version:
            tag += f" TLS{self._tls_version}"
        return tag

    # -------------------------------------------------------------------------
    # HTTP methods
    # -------------------------------------------------------------------------

    def _execute(self, method: str, url: str, **kwargs) -> httpx.Response:
        if self._keepalive:
            return self._client.request(method, url, **kwargs)
        # Short-connection: new httpx.Client per request → new TCP+TLS handshake.
        with httpx.Client(
            **self._client_kwargs,
            limits=httpx.Limits(max_keepalive_connections=0, max_connections=1),
        ) as client:
            return client.request(method, url, **kwargs)

    def get(self, url: str, **kwargs) -> httpx.Response:
        logger.info(f"GET {url} [{self._log_tag()}]")
        return self._execute("GET", url, **kwargs)

    def post(self, url: str, **kwargs) -> httpx.Response:
        logger.info(f"POST {url} [{self._log_tag()}]")
        return self._execute("POST", url, **kwargs)

    def put(self, url: str, **kwargs) -> httpx.Response:
        logger.info(f"PUT {url} [{self._log_tag()}]")
        return self._execute("PUT", url, **kwargs)

    def delete(self, url: str, **kwargs) -> httpx.Response:
        logger.info(f"DELETE {url} [{self._log_tag()}]")
        return self._execute("DELETE", url, **kwargs)

    def head(self, url: str, **kwargs) -> httpx.Response:
        logger.info(f"HEAD {url} [{self._log_tag()}]")
        return self._execute("HEAD", url, **kwargs)

    def options(self, url: str, **kwargs) -> httpx.Response:
        logger.info(f"OPTIONS {url} [{self._log_tag()}]")
        return self._execute("OPTIONS", url, **kwargs)

    def request(self, method: str, url: str, **kwargs) -> httpx.Response:
        logger.info(f"{method} {url} [{self._log_tag()}]")
        return self._execute(method, url, **kwargs)

    # -------------------------------------------------------------------------
    # Lifecycle
    # -------------------------------------------------------------------------

    def close(self) -> None:
        if self._client is not None:
            self._client.close()

    def __enter__(self) -> "ProxyClient":
        return self

    def __exit__(self, *_) -> None:
        self.close()


class ProxyClientFactory:
    """
    Factory for creating proxy-aware HTTP clients.

    Each Get* method returns a new ProxyClient with the corresponding
    protocol and TLS configuration. All clients created by this factory
    are closed together when close() is called.

    Usage::

        with ProxyClientFactory("http://proxy:8090") as factory:
            client = factory.GetHttp11Client()
            resp   = client.get("https://httpbin.org/get")
    """

    def __init__(
        self,
        proxy_url: str,
        *,
        tls_verify: bool = False,
        timeout: int = 30,
    ):
        self._proxy_url = proxy_url
        self._tls_verify = tls_verify
        self._timeout = timeout
        self._clients: List[ProxyClient] = []

    def _create(
        self,
        http_version: str,
        tls_version: Optional[str] = None,
        keepalive: bool = True,
    ) -> ProxyClient:
        client = ProxyClient(
            self._proxy_url,
            http_version=http_version,
            tls_verify=self._tls_verify,
            tls_version=tls_version,
            keepalive=keepalive,
            timeout=self._timeout,
        )
        self._clients.append(client)
        return client

    # -------------------------------------------------------------------------
    # Factory methods
    # -------------------------------------------------------------------------

    def GetHttp11Client(self, keepalive: bool = True) -> ProxyClient:
        """HTTP/1.1, system-default TLS."""
        return self._create("1.1", keepalive=keepalive)

    def GetHttp2Client(self, keepalive: bool = True) -> ProxyClient:
        """HTTP/2, system-default TLS."""
        return self._create("2", keepalive=keepalive)

    def GetHttp11Tls12Client(self, keepalive: bool = True) -> ProxyClient:
        """HTTP/1.1 + TLS 1.2."""
        return self._create("1.1", tls_version="1.2", keepalive=keepalive)

    def GetHttp2Tls12Client(self, keepalive: bool = True) -> ProxyClient:
        """HTTP/2 + TLS 1.2."""
        return self._create("2", tls_version="1.2", keepalive=keepalive)

    def GetHttp11Tls13Client(self, keepalive: bool = True) -> ProxyClient:
        """HTTP/1.1 + TLS 1.3."""
        return self._create("1.1", tls_version="1.3", keepalive=keepalive)

    def GetHttp2Tls13Client(self, keepalive: bool = True) -> ProxyClient:
        """HTTP/2 + TLS 1.3."""
        return self._create("2", tls_version="1.3", keepalive=keepalive)

    # -------------------------------------------------------------------------
    # Lifecycle
    # -------------------------------------------------------------------------

    def close(self) -> None:
        """Close all clients created by this factory."""
        for client in self._clients:
            client.close()
        self._clients.clear()

    def __enter__(self) -> "ProxyClientFactory":
        return self

    def __exit__(self, *_) -> None:
        self.close()
