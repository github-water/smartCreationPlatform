"""
全局设置配置 - 所有环境变量、路径、基础参数集中管理
"""
import os
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

from dotenv import load_dotenv

# 项目根目录
BASE_DIR = Path(__file__).parent.parent

# 加载 .env 文件，系统环境变量优先（override=False）
load_dotenv(BASE_DIR / ".env", override=False)


@dataclass
class Settings:
    # ── 应用基础 ──────────────────────────────────────────
    app_name: str = "智创平台"
    app_version: str = "0.1.0"
    debug: bool = os.getenv("DEBUG", "false").lower() == "true"

    # ── 服务器 ────────────────────────────────────────────
    server_host: str = os.getenv("SERVER_HOST", "0.0.0.0")
    server_port: int = int(os.getenv("SERVER_PORT", "7860"))
    share: bool = os.getenv("SHARE", "false").lower() == "true"

    # ── 路径 ──────────────────────────────────────────────
    base_dir: Path = BASE_DIR
    output_dir: Path = BASE_DIR / "outputs"
    log_dir: Path = BASE_DIR / "logs"
    asset_dir: Path = BASE_DIR / "assets"

    # ── AI 服务 ───────────────────────────────────────────
    openai_api_key: Optional[str] = field(default_factory=lambda: os.getenv("OPENAI_API_KEY"))
    openai_base_url: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

    # 可扩展：其他 AI 服务商 key
    anthropic_api_key: Optional[str] = field(default_factory=lambda: os.getenv("ANTHROPIC_API_KEY"))
    custom_api_key: Optional[str] = field(default_factory=lambda: os.getenv("CUSTOM_API_KEY"))
    custom_base_url: Optional[str] = field(default_factory=lambda: os.getenv("CUSTOM_BASE_URL"))

    # ── 日志 ──────────────────────────────────────────────
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_format: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

    def __post_init__(self):
        # 自动创建必要目录
        for d in [self.output_dir, self.log_dir, self.asset_dir]:
            d.mkdir(parents=True, exist_ok=True)


# 单例
settings = Settings()
