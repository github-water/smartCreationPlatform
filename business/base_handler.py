"""
业务处理器抽象基类 - 定义所有创作场景的统一契约
UI 层只依赖此基类，不感知具体业务实现
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Iterator, Optional


@dataclass
class CreationRequest:
    """
    统一创作请求结构
    各场景通过 params 字典传入场景特定参数
    """
    scene: str                          # 场景标识，如 article / image / video
    model_display_name: str             # UI 选择的模型展示名
    params: Dict[str, Any] = field(default_factory=dict)
    stream: bool = True
    temperature: float = 0.7
    max_tokens: int = 2048

    def get(self, key: str, default: Any = None) -> Any:
        return self.params.get(key, default)


@dataclass
class CreationResult:
    """
    统一创作结果结构
    """
    success: bool
    content: str = ""
    scene: str = ""
    model_id: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    output_path: Optional[str] = None   # 若已保存到文件，填写路径
    error: Optional[str] = None
    metadata:Dict[str, Any] = field(default_factory=dict)

    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens

    @classmethod
    def fail(cls, error: str, scene: str = "") -> "CreationResult":
        return cls(success=False, error=error, scene=scene)


class BaseHandler(ABC):
    """
    创作业务处理器抽象基类

    新增场景：
        1. 继承 BaseHandler
        2. 实现 handle() 和 stream_handle() 两个抽象方法
        3. 在对应子模块的 __init__.py 中导出
        4. 在 UI 层注册到对应页面

    层间约束：
        - 只能调用 services 层，禁止直接调用 tools 层网络功能
        - 不感知 Gradio / UI 细节
        - 所有配置通过 config 层获取
    """

    @property
    @abstractmethod
    def scene(self) -> str:
        """场景标识符，需唯一"""
        ...

    @abstractmethod
    def handle(self, request: CreationRequest) -> CreationResult:
        """同步处理，返回完整结果"""
        ...

    @abstractmethod
    def stream_handle(self, request: CreationRequest) -> Iterator[str]:
        """
        流式处理，逐 chunk yield 文本片段。
        UI 层通过 generator 实现流式展示。
        """
        ...

    def validate(self, request: CreationRequest) -> Optional[str]:
        """
        参数校验钩子，返回 None 表示通过，返回字符串表示错误信息。
        子类可覆盖以添加场景特定校验。
        """
        return None

    def _safe_handle(self, request: CreationRequest) -> CreationResult:
        """带异常捕获的 handle 包装，供子类调用"""
        error = self.validate(request)
        if error:
            return CreationResult.fail(error, self.scene)
        try:
            return self.handle(request)
        except Exception as e:
            return CreationResult.fail(str(e), self.scene)
