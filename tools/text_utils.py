"""
文本工具 - 字数统计、清洗、截断、格式化等纯文本操作
无任何外部依赖，可在任意层安全调用
"""
import re
import unicodedata
from typing import List, Optional


class TextUtils:
    """静态工具类，无需实例化"""

    # ── 统计 ──────────────────────────────────────────────

    @staticmethod
    def count_words(text: str) -> int:
        """中英文混合字数统计：中文按字符计，英文按单词计"""
        chinese = len(re.findall(r"[\u4e00-\u9fff]", text))
        english_words = len(re.findall(r"\b[a-zA-Z]+\b", text))
        return chinese + english_words

    @staticmethod
    def count_chars(text: str, exclude_spaces: bool = False) -> int:
        if exclude_spaces:
            text = re.sub(r"\s", "", text)
        return len(text)

    # ── 清洗 ──────────────────────────────────────────────

    @staticmethod
    def clean(text: str) -> str:
        """去除多余空白、规范化 Unicode"""
        text = unicodedata.normalize("NFKC", text)
        text = re.sub(r"\r\n|\r", "\n", text)       # 统一换行符
        text = re.sub(r"[ \t]+", " ", text)          # 多空格合并
        text = re.sub(r"\n{3,}", "\n\n", text)       # 多空行合并
        return text.strip()

    @staticmethod
    def remove_markdown(text: str) -> str:
        """移除常见 Markdown 标记，保留纯文本"""
        text = re.sub(r"#{1,6}\s+", "", text)        # 标题
        text = re.sub(r"\*{1,2}(.+?)\*{1,2}", r"\1", text)   # 粗/斜体
        text = re.sub(r"`{1,3}(.+?)`{1,3}", r"\1", text)     # 代码
        text = re.sub(r"!\[.*?\]\(.*?\)", "", text)  # 图片
        text = re.sub(r"\[(.+?)\]\(.*?\)", r"\1", text)      # 链接
        text = re.sub(r"^\s*[-*+]\s+", "", text, flags=re.MULTILINE)  # 列表
        return text.strip()

    # ── 截断 ──────────────────────────────────────────────

    @staticmethod
    def truncate(text: str, max_chars: int, ellipsis: str = "...") -> str:
        """按字符数截断，中英文均适用"""
        if len(text) <= max_chars:
            return text
        return text[: max_chars - len(ellipsis)] + ellipsis

    @staticmethod
    def truncate_by_tokens(text: str, max_tokens: int, chars_per_token: float = 1.5) -> str:
        """粗略按 token 估算截断（无需 tokenizer 依赖）"""
        max_chars = int(max_tokens * chars_per_token)
        return TextUtils.truncate(text, max_chars)

    # ── 分割 ──────────────────────────────────────────────

    @staticmethod
    def split_paragraphs(text: str) -> List[str]:
        """按空行分割段落"""
        return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]

    @staticmethod
    def split_sentences(text: str) -> List[str]:
        """简单中英文句子分割"""
        parts = re.split(r"(?<=[。！？.!?])\s*", text)
        return [s.strip() for s in parts if s.strip()]

    # ── 格式化 ────────────────────────────────────────────

    @staticmethod
    def to_display_summary(text: str, max_chars: int = 200) -> str:
        """生成适合 UI 展示的摘要：清洗 + 截断"""
        cleaned = TextUtils.clean(TextUtils.remove_markdown(text))
        return TextUtils.truncate(cleaned, max_chars)

    @staticmethod
    def extract_title(text: str) -> Optional[str]:
        """尝试从文本中提取第一行作为标题"""
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if not lines:
            return None
        title = re.sub(r"^#{1,6}\s*", "", lines[0])
        return title or None

    @staticmethod
    def wrap_code_block(code: str, lang: str = "") -> str:
        return f"```{lang}\n{code}\n```"
