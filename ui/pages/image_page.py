"""
图片提示词生成页面
"""
import gradio as gr

from business.image import ImageHandler
from business.base_handler import CreationRequest
from ui.components.model_selector import build_model_selector
from ui.components.output_box import build_output_box, build_status_bar, format_token_info

_handler = ImageHandler()


def _on_generate(
    scene: str,
    style: str,
    tool: str,
    model_display: str,
    temperature: float,
    max_tokens: int,
):
    request = CreationRequest(
        scene="image",
        model_display_name=model_display,
        temperature=temperature,
        max_tokens=max_tokens,
        stream=False,
        params=dict(scene=scene, style=style, tool=tool),
    )
    result = _handler._safe_handle(request)
    if not result.success:
        return f"⚠️ {result.error}", "", ""
    return result.content, format_token_info(result.input_tokens, result.output_tokens), result.output_path or "未保存"


def _on_stream(
    scene: str,
    style: str,
    tool: str,
    model_display: str,
    temperature: float,
    max_tokens: int,
):
    error = _handler.validate(CreationRequest(
        scene="image",
        model_display_name=model_display,
        params=dict(scene=scene),
    ))
    if error:
        yield f"⚠️ {error}"
        return

    request = CreationRequest(
        scene="image",
        model_display_name=model_display,
        temperature=temperature,
        max_tokens=max_tokens,
        stream=True,
        params=dict(scene=scene, style=style, tool=tool),
    )
    accumulated = ""
    for chunk in _handler.stream_handle(request):
        accumulated += chunk
        yield accumulated


def build_image_page() -> gr.Tab:
    with gr.Tab("🎨 图片提示词") as tab:
        with gr.Row():
            with gr.Column(scale=1):
                gr.Markdown("### 创作参数")
                scene = gr.Textbox(
                    label="场景描述 *",
                    placeholder="例：夕阳下奔跑的少女，背景是金色麦田",
                    lines=3,
                )
                style = gr.Dropdown(
                    choices=["写实风格", "动漫风格", "油画风格", "水彩风格", "赛博朋克", "极简主义"],
                    value="写实风格",
                    label="艺术风格",
                )
                tool = gr.Dropdown(
                    choices=["Stable Diffusion", "Midjourney", "DALL-E 3", "通用"],
                    value="Stable Diffusion",
                    label="目标绘画工具",
                )

                with gr.Accordion("高级参数", open=False):
                    model_dd = build_model_selector()
                    temperature = gr.Slider(0.0, 1.0, value=0.8, step=0.05, label="Temperature")
                    max_tokens = gr.Slider(256, 4096, value=1024, step=256, label="Max Tokens")

                with gr.Row():
                    btn_stream = gr.Button("▶ 流式生成", variant="primary")
                    btn_full = gr.Button("⚡ 完整生成")

            with gr.Column(scale=1):
                gr.Markdown("### 生成结果")
                output = build_output_box(label="提示词结果")
                token_info, save_path = build_status_bar()

        common_inputs = [scene, style, tool, model_dd, temperature, max_tokens]

        btn_stream.click(fn=_on_stream, inputs=common_inputs, outputs=output)
        btn_full.click(fn=_on_generate, inputs=common_inputs, outputs=[output, token_info, save_path])

    return tab
