"""
文章创作业务处理器
只负责：参数组装 → Prompt 渲染 → 调用服务层 → 结果封装
不感知 UI、不直接调用第三方 SDK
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
from tools.text_utils import TextUtils

logger = get_logger(__name__)


class ArticleHandler(BaseHandler):
    """文章创作处理器"""

    @property
    def scene(self) -> str:
        return "article"

    # ── 校验 ──────────────────────────────────────────────

    def validate(self, request: CreationRequest) -> str | None:
        topic = request.get("topic", "").strip()
        if not topic:
            return "请输入文章主题"
        if len(topic) > 200:
            return "主题过长，请控制在 200 字以内"
        return None

    # ── 同步完整调用 ──────────────────────────────────────

    def handle(self, request: CreationRequest) -> CreationResult:
        llm_request = self._build_llm_request(request)
        if llm_request is None:
            return CreationResult.fail("Prompt 模板未找到", self.scene)

        model_id = llm_request.model_id
        service = ServiceFactory.get_by_model_id(model_id)

        logger.info("ArticleHandler.handle | model=%s | topic=%s", model_id, request.get("topic"))

        try:
            logger.info(f"ArticleHandler.handle | start | request={llm_request}")
            llm_resp = service.complete(llm_request)
            logger.info(f"ArticleHandler.handle | end   | response={llm_resp}")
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
            logger.error("ArticleHandler.handle error: %s", e, exc_info=True)
            return CreationResult.fail(str(e), self.scene)

    # ── 流式调用 ──────────────────────────────────────────

    def stream_handle(self, request: CreationRequest) -> Iterator[str]:
        llm_request = self._build_llm_request(request, stream=True)
        if llm_request is None:
            yield "⚠️ Prompt 模板未找到"
            return

        model_id = llm_request.model_id
        service = ServiceFactory.get_by_model_id(model_id)

        logger.info("ArticleHandler.stream_handle | model=%s", model_id)

        try:
            for chunk in service.stream(llm_request):
                yield chunk
        except Exception as e:
            logger.error("ArticleHandler.stream_handle error: %s", e, exc_info=True)
            yield f"\n\n⚠️ 生成出错：{e}"

    # ── 私有辅助 ──────────────────────────────────────────

    def _build_llm_request(
        self, request: CreationRequest, stream: bool = False
    ) -> LLMRequest | None:
        # 路由 Prompt 模板：SEO 场景用专用模板
        prompt_key = "article_seo" if request.get("mode") == "seo" else "article_general"
        rendered = prompt_config.render(
            prompt_key,
            topic=request.get("topic", ""),
            style=request.get("style", "通俗易懂"),
            word_count=request.get("word_count", 800),
            extra=request.get("extra", "无"),
            keywords=request.get("keywords", ""),
            audience=request.get("audience", "大众读者"),
        )
        if rendered is None:
            return None

        model_id = model_config.id_by_display(request.model_display_name)
        if model_id is None:
            model_id = "gpt-4o-mini"  # 兜底默认

        return LLMRequest.from_prompt(
            system=rendered["system"],
            user=rendered["user"],
            model_id=model_id,
            temperature=request.temperature,
            max_tokens=request.max_tokens,
            stream=stream,
        )

    def _save(self, content: str, request: CreationRequest):
        """异步保存生成内容到文件"""
        try:
            path = FileUtils.make_output_path(
                settings.output_dir,
                category="article",
                suffix=".md",
                prefix=f"{request.get('topic', 'article')[:20]}_",
            )
            FileUtils.write_text(path, content)
            return path
        except Exception as e:
            logger.warning("Failed to save article: %s", e)
            return None
