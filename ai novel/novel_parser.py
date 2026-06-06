"""
小说文本解析器：自动识别章节结构并切分
"""
import re
from dataclasses import dataclass


@dataclass
class Chapter:
    """章节数据"""
    number: int
    title: str
    content: str


def detect_chapter_pattern(text: str) -> re.Pattern:
    """
    自动检测章节标题格式，支持常见中文/英文小说格式：
    - 第一章 / 第1章 / 第一回
    - Chapter 1 / CHAPTER 1
    - 【第一章】
    - 自定义数字编号：1. / 1、
    """
    patterns = [
        # 第X章/第X回/第X节（中文数字或阿拉伯数字）
        re.compile(
            r'^[【\[]?第[一二三四五六七八九十百千万\d]+[章回节卷][】\]]?\s*.*$',
            re.MULTILINE
        ),
        # Chapter X / CHAPTER X
        re.compile(
            r'^Chapter\s+\d+.*$',
            re.MULTILINE | re.IGNORECASE
        ),
        # 数字编号：1. 或 1、
        re.compile(
            r'^\d+[.、]\s*.+$',
            re.MULTILINE
        ),
    ]

    for pattern in patterns:
        matches = pattern.findall(text)
        if len(matches) >= 3:  # 至少匹配到 3 个章节
            return pattern

    return None


def parse_novel(text: str) -> list[Chapter]:
    """
    解析小说文本，返回章节列表。
    至少需要 3 个章节才能继续处理。
    """
    pattern = detect_chapter_pattern(text)

    if pattern is None:
        # 尝试按空行分段作为后备方案
        return _split_by_separator(text)

    # 查找所有章节标题的位置
    matches = list(pattern.finditer(text))

    if len(matches) < 3:
        raise ValueError(
            f"检测到的章节数不足 3 个（仅找到 {len(matches)} 个），"
            "请检查小说格式是否包含清晰的章节标题。"
        )

    chapters = []
    for i, match in enumerate(matches):
        title = match.group().strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        content = text[start:end].strip()

        chapters.append(Chapter(
            number=i + 1,
            title=title,
            content=content
        ))

    return chapters


def _split_by_separator(text: str) -> list[Chapter]:
    """
    后备方案：当无法检测章节格式时，按分隔符或固定长度切分。
    """
    # 按连续空行切分
    sections = re.split(r'\n{3,}', text)
    sections = [s.strip() for s in sections if s.strip()]

    if len(sections) < 3:
        # 如果段落不足，按固定字数切分（每 2000 字一章）
        chunk_size = 2000
        sections = []
        for i in range(0, len(text), chunk_size):
            chunk = text[i:i + chunk_size].strip()
            if chunk:
                sections.append(chunk)

    if len(sections) < 3:
        raise ValueError(
            "无法将文本切分为至少 3 个章节。"
            "请确保小说包含章节标题，或文本长度足够。"
        )

    chapters = []
    for i, section in enumerate(sections):
        # 取第一行作为标题
        lines = section.split('\n', 1)
        title = lines[0][:50] if lines else f"段落 {i + 1}"
        content = lines[1].strip() if len(lines) > 1 else section

        chapters.append(Chapter(
            number=i + 1,
            title=title,
            content=content
        ))

    return chapters


def load_novel_file(file_path: str) -> str:
    """读取小说文件，自动检测编码"""
    encodings = ['utf-8', 'gbk', 'gb2312', 'utf-16', 'big5']

    for encoding in encodings:
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue

    raise ValueError(f"无法识别文件编码：{file_path}")
