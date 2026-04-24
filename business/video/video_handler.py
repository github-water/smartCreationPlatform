"""
视频脚本创作业务处理器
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


class VideoHandler(BaseHandler):
    """视频脚本创作处理器"""

    @property
    def scene(self) -> str:
        return "video"

    def validate(self, request: CreationRequest) -> str | None:
        topic = request.get("topic", "").strip()
        if not topic:
            return "请输入视频主题"
        duration = request.get("duration", 0)
        if not isinstance(duration, (int, float)) or duration <= 0:
            return "请输入有效的视频时长（秒）"
        return None

    def handle(self, request: CreationRequest) -> CreationResult:
        llm_request = self._build_llm_request(request)
        if llm_request is None:
            return CreationResult.fail("Prompt 模板未找到", self.scene)

        model_id = llm_request.model_id
        service = ServiceFactory.get_by_model_id(model_id)

        logger.info("VideoHandler.handle | model=%s | topic=%s", model_id, request.get("topic"))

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
            logger.error("VideoHandler.handle error: %s", e, exc_info=True)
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
            logger.error("VideoHandler.stream_handle error: %s", e, exc_info=True)
            yield f"\n\n⚠️ 生成出错：{e}"

    def _build_llm_request(
        self, request: CreationRequest, stream: bool = False
    ) -> LLMRequest | None:
        rendered = prompt_config.render(
            "video_script",
            topic=request.get("topic", ""),
            platform=request.get("platform", "抖音"),
            duration=request.get("duration", 60),
            audience=request.get("audience", "大众用户"),
            selling_point=request.get("selling_point", ""),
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
                category="video",
                suffix=".md",
                prefix=f"{request.get('topic', 'video')[:20]}_",
            )
            FileUtils.write_text(path, content)
            return path
        except Exception as e:
            logger.warning("Failed to save video script: %s", e)
            return None
