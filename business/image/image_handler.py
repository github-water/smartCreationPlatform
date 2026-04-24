"""
图片提示词创作业务处理器
负责：AI 绘画提示词生成场景的参数组装与调用
"""
from typing import Iterator

from config.model_config import model_config
from config.prompt_config import prompt_config
from config.settings import settings
from business.base_handler import BaseHandler, CreationRequest, CreationResult
from services.base_llm_service import LLMRequest
from services.service_factory import ServiceFactory
from tools.file_utils import FileUtils
from tools.logger import get_logger

logger = get_logger(__name__)


class ImageHandler(BaseHandler):
    """AI 绘画提示词生成处理器"""

    @property
    def scene(self) -> str:
        return "image"

    def validate(self, request: CreationRequest) -> str | None:
        scene_desc = request.get("scene", "").strip()
        if not scene_desc:
            return "请输入场景描述"
        return None

    def handle(self, request: CreationRequest) -> CreationResult:
        llm_request = self._build_llm_request(request)
        if llm_request is None:
            return CreationResult.fail("Prompt 模板未找到", self.scene)

        model_id = llm_request.model_id
        service = ServiceFactory.get_by_model_id(model_id)

        logger.info("ImageHandler.handle | model=%s", model_id)

        try:
            llm_resp = service.complete(llm_request)
            if not llm_resp.success or llm_resp.data is None:
                return CreationResult.fail(llm_resp.error or "服务返回异常", self.scene)
            content = llm_resp.data.answer
            output_path = self._save(content, request)
            return CreationResult(
                success=True,
                content=content,
                scene=self.scene,
                model_id=llm_resp.data.model or model_id,
                output_path=str(output_path) if output_path else None,
            )
        except Exception as e:
            logger.error("ImageHandler.handle error: %s", e, exc_info=True)
            return CreationResult.fail(str(e), self.scene)

    def stream_handle(self, request: CreationRequest) -> Iterator[str]:
        llm_request = self._build_llm_request(request, stream=True)
        if llm_request is None:
            yield "⚠️ Prompt 模板未找到"
            return

        model_id = llm_request.model_id
        service = ServiceFactory.get_by_model_id(model_id)

        try:
            for chunk in service.stream(llm_request):
                yield chunk
        except Exception as e:
            logger.error("ImageHandler.stream_handle error: %s", e, exc_info=True)
            yield f"\n\n⚠️ 生成出错：{e}"

    def _build_llm_request(
        self, request: CreationRequest, stream: bool = False
    ) -> LLMRequest | None:
        rendered = prompt_config.render(
            "image_prompt_gen",
            scene=request.get("scene", ""),
            style=request.get("style", "写实风格"),
            tool=request.get("tool", "Stable Diffusion"),
        )
        if rendered is None:
            return None

        model_id = model_config.id_by_display(request.model_display_name) or "gpt-4o-mini"

        return LLMRequest.from_prompt(
            system=rendered["system"],
            user=rendered["user"],
            model_id=model_id,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            stream=stream,
        )

    def _save(self, content: str, request: CreationRequest):
        try:
            path = FileUtils.make_output_path(
                settings.output_dir,
                category="image",
                suffix=".txt",
            )
            FileUtils.write_text(path, content)
            return path
        except Exception as e:
            logger.warning("Failed to save image prompt: %s", e)
            return None
