"""
入口层 - 唯一允许启动 Gradio server 的文件
职责：组装所有页面 → 构建 Blocks → 启动服务
不包含任何业务逻辑
"""
import gradio as gr

from config.settings import settings
from tools.logger import get_logger
from ui.pages.article_page import build_article_page
from ui.pages.image_page import build_image_page
from ui.pages.video_page import build_video_page

logger = get_logger(__name__)


def build_app() -> gr.Blocks:
    """构建完整 Gradio 应用"""
    with gr.Blocks(title=settings.app_name) as app:
        # ── 页头 ──────────────────────────────────────────
        gr.Markdown(
            f"""
            # 🚀 {settings.app_name}
            > AI 驱动的智能内容创作平台 · v{settings.app_version}
            """,
        )

        # ── 页面标签页 ────────────────────────────────────
        build_article_page()
        build_image_page()
        build_video_page()

        # ── 页脚 ──────────────────────────────────────────
        gr.Markdown(
            "---\n"
            "💡 **使用提示**：填写参数后点击「流式生成」可实时查看输出；"
            "「完整生成」等待全部内容后一次性返回并自动保存。",
            elem_id="footer-tip",
        )

    return app


def main():
    logger.info(
        "Starting %s v%s on %s:%d",
        settings.app_name,
        settings.app_version,
        settings.server_host,
        settings.server_port,
    )
    app = build_app()
    app.launch(
        server_name=settings.server_host,
        server_port=settings.server_port,
        share=settings.share,
        show_error=settings.debug,
        theme=gr.themes.Soft(),
        css=".gradio-container { max-width: 1200px; margin: auto; } footer { display: none !important; }",
    )


if __name__ == "__main__":
    main()
