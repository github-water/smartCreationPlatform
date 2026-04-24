"""
LLM 服务抽象基类 - 定义统一接口契约
所有具体 LLM 服务必须继承此类并实现抽象方法
业务层只依赖此抽象，不感知具体实现
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import AsyncIterator, Dict, Iterator, List, Optional

from pydantic import BaseModel


@dataclass
class Message:
    """标准消息结构"""
    role: str   # system / user / assistant
    content: str


@dataclass
class LLMRequest:
    """统一请求结构"""
    messages: List[Message]
    model_id: str
    temperature: float = 0.7
    max_tokens: int = 2048
    stream: bool = False
    extra_params: Dict = field(default_factory=dict)

    @classmethod
    def from_prompt(
        cls,
        system: str,
        user: str,
        model_id: str,
        **kwargs,
    ) -> "LLMRequest":
        """快捷构造：system + user 两条消息"""
        return cls(
            messages=[
                Message(role="system", content=system),
                Message(role="user", content=user),
            ],
            model_id=model_id,
            **kwargs,
        )

class ChatResponseData(BaseModel):
    """对话响应数据"""
    answer: str
    files: List[str] = []
    question: str
    session_id: str
    timestamp: str
    model: str
    provider: str


class LLMResponse(BaseModel):
    """对话响应体"""
    success: bool
    data:Optional[ChatResponseData] = None
    error: Optional[str] = None


class BaseLLMService(ABC):
    """
    LLM 服务抽象基类

    扩展新服务商：
        1. 继承 BaseLLMService
        2. 实现 complete() 和 stream() 两个抽象方法
        3. 在 ServiceFactory 中注册
    """

    @abstractmethod
    def complete(self, request: LLMRequest) -> LLMResponse:
        """同步调用，返回完整响应"""
        ...

    @abstractmethod
    def stream(self, request: LLMRequest) -> Iterator[str]:
        """同步流式调用，逐 chunk yield 文本片段"""
        ...

    @abstractmethod
    async def async_complete(self, request: LLMRequest) -> LLMResponse:
        """异步调用，返回完整响应"""
        ...

    @abstractmethod
    async def async_stream(self, request: LLMRequest) -> AsyncIterator[str]:
        """异步流式调用，逐 chunk yield 文本片段"""
        ...

    def health_check(self) -> bool:
        """服务健康检查，子类可覆盖"""
        return True
