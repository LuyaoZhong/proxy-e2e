# Developer Guide

---

## 架构

```
egress-e2e/
├── framework/
│   ├── __init__.py              # 公共 API 导出
│   ├── fixtures.py              # pytest fixture（proxy_factory）
│   ├── pytest_plugin.py         # 插件注册入口
│   ├── proxy/
│   │   ├── config.py            # ProxyConfig（单例）
│   │   └── config.yaml          # 代理连接配置
│   ├── client/
│   │   └── proxy_client.py      # ProxyClient、ProxyClientFactory
│   └── utils/
│       └── assert_helper.py     # AssertHelper
├── tests/
│   ├── conftest.py              # pytest_plugins 注册
│   ├── http/
│   │   └── test_http.py
│   └── https/
│       └── test_https.py
└── pytest.ini
```

### 模块职责

**`ProxyConfig`**（`framework/proxy/config.py`）
从 `config.yaml` 加载代理配置，线程安全单例。提供 `proxy_url` 属性。

**`ProxyClientFactory`**（`framework/client/proxy_client.py`）
工厂类，负责创建各协议组合的 `ProxyClient` 并统一管理生命周期。
- `keepalive=True`（默认）：持久化 `httpx.Client`，复用 TCP 连接
- `keepalive=False`：每次请求新建 `httpx.Client`，保证独立 TCP+TLS 握手

**`AssertHelper`**（`framework/utils/assert_helper.py`）
静态断言方法集合，失败时输出清晰的错误信息。

**`proxy_factory` fixture**（`framework/fixtures.py`）
function-scoped，每个测试独立的工厂实例，测试结束后自动关闭所有客户端。

---

## 添加测试

### 测试类结构

每个测试类对应一种客户端配置，从 `proxy_factory` 获取客户端：

```python
@pytest.mark.https
class TestHttp11Tls12:

    def test_get(self, proxy_factory: ProxyClientFactory):
        client = proxy_factory.GetHttp11Tls12Client()
        resp = client.get(f"{HTTPBIN}/get")
        AssertHelper.status(resp, 200)
        AssertHelper.tls_version(resp, "1.2")
        AssertHelper.http_version(resp, "1.1")

    @pytest.mark.slow
    def test_keepalive_1000(self, proxy_factory: ProxyClientFactory):
        client = proxy_factory.GetHttp11Tls12Client(keepalive=True)
        for _ in range(1000):
            AssertHelper.status(client.get(f"{HTTPBIN}/get"), 200)

    @pytest.mark.slow
    def test_no_keepalive_1000(self, proxy_factory: ProxyClientFactory):
        client = proxy_factory.GetHttp11Tls12Client(keepalive=False)
        for _ in range(1000):
            AssertHelper.status(client.get(f"{HTTPBIN}/get"), 200)
```

### 可用的 Factory 方法

| 方法 | 协议 |
|------|------|
| `GetHttp11Client()` | HTTP/1.1 |
| `GetHttp2Client()` | HTTP/2 |
| `GetHttp11Tls12Client()` | HTTP/1.1 + TLS 1.2 |
| `GetHttp2Tls12Client()` | HTTP/2 + TLS 1.2 |
| `GetHttp11Tls13Client()` | HTTP/1.1 + TLS 1.3 |
| `GetHttp2Tls13Client()` | HTTP/2 + TLS 1.3 |

所有方法接受 `keepalive: bool = True` 参数。

### 可用的 AssertHelper 方法

| 方法 | 说明 |
|------|------|
| `status(resp, expected)` | HTTP 状态码 |
| `http_version(resp, expected)` | HTTP 版本，如 `"1.1"`、`"2"` |
| `tls_ok(resp)` | TLS 握手成功 |
| `tls_version(resp, expected)` | TLS 版本，如 `"1.2"`、`"1.3"` |
| `tls_failed(exc)` | 断言异常是 TLS 握手失败 |
| `header_exists(resp, name)` | 响应头存在 |
| `header_value(resp, name, expected)` | 响应头值匹配 |
| `header_absent(resp, name)` | 响应头不存在 |
| `json_body(resp, expected)` | httpbin 风格的 JSON body 匹配 |
| `json_contains(resp, keys)` | JSON body 包含指定 key |
| `response_time(resp, max_ms)` | 响应时间在限制内 |

---

## 扩展配置

在 `config.yaml` 增加字段后，在 `ProxyConfig` 中添加对应 property：

```python
@property
def new_field(self) -> str:
    return self._get("proxy", "new_field", default="default_value")
```

---

## 调试

```bash
# 失败时看完整堆栈
python3 -m pytest -v --tb=long

# 失败时进入 pdb
python3 -m pytest --pdb

# 只重跑上次失败的
python3 -m pytest --lf -v

# 查看收集到的测试
python3 -m pytest --collect-only
```

完整日志在 `reports/pytest.log`（DEBUG 级别）。
