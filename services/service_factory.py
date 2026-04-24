"""
服务工厂 - 统一创建和缓存 LLM 服务实例
业务层通过工厂获取服务，不直接 import 具体实现类
新增服务商：在 _registry 中注册一行工厂函数即可
"""
from typing import Callable, Dict, Optional, Type

from config.model_config import model_config
from services.base_llm_service import BaseLLMService
from tools.logger import get_logger

logger = get_logger(__name__)

# 工厂函数类型：无参可调用，返回 BaseLLMService 实例
ProviderFactory = Callable[[], BaseLLMService]


class ServiceFactory:
    """
    LLM 服务工厂（单例池）

    注册表存储工厂函数（而非类），每个 provider 可自定义实例化参数。

    用法:
        svc = ServiceFactory.get("openai")
        svc = ServiceFactory.get("qwen")

    注册自定义服务:
        ServiceFactory.register_provider(
            "my_provider",
            lambda: MyService(provider="my_provider", base_url="http://...")
        )
    """

    # provider_name -> 工厂函数
    _registry: Dict[str, ProviderFactory] = {}
    # provider_name -> 已实例化的服务（懒加载缓存）
    _instances: Dict[str, BaseLLMService] = {}

    @classmethod
    def _bootstrap(cls) -> None:
        """延迟导入，避免循环依赖；首次调用时执行一次"""
        if cls._registry:
            return

        from services.openai_service import OpenAIService
        from services.custom_http_service import CustomHttpService

        # OpenAI：直接实例化，从 settings 自动读取 key/url
        cls._registry["openai"] = lambda: OpenAIService()

        # 自定义 HTTP 服务：每个 provider 传入各自的标识
        cls._registry["qwen"] = lambda: CustomHttpService(provider="qwen")
        cls._registry["doubao"] = lambda: CustomHttpService(provider="doubao")

        # 扩展示例：
        # from services.anthropic_service import AnthropicService
        # cls._registry["anthropic"] = lambda: AnthropicService()

        logger.debug("ServiceFactory bootstrapped: %s", list(cls._registry.keys()))

    @classmethod
    def register_provider(cls, name: str, factory: ProviderFactory) -> None:
        """
        运行时动态注册新服务商。

        Args:
            name:    provider 名称，与 ModelProfile.provider 对应
            factory: 无参工厂函数，返回 BaseLLMService 实例
                     示例: lambda: CustomHttpService(provider="my_llm", base_url="http://...")
        """
        cls._registry[name] = factory
        # 若已有旧实例，清除以便下次重新创建
        cls._instances.pop(name, None)
        logger.info("Registered LLM provider: %s", name)

    @classmethod
    def get(cls, provider: str = "openai") -> BaseLLMService:
        """
        获取服务实例（懒加载单例）。

        Args:
            provider: 服务商名称，与 _registry key 对应
        """
        cls._bootstrap()

        if provider not in cls._instances:
            if provider not in cls._registry:
                raise ValueError(
                    f"Unknown LLM provider: '{provider}'. "
                    f"Available: {list(cls._registry.keys())}"
                )
            cls._instances[provider] = cls._registry[provider]()
            logger.info("Created LLM service instance: %s", provider)

        return cls._instances[provider]

    @classmethod
    def get_by_model_id(cls, model_id: str) -> BaseLLMService:
        """根据 model_id 自动路由到对应服务商"""
        profile = model_config.get(model_id)
        if profile is None:
            raise ValueError(f"Model '{model_id}' not found in ModelConfig registry.")
        return cls.get(profile.provider)

    @classmethod
    def available_providers(cls) -> list[str]:
        cls._bootstrap()
        return list(cls._registry.keys())

    @classmethod
    def reset(cls) -> None:
        """清空实例缓存（测试用）"""
        cls._instances.clear()
