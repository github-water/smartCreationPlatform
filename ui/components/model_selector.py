"""
可复用组件：模型选择器
UI 层通过此组件统一渲染模型下拉框，不硬编码模型名
"""
import gradio as gr

from config.model_config import model_config


def build_model_selector(
    label: str = "选择模型",
    default: str | None = None,
    scale: int = 1,
) -> gr.Dropdown:
    """
    构建模型选择 Dropdown 组件。

    Args:
        label:   展示标签
        default: 默认选中项（display_name），None 时取第一项
        scale:   Gradio layout scale

    Returns:
        gr.Dropdown 组件实例
    """
    choices = model_config.choices_for_ui()
    value = default if default in choices else (choices[0] if choices else None)

    return gr.Dropdown(
        choices=choices,
        value=value,
        label=label,
        interactive=True,
        scale=scale,
    )
