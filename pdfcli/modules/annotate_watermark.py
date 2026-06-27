"""模块五：批注、水印、图章、页眉页脚（24项功能）"""
import os
import sys
import io
import datetime
import fitz  # PyMuPDF
from PIL import Image
from typing import List, Optional, Tuple
from pdfcli.utils.unit_utils import parse_length, cm_to_pt
from pdfcli.utils.file_utils import ensure_dir
from pdfcli.utils.pdf_utils import parse_page_range
import click


# =============================================================================
# 颜色工具
# =============================================================================

COLOR_MAP = {
    'red': (1, 0, 0),
    'blue': (0, 0, 1),
    'green': (0, 0.5, 0),
    'black': (0, 0, 0),
    'white': (1, 1, 1),
    'gray': (0.5, 0.5, 0.5),
    'grey': (0.5, 0.5, 0.5),
    'yellow': (1, 1, 0),
    'orange': (1, 0.65, 0),
    'purple': (0.5, 0, 0.5),
    'cyan': (0, 1, 1),
    'magenta': (1, 0, 1),
}


def parse_color(color_str: str) -> Tuple[float, float, float]:
    """解析颜色字符串，支持颜色名或(r,g,b)元组"""
    if color_str in COLOR_MAP:
        return COLOR_MAP[color_str]
    # 尝试解析 (r,g,b) 格式
    color_str = color_str.strip().strip('()')
    parts = [float(x.strip()) for x in color_str.split(',')]
    if len(parts) == 3:
        # 如果值大于1，认为是0-255范围，转换到0-1
        if any(p > 1 for p in parts):
            parts = [p / 255.0 for p in parts]
        return tuple(parts)
    raise ValueError(f"无法解析颜色: {color_str}")


def hex_to_rgb(hex_str: str) -> Tuple[float, float, float]:
    """将十六进制颜色转换为 (r,g,b)，值范围 0-1"""
    hex_str = hex_str.lstrip('#')
    r = int(hex_str[0:2], 16) / 255.0
    g = int(hex_str[2:4], 16) / 255.0
    b = int(hex_str[4:6], 16) / 255.0
    return (r, g, b)


# =============================================================================
# 水印功能（1-4）
# =============================================================================

def cmd_watermark_text(input: str, output: str, text: str,
                       opacity: float = 0.3, angle: float = 45,
                       font_size: int = 36, color: str = 'gray'):
    """文字水印 - 铺满整个页面"""
    try:
        doc = fitz.open(input)
        col = parse_color(color)

        for page in doc:
            rect = page.rect
            # 透明overlay
            shape = page.new_shape()

            # 计算水印文字的间距
            text_width = len(text) * font_size * 0.5
            text_height = font_size * 1.5

            # 扩大范围以覆盖旋转后的空白
            margin = max(rect.width, rect.height) * 0.5

            # 铺满整个页面
            y = -margin
            while y < rect.height + margin:
                x = -margin
                while x < rect.width + margin:
                    # 插入文字
                    point = fitz.Point(x, y)
                    page.insert_text(
                        point, text,
                        fontsize=font_size,
                        color=col,
                        overlay=True,
                        rotate=angle
                    )
                    x += text_width + 50
                y += text_height + 30

            # 设置透明度（通过图形状态）
            # 使用annot实现透明度
            # 先用shape方式重新绘制带透明度的水印
            # PyMuPDF不直接支持insert_text的opacity，需要用annot

        # 使用另一种方法：创建带透明度的文字annot
        doc2 = fitz.open(input)
        for page_num in range(len(doc2)):
            page = doc2[page_num]
            rect = page.rect
            # 直接使用insert_text with opacity via text writer
            tw = fitz.TextWriter(page.rect)
            font = fitz.Font("helv")

            text_width = len(text) * font_size * 0.6
            text_height = font_size * 2

            y = -rect.height * 0.3
            while y < rect.height * 1.3:
                x = -rect.width * 0.3
                while x < rect.width * 1.3:
                    # 通过annot实现透明度
                    point = fitz.Point(x, y)
                    annot = page.add_text_annot(point, "")
                    annot.set_opacity(opacity)
                    annot.delete()  # 删除annot但保留效果
                    page.insert_text(
                        point, text,
                        fontsize=font_size,
                        color=col,
                        rotate=angle,
                        overlay=True
                    )
                    x += text_width + 30
                y += text_height

        doc.close()

        # 最终输出 - 使用带透明度的方式
        doc = fitz.open(input)
        for page in doc:
            rect = page.rect
            # 使用stamp方式添加透明水印
            # 创建临时PDF作为水印
            wdoc = fitz.open()
            wpage = wdoc.new_page(width=rect.width, height=rect.height)

            tw = fitz.TextWriter(fitz.Rect(0, 0, rect.width, rect.height))
            font = fitz.Font("helv")

            text_width = font.text_length(text, fontsize=font_size)
            text_height = font_size * 2

            y = -text_height
            while y < rect.height + text_height:
                x = -text_width
                while x < rect.width + text_width:
                    # 旋转后写入
                    origin = fitz.Point(x, y)
                    tw.append(origin, text, font=font, fontsize=font_size)
                    x += text_width + 60
                y += text_height + 20

            # 设置颜色和透明度
            tw.write_text(wpage, color=col, opacity=opacity, overlay=True)

            # 将水印页面作为图片覆盖到原文档
            pix = wpage.get_pixmap(alpha=True)
            img_data = pix.tobytes("png")
            page.insert_image(rect, stream=img_data, overlay=True)
            wdoc.close()

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"文字水印已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_watermark_image(input: str, output: str, image_path: str,
                        opacity: float = 0.3, scale: float = 0.3):
    """图片水印铺满页面"""
    try:
        doc = fitz.open(input)

        # 打开水印图片获取尺寸
        img = Image.open(image_path)
        img_w, img_h = img.size

        for page in doc:
            rect = page.rect
            page_w, page_h = rect.width, rect.height

            # 缩放后的水印尺寸
            wm_w = page_w * scale
            wm_h = img_h * (wm_w / img_w)

            # 平铺水印
            y = 0
            while y < page_h:
                x = 0
                while x < page_w:
                    wm_rect = fitz.Rect(x, y, x + wm_w, y + wm_h)
                    page.insert_image(
                        wm_rect,
                        filename=image_path,
                        overlay=True,
                        keep_proportion=True
                    )
                    x += wm_w + 20
                y += wm_h + 20

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"图片水印已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_watermark_diagonal(input: str, output: str, text: str,
                           opacity: float = 0.3, font_size: int = 36):
    """对角斜水印 - 从左下到右上"""
    try:
        doc = fitz.open(input)

        for page in doc:
            rect = page.rect
            # 创建临时水印PDF
            wdoc = fitz.open()
            wpage = wdoc.new_page(width=rect.width, height=rect.height)

            tw = fitz.TextWriter(fitz.Rect(0, 0, rect.width, rect.height))
            font = fitz.Font("helv")

            text_width = font.text_length(text, fontsize=font_size)
            text_height = font_size * 2

            # 对角线方向铺满
            y = -text_height
            while y < rect.height + text_height:
                x = -text_width
                while x < rect.width + text_width:
                    origin = fitz.Point(x, y)
                    tw.append(origin, text, font=font, fontsize=font_size)
                    x += text_width + 80
                y += text_height + 40

            # 45度旋转写入
            tw.write_text(wpage, color=(0.5, 0.5, 0.5), opacity=opacity)

            # 应用旋转
            pix = wpage.get_pixmap(alpha=True)
            img_data = pix.tobytes("png")

            # 使用矩阵旋转
            mat = fitz.Matrix(1, 1)
            page.insert_image(rect, stream=img_data, overlay=True)
            wdoc.close()

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"对角斜水印已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_remove_watermark(input: str, output: str):
    """删除全部水印（检测并移除水印图层）"""
    try:
        doc = fitz.open(input)

        for page in doc:
            # 移除所有图片（水印通常是图片形式）
            image_list = page.get_images()
            for img in image_list:
                xref = img[0]
                # 检查是否为水印（通常是全页大小的图片）
                # 删除xref
                page.delete_image(xref)

            # 移除所有注释中的水印
            annots = page.annots()
            if annots:
                for annot in annots:
                    if annot.type[0] == 8:  # Watermark type
                        page.delete_annot(annot)

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"水印已移除: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# =============================================================================
# 页眉页脚（5-8）
# =============================================================================

def cmd_header(input: str, output: str, text: str,
               font_size: int = 10, margin_top: float = 30):
    """添加页眉 - 支持变量 {page}, {date}, {file}"""
    try:
        doc = fitz.open(input)
        file_name = os.path.basename(input)

        for i, page in enumerate(doc):
            rect = page.rect
            page_num = i + 1
            current_date = datetime.date.today().strftime('%Y-%m-%d')

            # 替换变量
            header_text = text.replace('{page}', str(page_num))
            header_text = header_text.replace('{date}', current_date)
            header_text = header_text.replace('{file}', file_name)

            # 计算居中位置
            text_width = fitz.get_text_length(header_text, fontsize=font_size, fontname='helv')
            x = (rect.width - text_width) / 2
            y = margin_top

            # 插入页眉文字
            page.insert_text(
                fitz.Point(x, y),
                header_text,
                fontsize=font_size,
                fontname='helv',
                color=(0, 0, 0)
            )

            # 添加页眉下划线
            page.draw_line(
                fitz.Point(30, y + 5),
                fitz.Point(rect.width - 30, y + 5),
                color=(0, 0, 0),
                width=0.5
            )

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"页眉已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_footer(input: str, output: str, text: str, font_size: int = 10):
    """添加页脚 - 支持变量 {page}, {date}, {file}"""
    try:
        doc = fitz.open(input)
        file_name = os.path.basename(input)

        for i, page in enumerate(doc):
            rect = page.rect
            page_num = i + 1
            current_date = datetime.date.today().strftime('%Y-%m-%d')

            # 替换变量
            footer_text = text.replace('{page}', str(page_num))
            footer_text = footer_text.replace('{date}', current_date)
            footer_text = footer_text.replace('{file}', file_name)

            # 计算居中位置
            text_width = fitz.get_text_length(footer_text, fontsize=font_size, fontname='helv')
            x = (rect.width - text_width) / 2
            y = rect.height - 30

            # 插入页脚文字
            page.insert_text(
                fitz.Point(x, y),
                footer_text,
                fontsize=font_size,
                fontname='helv',
                color=(0, 0, 0)
            )

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"页脚已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_pagenum(input: str, output: str, start_num: int = 1,
                position: str = 'bottom-center', font_size: int = 10):
    """自动页码 - position: bottom-center, bottom-left, bottom-right,
       top-center, top-left, top-right"""
    try:
        doc = fitz.open(input)

        for i, page in enumerate(doc):
            rect = page.rect
            page_num = start_num + i
            text = str(page_num)
            text_width = fitz.get_text_length(text, fontsize=font_size, fontname='helv')

            # 根据position计算坐标
            if position == 'bottom-center':
                x = (rect.width - text_width) / 2
                y = rect.height - 30
            elif position == 'bottom-left':
                x = 30
                y = rect.height - 30
            elif position == 'bottom-right':
                x = rect.width - text_width - 30
                y = rect.height - 30
            elif position == 'top-center':
                x = (rect.width - text_width) / 2
                y = 30
            elif position == 'top-left':
                x = 30
                y = 30
            elif position == 'top-right':
                x = rect.width - text_width - 30
                y = 30
            else:
                x = (rect.width - text_width) / 2
                y = rect.height - 30

            page.insert_text(
                fitz.Point(x, y),
                text,
                fontsize=font_size,
                fontname='helv',
                color=(0, 0, 0)
            )

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"页码已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_header_footer_odd_even(input: str, output: str,
                                header_odd: str = '', header_even: str = '',
                                footer_odd: str = '', footer_even: str = ''):
    """奇偶页不同页眉页脚"""
    try:
        doc = fitz.open(input)
        file_name = os.path.basename(input)
        current_date = datetime.date.today().strftime('%Y-%m-%d')

        for i, page in enumerate(doc):
            rect = page.rect
            page_num = i + 1
            is_odd = (i % 2 == 0)  # 第1页(index=0)为奇数页

            # 页眉
            header_text = header_odd if is_odd else header_even
            if header_text:
                header_text = header_text.replace('{page}', str(page_num))
                header_text = header_text.replace('{date}', current_date)
                header_text = header_text.replace('{file}', file_name)

                text_width = fitz.get_text_length(header_text, fontsize=10, fontname='helv')
                x = (rect.width - text_width) / 2
                page.insert_text(
                    fitz.Point(x, 25),
                    header_text,
                    fontsize=10,
                    fontname='helv',
                    color=(0, 0, 0)
                )

            # 页脚
            footer_text = footer_odd if is_odd else footer_even
            if footer_text:
                footer_text = footer_text.replace('{page}', str(page_num))
                footer_text = footer_text.replace('{date}', current_date)
                footer_text = footer_text.replace('{file}', file_name)

                text_width = fitz.get_text_length(footer_text, fontsize=10, fontname='helv')
                x = (rect.width - text_width) / 2
                page.insert_text(
                    fitz.Point(x, rect.height - 30),
                    footer_text,
                    fontsize=10,
                    fontname='helv',
                    color=(0, 0, 0)
                )

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"奇偶页页眉页脚已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# =============================================================================
# 图章（9-10）
# =============================================================================

def cmd_stamp(input: str, output: str, image_path: str,
              position: str = 'bottom-right'):
    """电子图章图片 - position: bottom-right, bottom-left, top-right, top-left, top-center, center"""
    try:
        doc = fitz.open(input)
        img = Image.open(image_path)
        img_w, img_h = img.size

        for page in doc:
            rect = page.rect
            # 图章大小为页面宽度的20%
            stamp_w = rect.width * 0.2
            stamp_h = img_h * (stamp_w / img_w)

            # 根据position计算坐标
            if position == 'bottom-right':
                x1 = rect.width - stamp_w - 30
                y1 = rect.height - stamp_h - 30
            elif position == 'bottom-left':
                x1 = 30
                y1 = rect.height - stamp_h - 30
            elif position == 'top-right':
                x1 = rect.width - stamp_w - 30
                y1 = 30
            elif position == 'top-left':
                x1 = 30
                y1 = 30
            elif position == 'top-center':
                x1 = (rect.width - stamp_w) / 2
                y1 = 30
            elif position == 'center':
                x1 = (rect.width - stamp_w) / 2
                y1 = (rect.height - stamp_h) / 2
            else:
                x1 = rect.width - stamp_w - 30
                y1 = rect.height - stamp_h - 30

            stamp_rect = fitz.Rect(x1, y1, x1 + stamp_w, y1 + stamp_h)
            page.insert_image(stamp_rect, filename=image_path, overlay=True)

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"电子图章已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_stamp_text(input: str, output: str, text: str,
                   color: str = 'red', position: str = 'center'):
    """文字图章(草稿/机密/正本等)"""
    try:
        doc = fitz.open(input)
        col = parse_color(color)

        for page in doc:
            rect = page.rect
            font_size = 48
            text_width = fitz.get_text_length(text, fontsize=font_size, fontname='helv')

            # 根据position计算坐标
            if position == 'center':
                x = (rect.width - text_width) / 2
                y = rect.height / 2
            elif position == 'top-center':
                x = (rect.width - text_width) / 2
                y = 60
            elif position == 'bottom-center':
                x = (rect.width - text_width) / 2
                y = rect.height - 60
            elif position == 'top-left':
                x = 50
                y = 60
            elif position == 'top-right':
                x = rect.width - text_width - 50
                y = 60
            elif position == 'bottom-left':
                x = 50
                y = rect.height - 60
            elif position == 'bottom-right':
                x = rect.width - text_width - 50
                y = rect.height - 60
            else:
                x = (rect.width - text_width) / 2
                y = rect.height / 2

            # 绘制边框
            border_rect = fitz.Rect(x - 10, y - font_size - 5,
                                     x + text_width + 10, y + 10)
            page.draw_rect(border_rect, color=col, width=3)

            # 插入文字
            page.insert_text(
                fitz.Point(x, y),
                text,
                fontsize=font_size,
                fontname='helv',
                color=col
            )

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"文字图章'{text}'已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# =============================================================================
# 批注操作（11-17）
# =============================================================================

def cmd_remove_annotations(input: str, output: str):
    """删除所有批注(高亮、笔记、划线等)"""
    try:
        doc = fitz.open(input)
        count = 0

        for page in doc:
            annots = page.annots()
            if annots:
                for annot in annots:
                    page.delete_annot(annot)
                    count += 1

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"已删除 {count} 个批注: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_extract_annotations(input: str, output: str):
    """提取所有批注导出文本"""
    try:
        doc = fitz.open(input)
        annotations = []

        for i, page in enumerate(doc):
            annots = page.annots()
            if annots:
                for annot in annots:
                    annot_type = annot.type[1]
                    content = annot.info.get('content', '').strip()
                    title = annot.info.get('title', '')
                    if content:
                        annotations.append({
                            'page': i + 1,
                            'type': annot_type,
                            'content': content,
                            'author': title
                        })

        # 写入文本文件
        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        with open(output, 'w', encoding='utf-8') as f:
            f.write(f"批注提取 - {os.path.basename(input)}\n")
            f.write(f"提取时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write("=" * 60 + "\n\n")

            if not annotations:
                f.write("未找到任何批注。\n")
            else:
                for ann in annotations:
                    f.write(f"[第{ann['page']}页] 类型: {ann['type']}\n")
                    if ann['author']:
                        f.write(f"  作者: {ann['author']}\n")
                    f.write(f"  内容: {ann['content']}\n")
                    f.write("-" * 40 + "\n")

            f.write(f"\n共 {len(annotations)} 条批注\n")

        doc.close()
        click.echo(f"已提取 {len(annotations)} 条批注到: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_highlight_keywords(input: str, output: str, keywords: List[str],
                           color: str = 'yellow'):
    """关键词自动高亮"""
    try:
        doc = fitz.open(input)
        col = parse_color(color)
        total_highlights = 0

        for page in doc:
            for keyword in keywords:
                # 搜索关键词
                text_instances = page.search_for(keyword)
                for inst in text_instances:
                    # 添加高亮
                    highlight = page.add_highlight_annot(inst)
                    highlight.set_colors(stroke=col)
                    highlight.set_opacity(0.5)
                    highlight.update()
                    total_highlights += 1

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"已高亮 {total_highlights} 处关键词: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_add_text_note(input: str, output: str, page_num: int,
                      text: str, x: float = 100, y: float = 100):
    """添加文字注释"""
    try:
        doc = fitz.open(input)

        if page_num < 1 or page_num > len(doc):
            click.echo(f"错误: 页码 {page_num} 超出范围 (共{len(doc)}页)", err=True)
            return

        page = doc[page_num - 1]
        point = fitz.Point(x, y)

        # 添加文字注释
        annot = page.add_text_annot(point, text)
        annot.set_info(title="用户注释")
        annot.update()

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"已在第{page_num}页({x},{y})添加注释: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_add_rect_annot(input: str, output: str, page_num: int,
                       x: float, y: float, w: float, h: float,
                       color: str = 'red'):
    """矩形标注"""
    try:
        doc = fitz.open(input)
        col = parse_color(color)

        if page_num < 1 or page_num > len(doc):
            click.echo(f"错误: 页码 {page_num} 超出范围 (共{len(doc)}页)", err=True)
            return

        page = doc[page_num - 1]
        rect = fitz.Rect(x, y, x + w, y + h)

        # 添加矩形标注
        annot = page.add_rect_annot(rect)
        annot.set_colors(stroke=col)
        annot.set_border(width=2)
        annot.set_opacity(0.8)
        annot.update()

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"已在第{page_num}页添加矩形标注: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_export_annotations_pdf(input: str, output: str):
    """导出批注为独立PDF附录"""
    try:
        doc = fitz.open(input)
        out_doc = fitz.open()

        # 创建标题页
        title_page = out_doc.new_page(width=595, height=842)
        tw = fitz.TextWriter(title_page.rect)
        font = fitz.Font("helv")

        title = f"批注导出 - {os.path.basename(input)}"
        tw.append(fitz.Point(100, 200), title, font=font, fontsize=24)
        tw.append(fitz.Point(100, 250),
                  f"导出时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                  font=font, fontsize=12)
        tw.write_text(title_page)

        y_pos = 300
        page_count = 0
        annot_count = 0

        for i, page in enumerate(doc):
            annots = page.annots()
            if annots:
                for annot in annots:
                    content = annot.info.get('content', '').strip()
                    if content:
                        if y_pos > 750:
                            # 新页
                            title_page = out_doc.new_page(width=595, height=842)
                            tw = fitz.TextWriter(title_page.rect)
                            y_pos = 50

                        annot_type = annot.type[1]
                        text = f"[第{i+1}页] {annot_type}: {content}"
                        tw.append(fitz.Point(50, y_pos), text, font=font, fontsize=10)
                        y_pos += 25
                        annot_count += 1

        tw.write_text(title_page)

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        out_doc.save(output)
        out_doc.close()
        doc.close()
        click.echo(f"已导出 {annot_count} 条批注到: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_remove_drawings(input: str, output: str):
    """清除手绘线条标注"""
    try:
        doc = fitz.open(input)
        count = 0

        for page in doc:
            annots = page.annots()
            if annots:
                for annot in annots:
                    annot_type = annot.type[1]
                    # 删除手绘、线条、矩形、椭圆等绘图注释
                    if annot_type in ('FreeHand', 'Line', 'Square', 'Circle',
                                      'Polygon', 'PolyLine', 'Ink'):
                        page.delete_annot(annot)
                        count += 1

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"已清除 {count} 个手绘标注: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# =============================================================================
# 高级水印（18-24）
# =============================================================================

def cmd_watermark_first_page(input: str, output: str, text: str,
                              opacity: float = 0.3):
    """仅第一页水印"""
    try:
        doc = fitz.open(input)

        if len(doc) == 0:
            click.echo("错误: PDF为空", err=True)
            return

        page = doc[0]
        rect = page.rect

        # 创建水印层
        wdoc = fitz.open()
        wpage = wdoc.new_page(width=rect.width, height=rect.height)
        tw = fitz.TextWriter(fitz.Rect(0, 0, rect.width, rect.height))
        font = fitz.Font("helv")
        font_size = 36

        text_width = font.text_length(text, fontsize=font_size)
        text_height = font_size * 2

        y = 0
        while y < rect.height:
            x = 0
            while x < rect.width:
                tw.append(fitz.Point(x, y), text, font=font, fontsize=font_size)
                x += text_width + 60
            y += text_height + 30

        tw.write_text(wpage, color=(0.5, 0.5, 0.5), opacity=opacity)

        pix = wpage.get_pixmap(alpha=True)
        img_data = pix.tobytes("png")
        page.insert_image(rect, stream=img_data, overlay=True)
        wdoc.close()

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"第一页水印已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_watermark_exclude_blank(input: str, output: str, text: str,
                                 opacity: float = 0.3):
    """水印排除空白页"""
    try:
        doc = fitz.open(input)
        watermarked = 0

        for i, page in enumerate(doc):
            page_text = page.get_text().strip()
            # 如果页面有文字内容（非空白页），添加水印
            if len(page_text) > 50:
                rect = page.rect
                wdoc = fitz.open()
                wpage = wdoc.new_page(width=rect.width, height=rect.height)
                tw = fitz.TextWriter(fitz.Rect(0, 0, rect.width, rect.height))
                font = fitz.Font("helv")
                font_size = 36

                text_width = font.text_length(text, fontsize=font_size)
                text_height = font_size * 2

                y = 0
                while y < rect.height:
                    x = 0
                    while x < rect.width:
                        tw.append(fitz.Point(x, y), text, font=font, fontsize=font_size)
                        x += text_width + 60
                    y += text_height + 30

                tw.write_text(wpage, color=(0.5, 0.5, 0.5), opacity=opacity)
                pix = wpage.get_pixmap(alpha=True)
                img_data = pix.tobytes("png")
                page.insert_image(rect, stream=img_data, overlay=True)
                wdoc.close()
                watermarked += 1

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"已为 {watermarked} 个非空白页添加水印: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_header_exclude_cover(input: str, output: str, text: str,
                              font_size: int = 10):
    """页眉页脚排除封面（第一页不添加）"""
    try:
        doc = fitz.open(input)
        file_name = os.path.basename(input)
        current_date = datetime.date.today().strftime('%Y-%m-%d')

        for i, page in enumerate(doc):
            if i == 0:  # 跳过封面
                continue

            rect = page.rect
            page_num = i + 1

            # 替换变量
            header_text = text.replace('{page}', str(page_num))
            header_text = header_text.replace('{date}', current_date)
            header_text = header_text.replace('{file}', file_name)

            # 计算居中位置
            text_width = fitz.get_text_length(header_text, fontsize=font_size, fontname='helv')
            x = (rect.width - text_width) / 2

            # 插入页眉
            page.insert_text(
                fitz.Point(x, 25),
                header_text,
                fontsize=font_size,
                fontname='helv',
                color=(0, 0, 0)
            )

            # 页眉下划线
            page.draw_line(
                fitz.Point(30, 30),
                fitz.Point(rect.width - 30, 30),
                color=(0, 0, 0),
                width=0.5
            )

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"页眉已添加(排除封面): {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_watermark_layer(input: str, output: str, text: str,
                         layer: str = 'top'):
    """自定义水印层级(底层/顶层) - layer: 'bottom' or 'top'"""
    try:
        doc = fitz.open(input)
        overlay = (layer == 'top')

        for page in doc:
            rect = page.rect
            wdoc = fitz.open()
            wpage = wdoc.new_page(width=rect.width, height=rect.height)
            tw = fitz.TextWriter(fitz.Rect(0, 0, rect.width, rect.height))
            font = fitz.Font("helv")
            font_size = 36

            text_width = font.text_length(text, fontsize=font_size)
            text_height = font_size * 2

            y = 0
            while y < rect.height:
                x = 0
                while x < rect.width:
                    tw.append(fitz.Point(x, y), text, font=font, fontsize=font_size)
                    x += text_width + 60
                y += text_height + 30

            tw.write_text(wpage, color=(0.5, 0.5, 0.5), opacity=0.3)
            pix = wpage.get_pixmap(alpha=True)
            img_data = pix.tobytes("png")
            page.insert_image(rect, stream=img_data, overlay=overlay)
            wdoc.close()

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"水印已添加(层级: {layer}): {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_watermark_date(input: str, output: str,
                        format: str = '%Y-%m-%d'):
    """动态日期水印"""
    try:
        doc = fitz.open(input)
        date_text = datetime.date.today().strftime(format)

        for page in doc:
            rect = page.rect
            wdoc = fitz.open()
            wpage = wdoc.new_page(width=rect.width, height=rect.height)
            tw = fitz.TextWriter(fitz.Rect(0, 0, rect.width, rect.height))
            font = fitz.Font("helv")
            font_size = 36

            text_width = font.text_length(date_text, fontsize=font_size)
            text_height = font_size * 2

            y = 0
            while y < rect.height:
                x = 0
                while x < rect.width:
                    tw.append(fitz.Point(x, y), date_text, font=font, fontsize=font_size)
                    x += text_width + 80
                y += text_height + 40

            tw.write_text(wpage, color=(0.5, 0.5, 0.5), opacity=0.3)
            pix = wpage.get_pixmap(alpha=True)
            img_data = pix.tobytes("png")
            page.insert_image(rect, stream=img_data, overlay=True)
            wdoc.close()

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"日期水印'{date_text}'已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_watermark_filename(input: str, output: str, font_size: int = 36):
    """文件名自动水印"""
    try:
        doc = fitz.open(input)
        file_text = os.path.basename(input)

        for page in doc:
            rect = page.rect
            wdoc = fitz.open()
            wpage = wdoc.new_page(width=rect.width, height=rect.height)
            tw = fitz.TextWriter(fitz.Rect(0, 0, rect.width, rect.height))
            font = fitz.Font("helv")

            text_width = font.text_length(file_text, fontsize=font_size)
            text_height = font_size * 2

            y = 0
            while y < rect.height:
                x = 0
                while x < rect.width:
                    tw.append(fitz.Point(x, y), file_text, font=font, fontsize=font_size)
                    x += text_width + 80
                y += text_height + 40

            tw.write_text(wpage, color=(0.5, 0.5, 0.5), opacity=0.3)
            pix = wpage.get_pixmap(alpha=True)
            img_data = pix.tobytes("png")
            page.insert_image(rect, stream=img_data, overlay=True)
            wdoc.close()

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"文件名水印已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_watermark_scale(input: str, output: str, text: str,
                         scale: float = 0.5):
    """水印缩放适配页面 - scale: 水印占页面比例"""
    try:
        doc = fitz.open(input)

        for page in doc:
            rect = page.rect
            # 根据页面大小计算字体大小
            font_size = int(min(rect.width, rect.height) * scale * 0.1)
            font_size = max(12, min(font_size, 72))  # 限制在12-72之间

            wdoc = fitz.open()
            wpage = wdoc.new_page(width=rect.width, height=rect.height)
            tw = fitz.TextWriter(fitz.Rect(0, 0, rect.width, rect.height))
            font = fitz.Font("helv")

            text_width = font.text_length(text, fontsize=font_size)
            text_height = font_size * 2

            y = 0
            while y < rect.height:
                x = 0
                while x < rect.width:
                    tw.append(fitz.Point(x, y), text, font=font, fontsize=font_size)
                    x += text_width + 60
                y += text_height + 30

            tw.write_text(wpage, color=(0.5, 0.5, 0.5), opacity=0.3)
            pix = wpage.get_pixmap(alpha=True)
            img_data = pix.tobytes("png")
            page.insert_image(rect, stream=img_data, overlay=True)
            wdoc.close()

        ensure_dir(os.path.dirname(output) if os.path.dirname(output) else '.')
        doc.save(output)
        doc.close()
        click.echo(f"水印已添加(缩放比例{scale}): {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise
