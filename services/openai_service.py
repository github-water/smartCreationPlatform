"""
OpenAI 服务实现 - 兼容所有 OpenAI 协议的接口（包括自定义 base_url）
只依赖配置层和工具层，不感知业务逻辑
"""
from datetime import datetime
from typing import AsyncIterator, Iterator

from openai import AsyncOpenAI, OpenAI

from config.settings import settings
from services.base_llm_service import BaseLLMService, ChatResponseData, LLMRequest, LLMResponse
from tools.logger import get_logger

logger = get_logger(__name__)


class OpenAIService(BaseLLMService):
    """
    支持 OpenAI 及兼容协议的 LLM 服务。

    扩展自定义模型：只需传入不同的 api_key / base_url，
    无需修改此类。
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
    ):
        _key = api_key or settings.openai_api_key
        _url = base_url or settings.openai_base_url

        self._client = OpenAI(api_key=_key, base_url=_url)
        self._async_client = AsyncOpenAI(api_key=_key, base_url=_url)
        logger.info("OpenAIService initialized (base_url=%s)", _url)

    # ── 内部辅助 ──────────────────────────────────────────

    @staticmethod
    def _build_response(
        content: str,
        model_id: str,
        input_tokens: int,
        output_tokens: int,
        finish_reason: str,
        provider: str = "openai",
    ) -> LLMResponse:
        return LLMResponse(
            success=True,
            data=ChatResponseData(
                answer=content,
                question="",
                session_id="",
                timestamp=datetime.now().isoformat(),
                model=model_id,
                provider=provider,
                files=[],
            ),
        )

    # ── 同步 ──────────────────────────────────────────────

    def complete(self, request: LLMRequest) -> LLMResponse:
        logger.debug("complete | model=%s | msgs=%d", request.model_id, len(request.messages))
        try:
            resp = self._client.chat.completions.create(
                model=request.model_id,
                messages=[{"role": m.role, "content": m.content} for m in request.messages],
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                stream=False,
                **request.extra_params,
            )
            choice = resp.choices[0]
            return self._build_response(
                content=choice.message.content or "",
                model_id=resp.model,
                input_tokens=resp.usage.prompt_tokens if resp.usage else 0,
                output_tokens=resp.usage.completion_tokens if resp.usage else 0,
                finish_reason=choice.finish_reason or "stop",
            )
        except Exception as e:
            logger.error("OpenAIService.complete error: %s", e, exc_info=True)
            return LLMResponse(success=False, error=str(e))

    def stream(self, request: LLMRequest) -> Iterator[str]:
        logger.debug("stream | model=%s", request.model_id)
        with self._client.chat.completions.stream(
            model=request.model_id,
            messages=[{"role": m.role, "content": m.content} for m in request.messages],
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            **request.extra_params,
        ) as stream:
            for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    yield delta

    # ─�� 异步 ──────────────────────────────────────────────

    async def async_complete(self, request: LLMRequest) -> LLMResponse:
        logger.debug("async_complete | model=%s", request.model_id)
        try:
            resp = await self._async_client.chat.completions.create(
                model=request.model_id,
                messages=[{"role": m.role, "content": m.content} for m in request.messages],
                temperature=request.temperature,
                max_tokens=request.max_tokens,
                stream=False,
                **request.extra_params,
            )
            choice = resp.choices[0]
            return self._build_response(
                content=choice.message.content or "",
                model_id=resp.model,
                input_tokens=resp.usage.prompt_tokens if resp.usage else 0,
                output_tokens=resp.usage.completion_tokens if resp.usage else 0,
                finish_reason=choice.finish_reason or "stop",
            )
        except Exception as e:
            logger.error("OpenAIService.async_complete error: %s", e, exc_info=True)
            return LLMResponse(success=False, error=str(e))

    async def async_stream(self, request: LLMRequest) -> AsyncIterator[str]:
        logger.debug("async_stream | model=%s", request.model_id)
        async with self._async_client.chat.completions.stream(
            model=request.model_id,
            messages=[{"role": m.role, "content": m.content} for m in request.messages],
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            **request.extra_params,
        ) as stream:
            async for chunk in stream:
                delta = chunk.choices[0].delta.content if chunk.choices else None
                if delta:
                    yield delta

    def health_check(self) -> bool:
        try:
            self._client.models.list()
            return True
        except Exception as e:
            logger.warning("OpenAI health check failed: %s", e)
            return False
