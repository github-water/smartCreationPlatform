"""
HTTP 客户端工具 - 封装 requests，统一重试、超时、错误处理
业务层/服务层通过此工具发起外部请求，不直接使用 requests
"""
import time
from typing import Any, Dict, Optional

import requests
from requests import Response, Session
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from tools.logger import get_logger

logger = get_logger(__name__)


class HttpClient:
    """
    可复用的 HTTP 客户端。

    Usage:
        client = HttpClient(base_url="https://api.example.com", headers={"Authorization": "Bearer xxx"})
        resp = client.post("/v1/chat/completions", json={...})
    """

    def __init__(
        self,
        base_url: str = "",
        headers: Optional[Dict[str, str]] = None,
        timeout: int = 60,
        max_retries: int = 3,
        backoff_factor: float = 0.5,
    ):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._session = self._build_session(headers or {}, max_retries, backoff_factor)

    # ── 内部构建 ──────────────────────────────────────────

    @staticmethod
    def _build_session(
        headers: Dict[str, str],
        max_retries: int,
        backoff_factor: float,
    ) -> Session:
        session = requests.Session()
        session.headers.update({"Content-Type": "application/json", **headers})

        retry = Retry(
            total=max_retries,
            backoff_factor=backoff_factor,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    # ── 公共方法 ──────────────────────────────────────────

    def get(self, path: str, params: Optional[Dict] = None, **kwargs) -> Response:
        return self._request("GET", path, params=params, **kwargs)

    def post(self, path: str, json: Optional[Dict] = None, **kwargs) -> Response:
        return self._request("POST", path, json=json, **kwargs)

    def put(self, path: str, json: Optional[Dict] = None, **kwargs) -> Response:
        return self._request("PUT", path, json=json, **kwargs)

    def delete(self, path: str, **kwargs) -> Response:
        return self._request("DELETE", path, **kwargs)

    def update_headers(self, headers: Dict[str, str]) -> None:
        """动态更新请求头（例如更换 API Key）"""
        self._session.headers.update(headers)

    # ── 核心请求 ──────────────────────────────────────────

    def _request(self, method: str, path: str, **kwargs) -> Response:
        url = f"{self.base_url}/{path.lstrip('/')}" if path else self.base_url
        kwargs.setdefault("timeout", self.timeout)

        start = time.perf_counter()
        try:
            resp = self._session.request(method, url, **kwargs)
            elapsed = time.perf_counter() - start
            logger.debug("%s %s -> %d (%.2fs)", method, url, resp.status_code, elapsed)
            resp.raise_for_status()
            return resp
        except requests.exceptions.HTTPError as e:
            logger.error("HTTP error: %s %s -> %s", method, url, e)
            raise
        except requests.exceptions.ConnectionError as e:
            logger.error("Connection error: %s %s -> %s", method, url, e)
            raise
        except requests.exceptions.Timeout as e:
            logger.error("Timeout: %s %s -> %s", method, url, e)
            raise

    def close(self) -> None:
        self._session.close()

    def __enter__(self):
        return self

    def __exit__(self, *_: Any):
        self.close()
