"""
文章创作页面 - 纯 UI 组装，不含业务逻辑
通过 CreationRequest 向业务层传参，通过 CreationResult 接收结果
"""
import gradio as gr

from business.article import ArticleHandler
from business.base_handler import CreationRequest
from ui.components.model_selector import build_model_selector
from ui.components.output_box import build_output_box, build_status_bar, format_token_info

_handler = ArticleHandler()


def _on_generate(
    topic: str,
    style: str,
    word_count: int,
    mode: str,
    keywords: str,
    audience: str,
    extra: str,
    model_display: str,
    temperature: float,
    max_tokens: int,
):
    """非流式生成回调"""
    request = CreationRequest(
        scene="article",
        model_display_name=model_display,
        temperature=temperature,
        max_tokens=max_tokens,
        stream=False,
        params=dict(
            topic=topic,
            style=style,
            word_count=word_count,
            mode="seo" if mode == "SEO 优化" else "general",
            keywords=keywords,
            audience=audience,
            extra=extra,
        ),
    )
    result = _handler._safe_handle(request)
    if not result.success:
        return f"⚠️ {result.error}", "", ""
    token_str = format_token_info(result.input_tokens, result.output_tokens)
    save_str = result.output_path or "未保存"
    return result.content, token_str, save_str


def _on_stream(
    topic: str,
    style: str,
    word_count: int,
    mode: str,
    keywords: str,
    audience: str,
    extra: str,
    model_display: str,
    temperature: float,
    max_tokens: int,
):
    """流式生成回调，逐步追加文本"""
    error = _handler.validate(CreationRequest(
        scene="article",
        model_display_name=model_display,
        params=dict(topic=topic),
    ))
    if error:
        yield f"⚠️ {error}"
        return

    request = CreationRequest(
        scene="article",
        model_display_name=model_display,
        temperature=temperature,
        max_tokens=max_tokens,
        stream=True,
        params=dict(
            topic=topic, style=style, word_count=word_count,
            mode="seo" if mode == "SEO 优化" else "general",
            keywords=keywords, audience=audience, extra=extra,
        ),
    )
    accumulated = ""
    for chunk in _handler.stream_handle(request):
        accumulated += chunk
        yield accumulated


def build_article_page() -> gr.Tab:
    with gr.Tab("📝 文章创作") as tab:
        with gr.Row():
            # ── 左侧输入区 ────────────────────────────────
            with gr.Column(scale=1):
                gr.Markdown("### 创作参数")
                topic = gr.Textbox(label="文章主题 *", placeholder="例：人工智能对教育的影响", lines=2)
                mode = gr.Radio(
                    choices=["通用文章", "SEO 优化"],
                    value="通用文章",
                    label="创作模式",
                )
                style = gr.Dropdown(
                    choices=["通俗易懂", "专业严谨", "轻松幽默", "文学感性", "新闻客观"],
                    value="通俗易懂",
                    label="写作风格",
                )
                word_count = gr.Slider(
                    minimum=200, maximum=5000, value=800, step=100,
                    label="目标字数",
                )
                keywords = gr.Textbox(
                    label="SEO 关键词（SEO 模式必填）",
                    placeholder="例：人工智能,教育,未来",
                    visible=False,
                )
                audience = gr.Textbox(label="目标受众", value="大众读者")
                extra = gr.Textbox(label="补充要求", placeholder="可选", lines=2)

                with gr.Accordion("高级参数", open=False):
                    model_dd = build_model_selector()
                    temperature = gr.Slider(0.0, 1.0, value=0.7, step=0.05, label="Temperature")
                    max_tokens = gr.Slider(256, 8192, value=2048, step=256, label="Max Tokens")

                with gr.Row():
                    btn_stream = gr.Button("▶ 流式生成", variant="primary")
                    btn_full = gr.Button("⚡ 完整生成")

            # ── 右侧输出区 ────────────────────────────────
            with gr.Column(scale=1):
                gr.Markdown("### 生成结果")
                output = build_output_box()
                token_info, save_path = build_status_bar()

        # ── SEO 模式联动显示 keyword 框 ──────────────────
        mode.change(
            fn=lambda m: gr.update(visible=(m == "SEO 优化")),
            inputs=mode,
            outputs=keywords,
        )

        # ── 事件绑定 ──────────────────────────────────────
        common_inputs = [
            topic, style, word_count, mode, keywords,
            audience, extra, model_dd, temperature, max_tokens,
        ]

        btn_stream.click(
            fn=_on_stream,
            inputs=common_inputs,
            outputs=output,
        )
        btn_full.click(
            fn=_on_generate,
            inputs=common_inputs,
            outputs=[output, token_info, save_path],
        )

    return tab
