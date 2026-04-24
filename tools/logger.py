"""
日志工具 - 统一日志格式，全局单例管理
"""
import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from typing import Optional

from config.settings import settings

_loggers: dict = {}


def get_logger(name: str, log_file: Optional[str] = None) -> logging.Logger:
    """
    获取具名 logger，相同 name 返回同一实例。

    Args:
        name: 模块名，建议使用 __name__
        log_file: 可选，指定独立日志文件名（默认写入 app.log）
    """
    if name in _loggers:
        return _loggers[name]

    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, settings.log_level.upper(), logging.INFO))
    logger.propagate = False

    formatter = logging.Formatter(settings.log_format)

    # ── 控制台 Handler ────────────────────────────────────
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # ── 文件 Handler（滚动写入）────────────────────────────
    filename = log_file or "app.log"
    file_path = settings.log_dir / filename
    file_handler = RotatingFileHandler(
        file_path,
        maxBytes=10 * 1024 * 1024,  # 10 MB
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    _loggers[name] = logger
    return logger
