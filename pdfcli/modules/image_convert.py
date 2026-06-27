"""模块三：PDF ↔ 图片互转（28项功能）"""
import os
import sys
import io
import fitz  # PyMuPDF
from PIL import Image
from typing import List, Optional
from pdfcli.utils.file_utils import ensure_dir, generate_output_path
from pdfcli.utils.pdf_utils import parse_page_range
import click


# 标准页面尺寸
STANDARD_SIZES = {
    'A4': (595, 842),
    'A3': (842, 1191),
    'A5': (420, 595),
    'B5': (499, 709),
    'Letter': (612, 792),
}


def _render_page_to_pixmap(page, dpi=150):
    """渲染页面为pixmap"""
    return page.get_pixmap(dpi=dpi)


def _pixmap_to_pil(pix):
    """将fitz.Pixmap转为PIL Image"""
    return Image.frombytes("RGB", [pix.width, pix.height], pix.samples)


def _save_image(pil_img, path, format='PNG', **kwargs):
    """保存图片"""
    ensure_dir(os.path.dirname(path))
    pil_img.save(path, format=format, **kwargs)


def cmd_export_png(input_path, output_dir, dpi=150, pages=None):
    """全页面批量导出PNG透明图片。用page.get_pixmap(dpi=dpi)渲染，保存为PNG。pages为None则全部页。"""
    try:
        doc = fitz.open(input_path)
        ensure_dir(output_dir)
        base_name = os.path.splitext(os.path.basename(input_path))[0]

        if pages is None:
            page_indices = list(range(doc.page_count))
        elif isinstance(pages, str):
            page_indices = parse_page_range(pages, doc.page_count)
        else:
            page_indices = [p - 1 for p in pages]

        for idx in page_indices:
            page = doc[idx]
            pix = _render_page_to_pixmap(page, dpi=dpi)
            output_path = os.path.join(output_dir, f"{base_name}_page_{idx+1}.png")
            pix.save(output_path)
            click.echo(f"导出PNG: {output_path}")

        doc.close()
        click.echo(f"共导出 {len(page_indices)} 个PNG文件")
    except Exception as e:
        click.echo(f"导出PNG失败: {e}", err=True)
        raise


def cmd_export_jpg(input_path, output_dir, quality=85, dpi=150, pages=None):
    """导出JPG自定义质量压缩"""
    try:
        doc = fitz.open(input_path)
        ensure_dir(output_dir)
        base_name = os.path.splitext(os.path.basename(input_path))[0]

        if pages is None:
            page_indices = list(range(doc.page_count))
        elif isinstance(pages, str):
            page_indices = parse_page_range(pages, doc.page_count)
        else:
            page_indices = [p - 1 for p in pages]

        for idx in page_indices:
            page = doc[idx]
            pix = _render_page_to_pixmap(page, dpi=dpi)
            pil_img = _pixmap_to_pil(pix)
            output_path = os.path.join(output_dir, f"{base_name}_page_{idx+1}.jpg")
            _save_image(pil_img, output_path, format='JPEG', quality=quality)
            click.echo(f"导出JPG: {output_path}")

        doc.close()
        click.echo(f"共导出 {len(page_indices)} 个JPG文件")
    except Exception as e:
        click.echo(f"导出JPG失败: {e}", err=True)
        raise


def cmd_export_tiff(input_path, output_dir, dpi=150):
    """导出TIFF无损印刷图片"""
    try:
        doc = fitz.open(input_path)
        ensure_dir(output_dir)
        base_name = os.path.splitext(os.path.basename(input_path))[0]

        for page_num in range(1, doc.page_count + 1):
            page = doc[page_num - 1]  # 1-based转0-based
            pix = _render_page_to_pixmap(page, dpi=dpi)
            pil_img = _pixmap_to_pil(pix)
            output_path = os.path.join(output_dir, f"{base_name}_page_{page_num}.tiff")
            _save_image(pil_img, output_path, format='TIFF', compression='tiff_lzw')
            click.echo(f"导出TIFF: {output_path}")

        doc.close()
        click.echo(f"共导出 {doc.page_count} 个TIFF文件")
    except Exception as e:
        click.echo(f"导出TIFF失败: {e}", err=True)
        raise


def cmd_export_webp(input_path, output_dir, quality=80):
    """导出WebP高效压缩图"""
    try:
        doc = fitz.open(input_path)
        ensure_dir(output_dir)
        base_name = os.path.splitext(os.path.basename(input_path))[0]

        for page_num in range(1, doc.page_count + 1):
            page = doc[page_num - 1]  # 1-based转0-based
            pix = _render_page_to_pixmap(page, dpi=150)
            pil_img = _pixmap_to_pil(pix)
            output_path = os.path.join(output_dir, f"{base_name}_page_{page_num}.webp")
            _save_image(pil_img, output_path, format='WebP', quality=quality)
            click.echo(f"导出WebP: {output_path}")

        doc.close()
        click.echo(f"共导出 {doc.page_count} 个WebP文件")
    except Exception as e:
        click.echo(f"导出WebP失败: {e}", err=True)
        raise


def cmd_export_svg(input_path, output_dir, page_num=1):
    """单页导出SVG矢量图，用page.get_svg_image()"""
    try:
        doc = fitz.open(input_path)
        ensure_dir(output_dir)
        base_name = os.path.splitext(os.path.basename(input_path))[0]

        if page_num < 1 or page_num > doc.page_count:
            click.echo(f"页码 {page_num} 超出范围 (1-{doc.page_count})", err=True)
            return

        page = doc[page_num - 1]  # 1-based转0-based
        svg_image = page.get_svg_image()
        output_path = os.path.join(output_dir, f"{base_name}_page_{page_num}.svg")

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(svg_image)

        doc.close()
        click.echo(f"导出SVG: {output_path}")
    except Exception as e:
        click.echo(f"导出SVG失败: {e}", err=True)
        raise


def cmd_export_thumbnail(input_path, output_dir, max_size=200):
    """批量导出缩略小图，固定像素尺寸"""
    try:
        doc = fitz.open(input_path)
        ensure_dir(output_dir)
        base_name = os.path.splitext(os.path.basename(input_path))[0]

        for page_num in range(1, doc.page_count + 1):
            page = doc[page_num - 1]  # 1-based转0-based
            pix = _render_page_to_pixmap(page, dpi=72)
            pil_img = _pixmap_to_pil(pix)

            # 保持宽高比缩放
            pil_img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)

            output_path = os.path.join(output_dir, f"{base_name}_thumb_{page_num}.png")
            _save_image(pil_img, output_path, format='PNG')
            click.echo(f"导出缩略图: {output_path}")

        doc.close()
        click.echo(f"共导出 {doc.page_count} 个缩略图")
    except Exception as e:
        click.echo(f"导出缩略图失败: {e}", err=True)
        raise


def cmd_extract_images(input_path, output_dir):
    """提取PDF内所有内嵌图片"""
    try:
        doc = fitz.open(input_path)
        ensure_dir(output_dir)
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        img_count = 0

        for page_num in range(1, doc.page_count + 1):
            page = doc[page_num - 1]  # 1-based转0-based
            image_list = page.get_images(full=True)

            for img_idx, img_info in enumerate(image_list):
                xref = img_info[0]
                pix = fitz.Pixmap(doc, xref)

                # 如果是CMYK，转换为RGB
                if pix.n - pix.alpha > 3:
                    pix = fitz.Pixmap(fitz.csRGB, pix)

                img_count += 1
                output_path = os.path.join(output_dir, f"{base_name}_img_{img_count}.png")
                pix.save(output_path)
                click.echo(f"提取图片: {output_path}")

        doc.close()
        click.echo(f"共提取 {img_count} 个内嵌图片")
    except Exception as e:
        click.echo(f"提取图片失败: {e}", err=True)
        raise


def cmd_images_to_pdf(inputs, output, page_size='A4', auto_fit=True, fill_page=False, margin='36'):
    """图片合并生成PDF

    Args:
        inputs: 图片路径列表
        output: 输出PDF路径
        page_size: 页面尺寸 'A4'(595x842) / 'A3' / 'Letter' 等
        auto_fit: True时图片自适应居中，保留边距
        fill_page: True时铺满页面无边距
        margin: 边距(带单位字符串)
    """
    try:
        # 获取页面尺寸
        if page_size in STANDARD_SIZES:
            page_width, page_height = STANDARD_SIZES[page_size]
        else:
            # 解析自定义尺寸 "宽x高"
            try:
                page_width, page_height = map(float, page_size.split('x'))
            except ValueError:
                click.echo(f"无效的页面尺寸: {page_size}", err=True)
                return

        # 解析边距
        margin_val = float(margin.replace('mm', '').replace('pt', ''))

        # 创建新PDF
        doc = fitz.open()

        for img_path in inputs:
            # 打开图片
            img = Image.open(img_path)
            img_width, img_height = img.size

            # 添加新页面
            page = doc.new_page(width=page_width, height=page_height)

            if fill_page:
                # 铺满整个页面
                rect = fitz.Rect(0, 0, page_width, page_height)
            elif auto_fit:
                # 自适应居中，保持宽高比
                available_width = page_width - 2 * margin_val
                available_height = page_height - 2 * margin_val

                # 计算缩放比例
                scale_x = available_width / img_width
                scale_y = available_height / img_height
                scale = min(scale_x, scale_y)

                new_width = img_width * scale
                new_height = img_height * scale

                # 居中
                x = (page_width - new_width) / 2
                y = (page_height - new_height) / 2
                rect = fitz.Rect(x, y, x + new_width, y + new_height)
            else:
                # 不缩放，居中放置
                x = (page_width - img_width) / 2
                y = (page_height - img_height) / 2
                rect = fitz.Rect(x, y, x + img_width, y + img_height)

            # 将图片插入页面
            page.insert_image(rect, filename=img_path)
            click.echo(f"添加图片: {img_path}")

        # 确保输出目录存在
        ensure_dir(os.path.dirname(output))

        # 保存PDF
        doc.save(output)
        doc.close()
        click.echo(f"生成PDF: {output}")
        click.echo(f"共 {len(inputs)} 页")
    except Exception as e:
        click.echo(f"图片合并失败: {e}", err=True)
        raise
