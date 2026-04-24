"""
视频脚本创作页面
"""
import gradio as gr

from business.video import VideoHandler
from business.base_handler import CreationRequest
from ui.components.model_selector import build_model_selector
from ui.components.output_box import build_output_box, build_status_bar, format_token_info

_handler = VideoHandler()


def _on_generate(
    topic: str,
    platform: str,
    duration: int,
    audience: str,
    selling_point: str,
    model_display: str,
    temperature: float,
    max_tokens: int,
):
    request = CreationRequest(
        scene="video",
        model_display_name=model_display,
        temperature=temperature,
        max_tokens=max_tokens,
        stream=False,
        params=dict(
            topic=topic,
            platform=platform,
            duration=duration,
            audience=audience,
            selling_point=selling_point,
        ),
    )
    result = _handler._safe_handle(request)
    if not result.success:
        return f"⚠️ {result.error}", "", ""
    return result.content, format_token_info(result.input_tokens, result.output_tokens), result.output_path or "未保存"


def _on_stream(
    topic: str,
    platform: str,
    duration: int,
    audience: str,
    selling_point: str,
    model_display: str,
    temperature: float,
    max_tokens: int,
):
    error = _handler.validate(CreationRequest(
        scene="video",
        model_display_name=model_display,
        params=dict(topic=topic, duration=duration),
    ))
    if error:
        yield f"⚠️ {error}"
        return

    request = CreationRequest(
        scene="video",
        model_display_name=model_display,
        temperature=temperature,
        max_tokens=max_tokens,
        stream=True,
        params=dict(
            topic=topic,
            platform=platform,
            duration=duration,
            audience=audience,
            selling_point=selling_point,
        ),
    )
    accumulated = ""
    for chunk in _handler.stream_handle(request):
        accumulated += chunk
        yield accumulated


def build_video_page() -> gr.Tab:
    with gr.Tab("🎬 视频脚本") as tab:
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### 创作参数")
                topic = gr.Textbox(
                    label="视频主题 *",
                    placeholder="例：10分钟学会番茄炒蛋",
                    lines=2,
                )
                platform = gr.Dropdown(
                    choices=["抖音", "B站", "YouTube", "小红书", "视频号"],
                    value="抖音",
                    label="发布平台",
                )
                duration = gr.Slider(
                    minimum=15, maximum=600, value=60, step=15,
                    label="视频时长（秒）",
                )
                audience = gr.Textbox(label="目标受众", value="大众用户")
                selling_point = gr.Textbox(
                    label="核心卖点 / 亮点",
                    placeholder="例：步骤简单、5分钟即可完成",
                    lines=2,
                )

                with gr.Accordion("高级参数", open=False):
                    model_dd = build_model_selector()
                    temperature = gr.Slider(0.0, 1.0, value=0.75, step=0.05, label="Temperature")
                    max_tokens = gr.Slider(256, 8192, value=2048, step=256, label="Max Tokens")

                with gr.Row():
                    btn_stream = gr.Button("▶ 流式生成", variant="primary")
                    btn_full = gr.Button("⚡ 完整生成")

            with gr.Column(scale=1):
                gr.Markdown("### 生成结果")
                output = build_output_box(label="视频脚本")
                token_info, save_path = build_status_bar()

        common_inputs = [topic, platform, duration, audience, selling_point, model_dd, temperature, max_tokens]

        btn_stream.click(fn=_on_stream, inputs=common_inputs, outputs=output)
        btn_full.click(fn=_on_generate, inputs=common_inputs, outputs=[output, token_info, save_path])

    return tab
