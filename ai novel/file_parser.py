"""
文件解析模块：支持 TXT、PDF、Word 文件的文本提取
"""
import os
from pathlib import Path


def extract_text_from_file(file_path: str) -> str:
    """
    根据文件扩展名自动选择解析方式，返回纯文本内容。
    支持：.txt, .pdf, .docx, .doc
    """
    ext = Path(file_path).suffix.lower()

    if ext == '.txt':
        return _read_txt(file_path)
    elif ext == '.pdf':
        return _read_pdf(file_path)
    elif ext in ('.docx', '.doc'):
        return _read_docx(file_path)
    else:
        raise ValueError(f"不支持的文件格式：{ext}（支持 .txt, .pdf, .docx）")


def _read_txt(file_path: str) -> str:
    """读取 TXT 文件，自动检测编码"""
    encodings = ['utf-8', 'gbk', 'gb2312', 'utf-16', 'big5', 'latin-1']

    for encoding in encodings:
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                return f.read()
        except (UnicodeDecodeError, UnicodeError):
            continue

    raise ValueError(f"无法识别文件编码：{file_path}")


def _read_pdf(file_path: str) -> str:
    """读取 PDF 文件，提取所有页面的文本"""
    try:
        import pdfplumber
        text_parts = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
        text = '\n\n'.join(text_parts)
        if text.strip():
            return text
    except Exception:
        pass

    # 后备方案：使用 PyPDF2
    try:
        from PyPDF2 import PdfReader
        reader = PdfReader(file_path)
        text_parts = []
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        return '\n\n'.join(text_parts)
    except Exception as e:
        raise ValueError(f"PDF 解析失败：{e}")


def _read_docx(file_path: str) -> str:
    """读取 Word (.docx) 文件"""
    try:
        from docx import Document
        doc = Document(file_path)
        paragraphs = []
        for para in doc.paragraphs:
            if para.text.strip():
                paragraphs.append(para.text)
        return '\n\n'.join(paragraphs)
    except Exception as e:
        raise ValueError(f"Word 文件解析失败：{e}")


def get_supported_extensions() -> list[str]:
    """返回支持的文件扩展名列表"""
    return ['.txt', '.pdf', '.docx', '.doc']
