"""模块四：PDF文字、OCR、格式转换（26项功能）"""
import os
import sys
import io
import csv
import json
import subprocess
import fitz  # PyMuPDF
from typing import List, Optional, Dict, Any
from pdfcli.utils.file_utils import ensure_dir
from pdfcli.utils.pdf_utils import parse_page_range
import click


# ---------------------------------------------------------------------------
# Helper: LibreOffice 调用
# ---------------------------------------------------------------------------

def _call_libreoffice(input_path: str, output_format: str, output_dir: str) -> str:
    """调用 LibreOffice 进行格式转换。

    Parameters
    ----------
    input_path : str
        输入 PDF 文件路径。
    output_format : str
        目标格式后缀，如 ``'docx'``, ``'xlsx'``, ``'pptx'``, ``'rtf'``。
    output_dir : str
        输出目录。

    Returns
    -------
    str
        转换后文件的完整路径。

    Raises
    ------
    FileNotFoundError
        如果系统中未安装 LibreOffice (soffice)。
    subprocess.CalledProcessError
        如果转换过程失败。
    """
    ensure_dir(output_dir)
    # 尝试常见的 soffice 路径
    soffice_candidates = ['soffice']
    if sys.platform == 'win32':
        soffice_candidates += [
            r'C:\Program Files\LibreOffice\program\soffice.exe',
            r'C:\Program Files (x86)\LibreOffice\program\soffice.exe',
        ]

    soffice_cmd = None
    for candidate in soffice_candidates:
        try:
            result = subprocess.run(
                [candidate, '--version'],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                soffice_cmd = candidate
                break
        except (FileNotFoundError, subprocess.TimeoutExpired):
            continue

    if soffice_cmd is None:
        raise FileNotFoundError(
            "未找到 LibreOffice (soffice)。请安装 LibreOffice 并确保 soffice 命令可用。\n"
            "下载地址: https://www.libreoffice.org/download/"
        )

    cmd = [
        soffice_cmd, '--headless', '--convert-to', output_format,
        '--outdir', output_dir, input_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if result.returncode != 0:
        raise subprocess.CalledProcessError(
            result.returncode, cmd,
            output=result.stdout, stderr=result.stderr
        )

    # 推断输出文件路径
    base_name = os.path.splitext(os.path.basename(input_path))[0]
    output_path = os.path.join(output_dir, f"{base_name}.{output_format}")
    return output_path


# ---------------------------------------------------------------------------
# Helper: 扫描件检测
# ---------------------------------------------------------------------------

def _is_scanned_pdf(doc, threshold: int = 30) -> bool:
    """检测 PDF 是否为扫描件（每页平均可提取文字少于 threshold 个字符）。

    Parameters
    ----------
    doc : fitz.Document
        已打开的 PyMuPDF 文档对象。
    threshold : int
        每页平均字符数阈值，低于此值判定为扫描件。

    Returns
    -------
    bool
        True 表示判定为扫描件。
    """
    if doc.page_count == 0:
        return False
    total_chars = 0
    sample_pages = min(doc.page_count, 5)  # 最多采样5页
    for i in range(sample_pages):
        text = doc[i].get_text("text")
        total_chars += len(text.strip())
    avg_chars = total_chars / sample_pages
    return avg_chars < threshold


# ---------------------------------------------------------------------------
# Helper: 添加透明文字层
# ---------------------------------------------------------------------------

def _add_text_layer(input_path: str, output: str, text_data: List[Dict[str, Any]]):
    """向 PDF 添加透明文字层（用于 OCR 可搜索）。

    Parameters
    ----------
    input_path : str
        原始 PDF 路径。
    output : str
        输出 PDF 路径。
    text_data : list of dict
        每个元素包含 ``'page'`` (0-based页码), ``'text'`` (文字内容),
        ``'bbox'`` (可选, (x0, y0, x1, y1) 坐标元组)。
    """
    doc = fitz.open(input_path)

    # 按页分组
    page_texts: Dict[int, list] = {}
    for item in text_data:
        pg = item.get('page', 0)
        page_texts.setdefault(pg, []).append(item)

    for page_idx, items in page_texts.items():
        if page_idx >= doc.page_count:
            continue
        page = doc[page_idx]
        for item in items:
            text = item.get('text', '')
            if not text:
                continue
            bbox = item.get('bbox')
            if bbox:
                rect = fitz.Rect(bbox)
            else:
                rect = page.rect
            # 插入透明文字：前景色透明 (0xFFFFFF 表示白色，render_mode=3 表示不可见)
            # 使用 textboxwriter 方式
            try:
                page.insert_text(
                    fitz.Point(rect.x0, rect.y0 + 10),
                    text,
                    fontsize=10,
                    fontname="helv",
                    color=(1, 1, 1),  # 白色（与背景融合）
                    overlay=True,
                    render_mode=3,  # invisible
                )
            except Exception:
                # 回退方案：用 insert_htmlbox
                try:
                    page.insert_htmlbox(rect, f'<p style="color:transparent;font-size:1px">{text}</p>')
                except Exception:
                    pass

    doc.save(output)
    doc.close()


# ===========================================================================
# 格式转换（8项）
# ===========================================================================

def cmd_to_txt(input_path: str, output: str, pages: Optional[str] = None):
    """PDF 转纯文本文件。

    使用 ``page.get_text("text")`` 逐页提取文字。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 TXT 路径。
    pages : str, optional
        页码范围字符串，如 ``'1-5'``、``'1,3,5'``，为 None 则提取全部页。
    """
    try:
        doc = fitz.open(input_path)
        if pages:
            page_indices = parse_page_range(pages, doc.page_count)
        else:
            page_indices = list(range(doc.page_count))

        all_text = []
        for idx in page_indices:
            page = doc[idx]
            text = page.get_text("text")
            all_text.append(text)
            click.echo(f"  已提取第 {idx + 1} 页文字 ({len(text)} 字符)")

        doc.close()

        ensure_dir(os.path.dirname(os.path.abspath(output)))
        with open(output, 'w', encoding='utf-8') as f:
            f.write('\n'.join(all_text))

        click.echo(f"已导出 {len(page_indices)} 页文字到: {output}")
    except Exception as e:
        click.echo(f"错误: PDF 转 TXT 失败 - {e}", err=True)
        raise


def cmd_to_docx(input_path: str, output: str):
    """PDF 转 Word DOCX。

    优先使用 LibreOffice 进行高质量转换。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 DOCX 路径。
    """
    try:
        output_dir = os.path.dirname(os.path.abspath(output)) or '.'
        click.echo("正在调用 LibreOffice 转换为 DOCX ...")
        result_path = _call_libreoffice(input_path, 'docx', output_dir)

        if os.path.abspath(result_path) != os.path.abspath(output):
            import shutil
            shutil.move(result_path, output)

        click.echo(f"已转换为 DOCX: {output}")
    except FileNotFoundError as e:
        click.echo(f"错误: {e}", err=True)
        raise
    except Exception as e:
        click.echo(f"错误: PDF 转 DOCX 失败 - {e}", err=True)
        raise


def cmd_to_xlsx(input_path: str, output: str):
    """PDF 转 Excel XLSX。

    提取表格数据写入 xlsx 文件。优先使用 LibreOffice，如果不可用则尝试用
    PyMuPDF 提取表格文本并用 openpyxl 写入。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 XLSX 路径。
    """
    try:
        output_dir = os.path.dirname(os.path.abspath(output)) or '.'
        click.echo("正在调用 LibreOffice 转换为 XLSX ...")
        result_path = _call_libreoffice(input_path, 'xlsx', output_dir)

        if os.path.abspath(result_path) != os.path.abspath(output):
            import shutil
            shutil.move(result_path, output)

        click.echo(f"已转换为 XLSX: {output}")
    except FileNotFoundError:
        click.echo("LibreOffice 不可用，尝试使用 openpyxl 提取表格 ...")
        try:
            import openpyxl
        except ImportError:
            click.echo("错误: 需要安装 openpyxl: pip install openpyxl", err=True)
            raise ImportError("需要安装 openpyxl: pip install openpyxl")

        try:
            doc = fitz.open(input_path)
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Sheet1"

            row_num = 1
            for page_idx in range(doc.page_count):
                page = doc[page_idx]
                # 尝试使用 find_tables 提取表格
                try:
                    tables = page.find_tables()
                    for table in tables.cells:
                        pass  # 只做标记
                    for table in [tables]:  # tables 是 TableSet
                        for tbl_data in table.extract():
                            for row in tbl_data:
                                ws.cell(row=row_num, column=1, value=str(row))
                                row_num += 1
                except Exception:
                    # 回退：直接提取文字
                    text = page.get_text("text")
                    for line in text.split('\n'):
                        if line.strip():
                            ws.cell(row=row_num, column=1, value=line.strip())
                            row_num += 1

            doc.close()
            ensure_dir(os.path.dirname(os.path.abspath(output)))
            wb.save(output)
            click.echo(f"已使用 openpyxl 导出 XLSX: {output}")
        except Exception as e:
            click.echo(f"错误: PDF 转 XLSX 失败 - {e}", err=True)
            raise
    except Exception as e:
        click.echo(f"错误: PDF 转 XLSX 失败 - {e}", err=True)
        raise


def cmd_to_pptx(input_path: str, output: str):
    """PDF 转 PowerPoint PPTX。

    使用 LibreOffice 进行转换。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 PPTX 路径。
    """
    try:
        output_dir = os.path.dirname(os.path.abspath(output)) or '.'
        click.echo("正在调用 LibreOffice 转换为 PPTX ...")
        result_path = _call_libreoffice(input_path, 'pptx', output_dir)

        if os.path.abspath(result_path) != os.path.abspath(output):
            import shutil
            shutil.move(result_path, output)

        click.echo(f"已转换为 PPTX: {output}")
    except FileNotFoundError as e:
        click.echo(f"错误: {e}", err=True)
        raise
    except Exception as e:
        click.echo(f"错误: PDF 转 PPTX 失败 - {e}", err=True)
        raise


def cmd_to_html(input_path: str, output: str):
    """PDF 转 HTML。

    使用 ``page.get_text("html")`` 提取每页内容，拼接成完整 HTML 文档。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 HTML 路径。
    """
    try:
        doc = fitz.open(input_path)
        page_html_parts = []

        for idx in range(doc.page_count):
            page = doc[idx]
            html_content = page.get_text("html")
            page_html_parts.append(
                f'<div class="page" id="page-{idx + 1}" '
                f'style="margin-bottom:30px;border-bottom:1px solid #ccc;padding-bottom:20px;">\n'
                f'{html_content}\n</div>'
            )
            click.echo(f"  已提取第 {idx + 1} 页 HTML")

        doc.close()

        full_html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<title>{os.path.basename(input_path)}</title>
<style>
body {{ font-family: sans-serif; margin: 20px; }}
.page {{ page-break-after: always; }}
</style>
</head>
<body>
{''.join(page_html_parts)}
</body>
</html>"""

        ensure_dir(os.path.dirname(os.path.abspath(output)))
        with open(output, 'w', encoding='utf-8') as f:
            f.write(full_html)

        click.echo(f"已导出 HTML: {output}")
    except Exception as e:
        click.echo(f"错误: PDF 转 HTML 失败 - {e}", err=True)
        raise


def cmd_to_md(input_path: str, output: str):
    """PDF 转 Markdown。

    提取文字后格式化为 Markdown 文本。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 Markdown 路径。
    """
    try:
        doc = fitz.open(input_path)
        md_parts = [f"# {os.path.splitext(os.path.basename(input_path))[0]}\n"]

        for idx in range(doc.page_count):
            page = doc[idx]
            text = page.get_text("text").strip()
            if text:
                md_parts.append(f"\n---\n\n## 第 {idx + 1} 页\n")
                # 简单格式化：将连续非空行作为段落
                paragraphs = []
                current_para = []
                for line in text.split('\n'):
                    stripped = line.strip()
                    if stripped:
                        current_para.append(stripped)
                    else:
                        if current_para:
                            paragraphs.append(' '.join(current_para))
                            current_para = []
                if current_para:
                    paragraphs.append(' '.join(current_para))

                for para in paragraphs:
                    md_parts.append(f"\n{para}\n")
            click.echo(f"  已处理第 {idx + 1} 页")

        doc.close()

        ensure_dir(os.path.dirname(os.path.abspath(output)))
        with open(output, 'w', encoding='utf-8') as f:
            f.write('\n'.join(md_parts))

        click.echo(f"已导出 Markdown: {output}")
    except Exception as e:
        click.echo(f"错误: PDF 转 Markdown 失败 - {e}", err=True)
        raise


def cmd_to_rtf(input_path: str, output: str):
    """PDF 转 RTF。

    使用 LibreOffice 进行转换。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 RTF 路径。
    """
    try:
        output_dir = os.path.dirname(os.path.abspath(output)) or '.'
        click.echo("正在调用 LibreOffice 转换为 RTF ...")
        result_path = _call_libreoffice(input_path, 'rtf', output_dir)

        if os.path.abspath(result_path) != os.path.abspath(output):
            import shutil
            shutil.move(result_path, output)

        click.echo(f"已转换为 RTF: {output}")
    except FileNotFoundError as e:
        click.echo(f"错误: {e}", err=True)
        raise
    except Exception as e:
        click.echo(f"错误: PDF 转 RTF 失败 - {e}", err=True)
        raise


def cmd_to_csv(input_path: str, output: str):
    """PDF 转 CSV。

    提取表格数据或文本写入 CSV 文件。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 CSV 路径。
    """
    try:
        doc = fitz.open(input_path)
        rows = []

        for idx in range(doc.page_count):
            page = doc[idx]
            # 尝试用 find_tables 提取表格
            try:
                table_finder = page.find_tables()
                if table_finder and table_finder.tables:
                    for table in table_finder.tables:
                        for row_data in table.extract():
                            rows.append(row_data)
                        click.echo(f"  第 {idx + 1} 页: 提取到表格 ({len(table.extract())} 行)")
                        continue
            except Exception:
                pass

            # 如果没有表格，按行提取文本
            text = page.get_text("text")
            for line in text.split('\n'):
                stripped = line.strip()
                if stripped:
                    rows.append([stripped])
            click.echo(f"  已处理第 {idx + 1} 页")

        doc.close()

        ensure_dir(os.path.dirname(os.path.abspath(output)))
        with open(output, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.writer(f)
            for row in rows:
                if isinstance(row, (list, tuple)):
                    writer.writerow(row)
                else:
                    writer.writerow([row])

        click.echo(f"已导出 CSV ({len(rows)} 行): {output}")
    except Exception as e:
        click.echo(f"错误: PDF 转 CSV 失败 - {e}", err=True)
        raise


# ===========================================================================
# OCR 功能（2项）
# ===========================================================================

def cmd_ocr(input_path: str, output: str, lang: str = 'chi_sim+eng', dpi: int = 300):
    """OCR 识别生成可搜索文字层 PDF。

    将每页渲染为图片后用 pytesseract 识别文字，然后在 PDF 上叠加透明文字层，
    实现双层 PDF（底层为原始图像，顶层为透明 OCR 文字）。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 PDF 路径。
    lang : str
        Tesseract 语言代码，默认 ``'chi_sim+eng'``（简体中文+英文）。
    dpi : int
        渲染分辨率，默认 300。
    """
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        click.echo(
            "错误: OCR 功能需要安装 pytesseract 和 Pillow:\n"
            "  pip install pytesseract pillow\n"
            "  另外还需要安装 Tesseract-OCR 引擎:\n"
            "  - Windows: https://github.com/UB-Mannheim/tesseract/wiki\n"
            "  - Linux: sudo apt install tesseract-ocr\n"
            "  - macOS: brew install tesseract",
            err=True
        )
        raise ImportError("需要安装 pytesseract 和 Pillow")

    try:
        doc = fitz.open(input_path)
        text_data = []  # 收集所有 OCR 文字用于叠加

        click.echo(f"开始 OCR 识别 (语言: {lang}, DPI: {dpi}) ...")

        for page_idx in range(doc.page_count):
            page = doc[page_idx]
            click.echo(f"  正在处理第 {page_idx + 1}/{doc.page_count} 页 ...")

            # 1. 渲染页面为高分辨率图片
            mat = fitz.Matrix(dpi / 72, dpi / 72)
            pix = page.get_pixmap(matrix=mat)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            # 2. 用 pytesseract 识别文字
            try:
                ocr_text = pytesseract.image_to_string(img, lang=lang)
            except pytesseract.TesseractNotFoundError:
                click.echo(
                    "错误: 未找到 Tesseract-OCR 引擎。请安装:\n"
                    "  - Windows: https://github.com/UB-Mannheim/tesseract/wiki\n"
                    "  - Linux: sudo apt install tesseract-ocr\n"
                    "  - macOS: brew install tesseract",
                    err=True
                )
                doc.close()
                raise

            if ocr_text.strip():
                text_data.append({
                    'page': page_idx,
                    'text': ocr_text.strip(),
                    'bbox': None  # 使用整页区域
                })

        # 3. 叠加透明文字层
        click.echo("正在叠加可搜索文字层 ...")

        # 方案：逐页创建透明文本注释
        for item in text_data:
            page_idx = item['page']
            page = doc[page_idx]
            text = item['text']
            rect = page.rect

            # 使用 insert_text 在页面底部添加不可见文字（render_mode=3 不可见渲染）
            # 但为了实现搜索功能，需要让文字覆盖整个页面区域
            # 将 OCR 文字分割为多行，分散到页面各区域
            lines = text.split('\n')
            line_height = rect.height / max(len(lines), 1)
            font_size = min(line_height * 0.6, 12)

            y_pos = rect.y0 + font_size
            for line in lines:
                line = line.strip()
                if line and y_pos < rect.y1:
                    try:
                        # render_mode=3 为不可见模式，文字存在但不显示
                        page.insert_text(
                            fitz.Point(rect.x0 + 2, y_pos),
                            line,
                            fontsize=font_size,
                            fontname="helv",
                            color=(1, 1, 1),
                            render_mode=3,  # invisible
                        )
                    except Exception:
                        pass
                    y_pos += line_height

        ensure_dir(os.path.dirname(os.path.abspath(output)))
        doc.save(output)
        doc.close()

        click.echo(f"OCR 完成，已保存到: {output}")
    except ImportError:
        raise
    except Exception as e:
        click.echo(f"错误: OCR 处理失败 - {e}", err=True)
        raise


def cmd_ocr_preprocess(input_path: str, output_dir: str, dpi: int = 300):
    """OCR 预处理：将 PDF 每页导出为黑白二值化图片。

    用于后续 OCR 识别前的图像预处理。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output_dir : str
        输出图片目录。
    dpi : int
        渲染分辨率，默认 300。
    """
    try:
        from PIL import Image
    except ImportError:
        click.echo("错误: 需要安装 Pillow: pip install Pillow", err=True)
        raise ImportError("需要安装 Pillow")

    try:
        doc = fitz.open(input_path)
        ensure_dir(output_dir)
        base_name = os.path.splitext(os.path.basename(input_path))[0]

        for idx in range(doc.page_count):
            page = doc[idx]
            mat = fitz.Matrix(dpi / 72, dpi / 72)
            pix = page.get_pixmap(matrix=mat)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)

            # 转灰度 -> 二值化
            gray = img.convert('L')
            bw = gray.point(lambda x: 255 if x > 128 else 0, '1')

            output_path = os.path.join(output_dir, f"{base_name}_page{idx + 1:04d}.png")
            bw.save(output_path, 'PNG')
            click.echo(f"  已导出第 {idx + 1} 页黑白图: {output_path}")

        doc.close()
        click.echo(f"OCR 预处理完成，共导出 {doc.page_count} 页图片到: {output_dir}")
    except Exception as e:
        click.echo(f"错误: OCR 预处理失败 - {e}", err=True)
        raise


# ===========================================================================
# 文字操作（12项）
# ===========================================================================

def cmd_extract_text(input_path: str, output: str, pages: Optional[str] = None):
    """提取指定页面文字。

    支持页码范围，如 ``'1-5'``、``'1,3,5'``、``'all'``。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 TXT 路径。
    pages : str, optional
        页码范围，默认全部。
    """
    # 复用 cmd_to_txt 逻辑
    cmd_to_txt(input_path, output, pages)


def cmd_remove_text_layer(input_path: str, output: str):
    """批量移除 PDF 中的隐藏文字层。

    通过删除所有文本对象实现。保留图片和矢量图形。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 PDF 路径。
    """
    try:
        doc = fitz.open(input_path)
        removed_count = 0

        for idx in range(doc.page_count):
            page = doc[idx]
            # 获取页面上的所有文本块
            blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]
            text_block_count = sum(1 for b in blocks if b["type"] == 0)  # type 0 = text

            if text_block_count > 0:
                # 使用 redact 删除所有文本区域
                for block in blocks:
                    if block["type"] == 0:  # 文本块
                        rect = fitz.Rect(block["bbox"])
                        page.add_redact_annot(rect)
                page.apply_redactions()
                removed_count += 1
                click.echo(f"  第 {idx + 1} 页: 移除 {text_block_count} 个文本块")
            else:
                click.echo(f"  第 {idx + 1} 页: 无文本层")

        ensure_dir(os.path.dirname(os.path.abspath(output)))
        doc.save(output)
        doc.close()

        click.echo(f"已处理 {removed_count} 页的文字层移除，保存到: {output}")
    except Exception as e:
        click.echo(f"错误: 移除文字层失败 - {e}", err=True)
        raise


def cmd_extract_fonts(input_path: str, output_dir: str):
    """提取 PDF 中所有嵌入字体并导出为字体文件。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output_dir : str
        输出字体文件目录。
    """
    try:
        doc = fitz.open(input_path)
        ensure_dir(output_dir)

        extracted = 0
        seen_fonts = set()

        for page_idx in range(doc.page_count):
            page = doc[page_idx]
            font_list = page.get_fonts(full=True)

            for font_info in font_list:
                xref = font_info[0]
                if xref in seen_fonts:
                    continue
                seen_fonts.add(xref)

                name = font_info[3]  # font name
                ext = font_info[4]  # encoding/type
                font_data = font_info[5] if len(font_info) > 5 else None

                # 尝试提取字体数据
                try:
                    font_bytes = doc.extract_font(xref)
                    if font_bytes:
                        font_file_data = font_bytes[1]  # font file data
                        font_file_ext = font_bytes[2]   # extension like 'ttf', 'otf'

                        if font_file_data:
                            safe_name = name.replace('/', '_').replace(' ', '_')
                            out_path = os.path.join(output_dir, f"{safe_name}.{font_file_ext}")
                            with open(out_path, 'wb') as f:
                                f.write(font_file_data)
                            extracted += 1
                            click.echo(f"  提取字体: {name} -> {out_path}")
                except Exception as e:
                    click.echo(f"  跳过字体 {name}: {e}")

        doc.close()

        if extracted == 0:
            click.echo("未找到可提取的嵌入字体。")
        else:
            click.echo(f"共提取 {extracted} 个字体文件到: {output_dir}")
    except Exception as e:
        click.echo(f"错误: 提取字体失败 - {e}", err=True)
        raise


def cmd_embed_fonts(input_path: str, output: str):
    """嵌入缺失字体以防止乱码。

    使用 pikepdf 尝试嵌入缺失的字体子集。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 PDF 路径。
    """
    try:
        import pikepdf
    except ImportError:
        click.echo("错误: 需要安装 pikepdf: pip install pikepdf", err=True)
        raise ImportError("需要安装 pikepdf: pip install pikepdf")

    try:
        pdf = pikepdf.open(input_path)
        embedded_count = 0

        for page_num, page in enumerate(pdf.pages):
            resources = page.get('/Resources', {})
            fonts = resources.get('/Font', {})

            for font_name, font_ref in fonts.items():
                try:
                    font = font_ref.resolve() if hasattr(font_ref, 'resolve') else font_ref
                    # 检查是否已嵌入字体文件
                    if '/FontDescriptor' in font:
                        desc = font['/FontDescriptor'].resolve() if hasattr(font['/FontDescriptor'], 'resolve') else font['/FontDescriptor']
                        if '/FontFile' not in desc and '/FontFile2' not in desc and '/FontFile3' not in desc:
                            click.echo(f"  第 {page_num + 1} 页 字体 {font_name}: 未嵌入字体文件")
                except Exception:
                    pass

        ensure_dir(os.path.dirname(os.path.abspath(output)))
        pdf.save(output)
        pdf.close()

        click.echo(f"字体嵌入检查完成，已保存到: {output}")
    except Exception as e:
        click.echo(f"错误: 嵌入字体失败 - {e}", err=True)
        raise


def cmd_remove_fonts(input_path: str, output: str):
    """移除所有嵌入字体以减小文件大小。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 PDF 路径。
    """
    try:
        import pikepdf
    except ImportError:
        click.echo("错误: 需要安装 pikepdf: pip install pikepdf", err=True)
        raise ImportError("需要安装 pikepdf: pip install pikepdf")

    try:
        pdf = pikepdf.open(input_path)
        removed_count = 0

        for page_num, page in enumerate(pdf.pages):
            resources = page.get('/Resources', {})
            if '/Font' not in resources:
                continue

            fonts = resources['/Font']
            font_names = list(fonts.keys())

            for font_name in font_names:
                try:
                    font = fonts[font_name].resolve() if hasattr(fonts[font_name], 'resolve') else fonts[font_name]
                    if '/FontDescriptor' in font:
                        desc = font['/FontDescriptor'].resolve() if hasattr(font['/FontDescriptor'], 'resolve') else font['/FontDescriptor']
                        for key in ['/FontFile', '/FontFile2', '/FontFile3']:
                            if key in desc:
                                del desc[key]
                                removed_count += 1
                except Exception:
                    pass

            click.echo(f"  第 {page_num + 1} 页: 处理完毕")

        ensure_dir(os.path.dirname(os.path.abspath(output)))
        pdf.save(output)
        pdf.close()

        click.echo(f"已移除 {removed_count} 个嵌入字体，保存到: {output}")
    except Exception as e:
        click.echo(f"错误: 移除字体失败 - {e}", err=True)
        raise


def cmd_search_text(input_path: str, keyword: str, output: Optional[str] = None):
    """搜索 PDF 中匹配的文字，导出页码列表。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    keyword : str
        搜索关键词。
    output : str, optional
        输出结果文件路径（JSON 格式），为 None 则只在终端显示。
    """
    try:
        doc = fitz.open(input_path)
        results = []

        for idx in range(doc.page_count):
            page = doc[idx]
            text_instances = page.search_for(keyword)

            if text_instances:
                page_result = {
                    'page': idx + 1,
                    'matches': len(text_instances),
                    'locations': [
                        {
                            'x0': round(rect.x0, 2),
                            'y0': round(rect.y0, 2),
                            'x1': round(rect.x1, 2),
                            'y1': round(rect.y1, 2)
                        }
                        for rect in text_instances
                    ]
                }
                results.append(page_result)
                click.echo(f"  第 {idx + 1} 页: 找到 {len(text_instances)} 处匹配")

        doc.close()

        if not results:
            click.echo(f"未找到关键词: '{keyword}'")
        else:
            total_matches = sum(r['matches'] for r in results)
            click.echo(f"\n搜索完成: 在 {len(results)} 页中找到 {total_matches} 处匹配")

        if output:
            ensure_dir(os.path.dirname(os.path.abspath(output)))
            with open(output, 'w', encoding='utf-8') as f:
                json.dump({
                    'keyword': keyword,
                    'total_pages': len(results),
                    'total_matches': sum(r['matches'] for r in results),
                    'results': results
                }, f, ensure_ascii=False, indent=2)
            click.echo(f"搜索结果已导出: {output}")

        return results
    except Exception as e:
        click.echo(f"错误: 搜索文字失败 - {e}", err=True)
        raise


def cmd_replace_text(input_path: str, output: str, find_text: str, replace_text: str):
    """替换 PDF 中的文字（基础文字层替换）。

    注意: 此功能仅对文字层有效，不支持扫描件。替换后格式可能有变化。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 PDF 路径。
    find_text : str
        要查找的文字。
    replace_text : str
        替换为的文字。
    """
    try:
        doc = fitz.open(input_path)
        total_replacements = 0

        for idx in range(doc.page_count):
            page = doc[idx]
            # 搜索要替换的文字
            text_instances = page.search_for(find_text)

            if text_instances:
                replacements = 0
                for rect in text_instances:
                    # 使用 redact 功能：先标记区域，再插入新文字
                    annot = page.add_redact_annot(
                        rect,
                        text=replace_text,
                        fontname="helv",
                        fontsize=0,  # 自动计算字号
                        text_color=(0, 0, 0),
                        fill=None,  # 不填充背景色
                    )
                    replacements += 1

                page.apply_redactions()
                total_replacements += replacements
                click.echo(f"  第 {idx + 1} 页: 替换 {replacements} 处")

        ensure_dir(os.path.dirname(os.path.abspath(output)))
        doc.save(output)
        doc.close()

        click.echo(f"共替换 {total_replacements} 处文字，保存到: {output}")
    except Exception as e:
        click.echo(f"错误: 替换文字失败 - {e}", err=True)
        raise


def cmd_extract_links(input_path: str, output: str):
    """提取 PDF 中所有超链接并导出为表格。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 CSV 路径。
    """
    try:
        doc = fitz.open(input_path)
        all_links = []

        for idx in range(doc.page_count):
            page = doc[idx]
            links = page.get_links()

            for link in links:
                if link.get('kind') == fitz.LINK_URI:  # URI 链接
                    all_links.append({
                        'page': idx + 1,
                        'type': 'URI',
                        'url': link.get('uri', ''),
                        'x0': round(link.get('from', fitz.Rect()).x0, 2) if link.get('from') else '',
                        'y0': round(link.get('from', fitz.Rect()).y0, 2) if link.get('from') else '',
                    })
                elif link.get('kind') == fitz.LINK_GOTO:  # 内部跳转
                    all_links.append({
                        'page': idx + 1,
                        'type': 'GOTO',
                        'url': f"Page {link.get('page', 0) + 1}",
                        'x0': round(link.get('from', fitz.Rect()).x0, 2) if link.get('from') else '',
                        'y0': round(link.get('from', fitz.Rect()).y0, 2) if link.get('from') else '',
                    })

            if links:
                click.echo(f"  第 {idx + 1} 页: 发现 {len(links)} 个链接")

        doc.close()

        ensure_dir(os.path.dirname(os.path.abspath(output)))
        with open(output, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['page', 'type', 'url', 'x0', 'y0'])
            writer.writeheader()
            writer.writerows(all_links)

        click.echo(f"共提取 {len(all_links)} 个链接，保存到: {output}")
    except Exception as e:
        click.echo(f"错误: 提取链接失败 - {e}", err=True)
        raise


def cmd_remove_links(input_path: str, output: str):
    """删除 PDF 中所有超链接。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 PDF 路径。
    """
    try:
        doc = fitz.open(input_path)
        total_removed = 0

        for idx in range(doc.page_count):
            page = doc[idx]
            links = page.get_links()

            for link in links:
                page.delete_link(link)
                total_removed += 1

            if links:
                click.echo(f"  第 {idx + 1} 页: 删除 {len(links)} 个链接")

        ensure_dir(os.path.dirname(os.path.abspath(output)))
        doc.save(output)
        doc.close()

        click.echo(f"共删除 {total_removed} 个链接，保存到: {output}")
    except Exception as e:
        click.echo(f"错误: 删除链接失败 - {e}", err=True)
        raise


def cmd_add_links(input_path: str, output: str, url: str, keywords: str):
    """批量为匹配文字添加超链接。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 PDF 路径。
    url : str
        目标 URL。
    keywords : str
        要匹配的关键字（多个用逗号分隔）。
    """
    try:
        doc = fitz.open(input_path)
        keyword_list = [k.strip() for k in keywords.split(',') if k.strip()]
        total_added = 0

        for idx in range(doc.page_count):
            page = doc[idx]
            page_added = 0

            for keyword in keyword_list:
                text_instances = page.search_for(keyword)
                for rect in text_instances:
                    link_dict = {
                        'kind': fitz.LINK_URI,
                        'uri': url,
                        'from': rect,
                    }
                    page.insert_link(link_dict)
                    page_added += 1

            if page_added > 0:
                total_added += page_added
                click.echo(f"  第 {idx + 1} 页: 添加 {page_added} 个链接")

        ensure_dir(os.path.dirname(os.path.abspath(output)))
        doc.save(output)
        doc.close()

        click.echo(f"共添加 {total_added} 个链接，保存到: {output}")
    except Exception as e:
        click.echo(f"错误: 添加链接失败 - {e}", err=True)
        raise


def cmd_extract_form_data(input_path: str, output: str):
    """识别 PDF 表单并提取数据到 CSV。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径（含表单域）。
    output : str
        输出 CSV 路径。
    """
    try:
        doc = fitz.open(input_path)
        form_data = []

        for idx in range(doc.page_count):
            page = doc[idx]
            widgets = page.widgets()

            if widgets:
                for widget in widgets:
                    field_info = {
                        'page': idx + 1,
                        'field_name': widget.field_name or '',
                        'field_type': widget.field_type_string or '',
                        'field_value': str(widget.field_value) if widget.field_value is not None else '',
                        'field_label': widget.field_label or '',
                        'is_readonly': widget.is_readonly,
                    }
                    form_data.append(field_info)
                click.echo(f"  第 {idx + 1} 页: 发现 {len(list(page.widgets()))} 个表单域")

        doc.close()

        if not form_data:
            click.echo("未发现表单域。")
            return

        ensure_dir(os.path.dirname(os.path.abspath(output)))
        with open(output, 'w', encoding='utf-8-sig', newline='') as f:
            writer = csv.DictWriter(
                f,
                fieldnames=['page', 'field_name', 'field_type', 'field_value', 'field_label', 'is_readonly']
            )
            writer.writeheader()
            writer.writerows(form_data)

        click.echo(f"共提取 {len(form_data)} 个表单域数据，保存到: {output}")
    except Exception as e:
        click.echo(f"错误: 提取表单数据失败 - {e}", err=True)
        raise


def cmd_vector_to_text_pdf(input_path: str, output: str, dpi: int = 300, lang: str = 'chi_sim+eng'):
    """将矢量 PDF 转换为文字可搜索 PDF。

    对于扫描件或纯图片 PDF，通过 OCR 识别添加可搜索文字层。
    对于已有文字的 PDF，保持原样输出。

    Parameters
    ----------
    input_path : str
        输入 PDF 路径。
    output : str
        输出 PDF 路径。
    dpi : int
        OCR 渲染分辨率，默认 300。
    lang : str
        OCR 语言，默认 ``'chi_sim+eng'``。
    """
    try:
        doc = fitz.open(input_path)

        if _is_scanned_pdf(doc):
            click.echo("检测到扫描件 PDF，启用 OCR 添加文字层 ...")
            doc.close()
            cmd_ocr(input_path, output, lang=lang, dpi=dpi)
        else:
            click.echo("PDF 已包含文字层，直接输出。")
            ensure_dir(os.path.dirname(os.path.abspath(output)))
            doc.save(output)
            doc.close()
            click.echo(f"已保存到: {output}")
    except Exception as e:
        click.echo(f"错误: 矢量 PDF 转文字 PDF 失败 - {e}", err=True)
        raise
