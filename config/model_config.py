"""
AI 模型配置 - 新增模型只需在此添加，无需改动业务代码
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class ModelProfile:
    """单个模型的完整描述"""
    model_id: str           # API 调用时使用的 model 名
    display_name: str       # UI 展示名
    provider: str           # 服务商: openai / anthropic / custom=
    max_tokens: int = 4096
    supports_vision: bool = False
    supports_stream: bool = True
    description: str = ""


@dataclass
class ModelConfig:
    """
    模型注册表 - 所有可用模型的唯一来源
    新增模型：在 _registry 中添加一条记录即可
    """
    _registry: Dict[str, ModelProfile] = field(default_factory=dict)

    def __post_init__(self):
        # ── 内置模型注册 ──────────────────────────────────
        self._register_defaults()

    def _register_defaults(self):
        defaults = [
            ModelProfile(
                model_id="doubao-latest",
                display_name="doubao",
                provider="doubao",
                max_tokens=8192,
                supports_vision=False,
                description="Doubao 多模态旗舰模型",
            ),
            ModelProfile(
                model_id="Qwen3.6-Plus",
                display_name="Qwen3.6-Plus",
                provider="qwen",
                max_tokens=8192,
                supports_vision=True,
                description="Qwen 旗舰模型",
            ),
            # 扩展示例：自定义兼容 OpenAI 协议的模型
            # ModelProfile(
            #     model_id="your-custom-model",
            #     display_name="自定义模型",
            #     provider="custom",
            #     max_tokens=4096,
            # ),
        ]
        for p in defaults:
            self.register(p)

    def register(self, profile: ModelProfile) -> None:
        """注册或覆盖模型"""
        self._registry[profile.model_id] = profile

    def get(self, model_id: str) -> Optional[ModelProfile]:
        return self._registry.get(model_id)

    def list_all(self) -> List[ModelProfile]:
        return list(self._registry.values())

    def choices_for_ui(self) -> List[str]:
        """返回 Gradio Dropdown 可用的选项列表"""
        return [p.display_name for p in self._registry.values()]

    def id_by_display(self, display_name: str) -> Optional[str]:
        for p in self._registry.values():
            if p.display_name == display_name:
                return p.model_id
        return None


# 单例
model_config = ModelConfig()
