"""文件操作工具函数"""
import os
import glob
import shutil
from pathlib import Path
from typing import List, Optional


def ensure_dir(path: str) -> str:
    """确保目录存在，不存在则创建"""
    os.makedirs(path, exist_ok=True)
    return path


def get_pdf_files(directory: str, recursive: bool = False) -> List[str]:
    """获取目录下所有PDF文件"""
    if recursive:
        pattern = os.path.join(directory, '**', '*.pdf')
        return sorted(glob.glob(pattern, recursive=True))
    else:
        pattern = os.path.join(directory, '*.pdf')
        return sorted(glob.glob(pattern))


def validate_pdf(path: str) -> bool:
    """验证文件是否为有效PDF"""
    if not os.path.exists(path):
        return False
    try:
        with open(path, 'rb') as f:
            header = f.read(5)
            return header == b'%PDF-'
    except Exception:
        return False


def safe_output_path(output: str, input_path: str, suffix: str = '') -> str:
    """安全生成输出路径，避免覆盖"""
    if output:
        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        return output
    base, ext = os.path.splitext(input_path)
    return f"{base}{suffix}{ext}"


def generate_output_path(input_path: str, output_dir: str = None,
                         suffix: str = '', ext: str = None,
                         template: str = None) -> str:
    """根据模板生成输出文件路径"""
    base = os.path.basename(input_path)
    name, original_ext = os.path.splitext(base)
    if ext is None:
        ext = original_ext
    if template:
        name = template.replace('{name}', name).replace('{ext}', ext)
    else:
        name = f"{name}{suffix}{ext}"
    if output_dir:
        ensure_dir(output_dir)
        return os.path.join(output_dir, name)
    return os.path.join(os.path.dirname(input_path), name)


def get_file_size_str(path: str) -> str:
    """获取人类可读的文件大小"""
    size = os.path.getsize(path)
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return f"{size:.1f}{unit}"
        size /= 1024
    return f"{size:.1f}TB"


def backup_file(path: str) -> str:
    """备份文件，返回备份路径"""
    backup = f"{path}.bak"
    if os.path.exists(backup):
        os.remove(backup)
    shutil.copy2(path, backup)
    return backup
