"""
自定义 HTTP LLM 服务实现
对接任意兼容 HTTP 接口的 LLM 服务（如 Qwen、本地部署模型等）
只依赖配置层和工具层，不感知业务逻辑
"""
import json
from typing import AsyncIterator, Iterator, List, Optional

import httpx
from pydantic import BaseModel, Field

from config.settings import settings
from services.base_llm_service import BaseLLMService, ChatResponseData, LLMRequest, LLMResponse
from tools.logger import get_logger

logger = get_logger(__name__)


# ── 请求数据结构 ───────────────────────────────────────────────


class ChatRequest(BaseModel):
    """对话请求体"""
    message: str = Field(..., description="对话文本（必填）")
    model: str = Field(default="", description="模型名称")
    provider: str = Field(default="custom", description="服务提供商")
    session_id: str = Field(default="", description="会话 ID（首次留空，后续传入以继续多轮对话）")
    attachments: List[str] = Field(default=[], description="附件文件路径列表")
    timeout: float = Field(default=120.0, description="超时秒数")


# ── 服务实现 ───────────────────────────────────────────────────


class CustomHttpService(BaseLLMService):
    """
    自定义 HTTP LLM 服务。

    将项目标准 LLMRequest 转换为 ChatRequest，
    调用 HTTP 接口后将响应映射回 LLMResponse。

    配置项（.env）：
        CUSTOM_BASE_URL   HTTP 接口根地址，如 http://localhost:8000
        CUSTOM_API_KEY    接口鉴权 Key（可选）

    扩展多轮会话：
        业务层在 LLMRequest.extra_params 中传入 session_id:
            LLMRequest(..., extra_params={"session_id": "xxx"})
    """

    CHAT_PATH = "/api/chat"
    STREAM_PATH = "/api/chat"

    def __init__(
        self,
        base_url: str | None = None,
        api_key: str | None = None,
        provider: str = "qwen",
    ):
        self.base_url = (base_url or settings.custom_base_url or "http://localhost:8009").rstrip("/")
        self.api_key = api_key or settings.custom_api_key or ""
        self.provider = provider
        self._headers = self._build_headers()
        logger.info("CustomHttpService initialized (base_url=%s, provider=%s)", self.base_url, provider)

    # ── 内部辅助 ──────────────────────────────────────────────

    def _build_headers(self) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def _to_chat_request(self, request: LLMRequest) -> ChatRequest:
        """将 LLMRequest 转换为 ChatRequest"""
        user_messages = [m.content for m in request.messages if m.role == "user"]
        message = user_messages[-1] if user_messages else ""
        return ChatRequest(
            message=message,
            model=request.model_id,
            provider=self.provider,
            session_id=request.extra_params.get("session_id", ""),
            attachments=request.extra_params.get("attachments", []),
            timeout=request.extra_params.get("timeout", 120.0),
        )

    def _parse_response(self, data:dict, model_id: str) -> LLMResponse:
        """将 HTTP 响应 dict 映射为 LLMResponse（新结构）"""
        logger.debug("_parse_response | raw=%s", data)
        try:
            # 接口返回外层包含 success/data/error 时，取 data 子 dict
            if "data" in data and isinstance(data["data"], dict):
                payload = data["data"]
            else:
                payload = data

            resp_data = ChatResponseData(
                answer=payload.get("answer", payload.get("content", "")),
                question=payload.get("question", ""),
                session_id=payload.get("session_id", ""),
                timestamp=payload.get("timestamp", ""),
                model=payload.get("model", model_id),
                provider=payload.get("provider", self.provider),
                files=payload.get("files", []),
            )
            return LLMResponse(success=True, data=resp_data)
        except Exception as e:
            logger.error("_parse_response failed: %s | raw=%s", e, data)
            return LLMResponse(success=False, error=str(e))

    # ── 同步接口 ──────────────────────────────────────────────

    def complete(self, request: LLMRequest) -> LLMResponse:
        chat_req = self._to_chat_request(request)
        url = f"{self.base_url}{self.CHAT_PATH}"
        logger.debug("CustomHttpService.complete | url=%s | model=%s", url, request.model_id)

        try:
            with httpx.Client(headers=self._headers, timeout=chat_req.timeout) as client:
                resp = client.post(url, json=chat_req.model_dump())
                logger.info("CustomHttpService.complete | response=%s", resp)
                resp.raise_for_status()
                return self._parse_response(resp.json(), request.model_id)
        except Exception as e:
            logger.error("CustomHttpService.complete error: %s", e, exc_info=True)
            return LLMResponse(success=False, error=str(e))

    def stream(self, request: LLMRequest) -> Iterator[str]:
        chat_req = self._to_chat_request(request)
        url = f"{self.base_url}{self.STREAM_PATH}"
        logger.debug("CustomHttpService.stream | url=%s | model=%s", url, request.model_id)

        with httpx.Client(headers=self._headers, timeout=chat_req.timeout) as client:
            with client.stream("POST", url, json=chat_req.model_dump()) as resp:
                resp.raise_for_status()
                for line in resp.iter_lines():
                    chunk = self._parse_sse_line(line)
                    if chunk:
                        yield chunk

    # ── 异步接口 ──────────────────────────────────────────────

    async def async_complete(self, request: LLMRequest) -> LLMResponse:
        chat_req = self._to_chat_request(request)
        url = f"{self.base_url}{self.CHAT_PATH}"
        logger.debug("CustomHttpService.async_complete | url=%s", url)

        try:
            async with httpx.AsyncClient(headers=self._headers, timeout=chat_req.timeout) as client:
                resp = await client.post(url, json=chat_req.model_dump())
                resp.raise_for_status()
                return self._parse_response(resp.json(), request.model_id)
        except Exception as e:
            logger.error("CustomHttpService.async_complete error: %s", e, exc_info=True)
            return LLMResponse(success=False, error=str(e))

    async def async_stream(self, request: LLMRequest) -> AsyncIterator[str]:
        chat_req = self._to_chat_request(request)
        url = f"{self.base_url}{self.STREAM_PATH}"
        logger.debug("CustomHttpService.async_stream | url=%s", url)

        async with httpx.AsyncClient(headers=self._headers, timeout=chat_req.timeout) as client:
            async with client.stream("POST", url, json=chat_req.model_dump()) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    chunk = self._parse_sse_line(line)
                    if chunk:
                        yield chunk

    # ── SSE 解析 ──────────────────────────────────────────────

    @staticmethod
    def _parse_sse_line(line: str) -> Optional[str]:
        """
        解析 SSE（Server-Sent Events）格式行。
        支持两种格式：
          - 标准 SSE:  data: {"content": "..."}
          - 纯文本流:  直接返回文本内容
        """
        line = line.strip()
        if not line or line.startswith(":"):
            return None
        if line == "data: [DONE]":
            return None
        if line.startswith("data: "):
            payload = line[6:]
            try:
                obj = json.loads(payload)
                return obj.get("answer") or obj.get("content") or obj.get("delta") or obj.get("text") or ""
            except json.JSONDecodeError:
                return payload
        return line

    def health_check(self) -> bool:
        try:
            with httpx.Client(headers=self._headers, timeout=5.0) as client:
                resp = client.get(f"{self.base_url}/health")
                return resp.status_code == 200
        except Exception as e:
            logger.warning("CustomHttpService health check failed: %s", e)
            return False
