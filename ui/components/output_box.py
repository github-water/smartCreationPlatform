"""
可复用组件：输出展示区
统一封装结果展示、token 统计、保存路径提示
"""
import gradio as gr
from typing import Tuple


def build_output_box(
    label: str = "生成结果",
    lines: int = 20,
) -> gr.Textbox:
    """
    构建输出文本框组件。

    Returns:
        gr.Textbox 组件实例
    """
    return gr.Textbox(
        label=label,
        lines=lines,
        interactive=False,
        placeholder="生成结果将显示在此处...",
    )


def build_status_bar() -> Tuple[gr.Textbox, gr.Textbox]:
    """
    构建状态栏：token 消耗 + 文件保存路径。

    Returns:
        (token_info, save_path) 两个只读文本框
    """
    with gr.Row():
        token_info = gr.Textbox(
            label="Token 消耗",
            interactive=False,
            scale=1,
            placeholder="输入 / 输出 token 数",
        )
        save_path = gr.Textbox(
            label="已保存至",
            interactive=False,
            scale=2,
            placeholder="文件保存路径",
        )
    return token_info, save_path


def format_token_info(input_tokens: int, output_tokens: int) -> str:
    total = input_tokens + output_tokens
    return f"输入: {input_tokens} | 输出: {output_tokens} | 合计: {total}"
