"""
文件工具 - 统一文件读写、路径管理、输出保存
"""
import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, Union

from tools.logger import get_logger

logger = get_logger(__name__)


class FileUtils:
    """静态工具类，无需实例化"""

    # ── 读写 ──────────────────────────────────────────────

    @staticmethod
    def read_text(path: Union[str, Path], encoding: str = "utf-8") -> str:
        path = Path(path)
        logger.debug("Reading text: %s", path)
        return path.read_text(encoding=encoding)

    @staticmethod
    def write_text(path: Union[str, Path], content: str, encoding: str = "utf-8") -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding=encoding)
        logger.debug("Written text: %s (%d chars)", path, len(content))
        return path

    @staticmethod
    def read_json(path: Union[str, Path]) -> Any:
        path = Path(path)
        with path.open("r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def write_json(path: Union[str, Path], data:Any, indent: int = 2) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=indent)
        logger.debug("Written JSON: %s", path)
        return path

    # ── 输出文件管理 ──────────────────────────────────────

    @staticmethod
    def make_output_path(
        base_dir: Union[str, Path],
        category: str,
        suffix: str = ".txt",
        prefix: str = "",
    ) -> Path:
        """
        生成带时间戳的输出路径，确保不重名。
        例如: outputs/article/20240424_143022_a1b2c3.txt
        """
        base_dir = Path(base_dir)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        uid = uuid.uuid4().hex[:6]
        filename = f"{prefix}{timestamp}_{uid}{suffix}"
        out_dir = base_dir / category
        out_dir.mkdir(parents=True, exist_ok=True)
        return out_dir / filename

    @staticmethod
    def ensure_dir(path: Union[str, Path]) -> Path:
        path = Path(path)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @staticmethod
    def list_files(
        directory: Union[str, Path],
        pattern: str = "*",
        recursive: bool = False,
    ) -> list[Path]:
        directory = Path(directory)
        if not directory.exists():
            return []
        glob_fn = directory.rglob if recursive else directory.glob
        return sorted(glob_fn(pattern))

    @staticmethod
    def safe_delete(path: Union[str, Path]) -> bool:
        """删除文件，不存在时静默跳过，返回是否成功删除"""
        path = Path(path)
        if path.exists():
            path.unlink()
            logger.debug("Deleted: %s", path)
            return True
        return False

    @staticmethod
    def get_size_kb(path: Union[str, Path]) -> Optional[float]:
        path = Path(path)
        if path.exists():
            return round(path.stat().st_size / 1024, 2)
        return None
