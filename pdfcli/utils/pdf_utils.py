"""PDF核心工具函数"""
import os
import io
import sys
from typing import List, Tuple, Optional, Dict, Any

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

try:
    import pikepdf
except ImportError:
    pikepdf = None


def open_pdf_mupdf(path: str):
    """用PyMuPDF打开PDF"""
    if fitz is None:
        raise ImportError("需要安装 PyMuPDF: pip install PyMuPDF")
    return fitz.open(path)


def open_pdf_pike(path: str):
    """用pikepdf打开PDF（底层结构操作）"""
    if pikepdf is None:
        raise ImportError("需要安装 pikepdf: pip install pikepdf")
    return pikepdf.open(path)


def get_pdf_info(path: str) -> Dict[str, Any]:
    """获取PDF基本信息"""
    info = {'path': path, 'size': os.path.getsize(path)}
    try:
        doc = open_pdf_mupdf(path)
        info['pages'] = len(doc)
        info['encrypted'] = doc.is_encrypted
        meta = doc.metadata or {}
        info['title'] = meta.get('title', '')
        info['author'] = meta.get('author', '')
        info['subject'] = meta.get('subject', '')
        info['creator'] = meta.get('creator', '')
        info['producer'] = meta.get('producer', '')
        info['creation_date'] = meta.get('creationDate', '')
        info['mod_date'] = meta.get('modDate', '')
        # 页面尺寸（第一页）
        if len(doc) > 0:
            rect = doc[0].rect
            info['first_page_width'] = rect.width
            info['first_page_height'] = rect.height
        doc.close()
    except Exception as e:
        info['error'] = str(e)
    return info


def merge_pdfs(input_paths: List[str], output_path: str,
               page_ranges: List[Tuple[int, int]] = None) -> str:
    """合并多个PDF"""
    doc = fitz.open()
    for i, path in enumerate(input_paths):
        src = fitz.open(path)
        if page_ranges and i < len(page_ranges):
            start, end = page_ranges[i]
            doc.insert_pdf(src, from_page=start, to_page=end)
        else:
            doc.insert_pdf(src)
        src.close()
    doc.save(output_path)
    doc.close()
    return output_path


def parse_page_range(page_str: str, total_pages: int) -> List[int]:
    """解析页码范围字符串
    支持: '1-5', '1,3,5', '1-3,7,10-12', 'odd', 'even', 'all'
    """
    page_str = page_str.strip().lower()
    if page_str in ('all', '*'):
        return list(range(total_pages))
    if page_str == 'odd':
        return list(range(0, total_pages, 2))  # 0-indexed的奇数页
    if page_str == 'even':
        return list(range(1, total_pages, 2))  # 0-indexed的偶数页

    pages = set()
    for part in page_str.split(','):
        part = part.strip()
        if '-' in part:
            start, end = part.split('-', 1)
            start = max(0, int(start) - 1)  # 转为0-indexed
            end = min(total_pages, int(end))  # int(end)本身就是1-indexed
            pages.update(range(start, end))
        else:
            idx = int(part) - 1
            if 0 <= idx < total_pages:
                pages.add(idx)
    return sorted(pages)


def parse_page_range_1based(page_str: str, total_pages: int) -> List[int]:
    """解析页码，返回1-based页码列表"""
    indices = parse_page_range(page_str, total_pages)
    return [i + 1 for i in indices]


def check_pdf_readable(path: str) -> bool:
    """检查PDF是否可读取"""
    try:
        doc = fitz.open(path)
        doc.close()
        return True
    except Exception:
        return False


def get_page_dimensions(path: str) -> List[Tuple[float, float]]:
    """获取所有页面尺寸（宽,高）- 单位pt"""
    doc = fitz.open(path)
    dims = [(page.rect.width, page.rect.height) for page in doc]
    doc.close()
    return dims
