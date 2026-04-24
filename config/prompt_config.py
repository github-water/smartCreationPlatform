"""
Prompt 模板配置 - 所有 system prompt / few-shot 模板集中管理
新增场景只需在此注册，业务层通过 key 获取，互不干扰
"""
from dataclasses import dataclass, field
from typing import Dict, Optional


@dataclass
class PromptTemplate:
    """单条 Prompt 模板"""
    key: str
    system: str
    user_template: str          # 支持 {variable} 占位符
    description: str = ""


class PromptConfig:
    """
    Prompt 注册表
    新增场景：调用 register() 或直接在 _register_defaults() 中添加
    """

    def __init__(self):
        self._registry: Dict[str, PromptTemplate] = {}
        self._register_defaults()

    def _register_defaults(self):
        templates = [
            # ── 文章创作 ──────────────────────────────────
            PromptTemplate(
                key="article_general",
                system=(
                    "你是一名专业内容创作者，擅长撰写结构清晰、逻辑严谨、语言流畅的文章。"
                    "根据用户提供的主题和要求，输出高质量的原创内容。"
                ),
                user_template=(
                    "请根据以下要求撰写一篇文章：\n"
                    "主题：{topic}\n"
                    "风格：{style}\n"
                    "字数要求：{word_count} 字左右\n"
                    "补充要求：{extra}\n"
                ),
                description="通用文章创作",
            ),
            PromptTemplate(
                key="article_seo",
                system=(
                    "你是一名 SEO 内容专家，熟悉搜索引擎优化规则，"
                    "能撰写兼顾可读性与搜索排名的高质量文章。"
                ),
                user_template=(
                    "请撰写一篇 SEO 优化文章：\n"
                    "目标关键词：{keywords}\n"
                    "主题：{topic}\n"
                    "目标受众：{audience}\n"
                    "字数：{word_count} 字左右\n"
                ),
                description="SEO 优化文章",
            ),
            # ── 图片描述 / 提示词 ─────────────────────────
            PromptTemplate(
                key="image_prompt_gen",
                system=(
                    "你是一名专业的 AI 绘画提示词工程师，熟悉 Stable Diffusion、Midjourney 等主流工具的提示词语法。"
                    "根据用户描述，生成精准、详细的英文正向提示词与反向提示词。"
                ),
                user_template=(
                    "请根据以下描述生成绘画提示词：\n"
                    "场景描述：{scene}\n"
                    "风格：{style}\n"
                    "目标工具：{tool}\n"
                ),
                description="AI 绘画提示词生成",
            ),
            # ── 视频脚本 ──────────────────────────────────
            PromptTemplate(
                key="video_script",
                system=(
                    "你是一名经验丰富的短视频脚本策划，擅长为抖音、B站、YouTube 等平台"
                    "创作节奏紧凑、吸引眼球的视频脚本。"
                ),
                user_template=(
                    "请为以下主题创作视频脚本：\n"
                    "主题：{topic}\n"
                    "平台：{platform}\n"
                    "时长：{duration} 秒\n"
                    "目标受众：{audience}\n"
                    "核心卖点：{selling_point}\n"
                ),
                description="短视频脚本创作",
            ),
        ]
        for t in templates:
            self.register(t)

    def register(self, template: PromptTemplate) -> None:
        self._registry[template.key] = template

    def get(self, key: str) -> Optional[PromptTemplate]:
        return self._registry.get(key)

    def render(self, key: str, **kwargs) -> Optional[Dict[str, str]]:
        """
        渲染模板，返回 {"system": ..., "user": ...}
        kwargs 对应 user_template 中的占位符
        """
        tpl = self.get(key)
        if tpl is None:
            return None
        return {
            "system": tpl.system,
            "user": tpl.user_template.format(**kwargs),
        }

    def list_keys(self):
        return list(self._registry.keys())


# 单例
prompt_config = PromptConfig()
