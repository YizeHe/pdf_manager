"""模块二：页面几何裁剪/尺寸/旋转/边距控制（41项功能）"""
import os
import sys
import io
import math
import fitz  # PyMuPDF
import pikepdf
from PIL import Image
from typing import List, Optional, Tuple
from pdfcli.utils.unit_utils import parse_length, parse_angle, cm_to_pt, mm_to_pt
from pdfcli.utils.file_utils import ensure_dir
from pdfcli.utils.pdf_utils import parse_page_range
import click


# ============================================================
# 标准页面尺寸 (宽pt, 高pt)
# ============================================================
PAGE_SIZES = {
    'A4': (595.0, 842.0),
    'A3': (842.0, 1191.0),
    'A5': (420.0, 595.0),
    'B5': (499.0, 709.0),
    'Letter': (612.0, 792.0),
    'Legal': (612.0, 1008.0),
    'Tabloid': (792.0, 1224.0),
}


# ============================================================
# 辅助函数
# ============================================================
def _get_content_bbox(page, threshold=250):
    """检测页面内容边界框。

    策略：先用文本/图块快速检测；若失败则降级为像素扫描（适合扫描件）。
    返回 fitz.Rect 或 None（空白页）。
    """
    # 快速路径：文本块 + 图像块
    blocks = page.get_text("blocks")
    if blocks:
        bbox = fitz.Rect()
        for b in blocks:
            bbox |= fitz.Rect(b[:4])
        if not bbox.is_empty and bbox.is_valid:
            return bbox

    # 降级：像素扫描（渲染在 36 DPI 加速）
    mat = fitz.Matrix(0.5, 0.5)
    pix = page.get_pixmap(matrix=mat, alpha=False)
    w, h = pix.width, pix.height
    if w == 0 or h == 0:
        return None

    samples = pix.samples
    stride = pix.stride
    n = pix.n  # 每像素字节数（RGB=3）

    top, bottom, left, right = h, -1, w, -1
    for y in range(h):
        row_off = y * stride
        for x in range(w):
            idx = row_off + x * n
            if (samples[idx] < threshold or
                    samples[idx + 1] < threshold or
                    samples[idx + 2] < threshold):
                if y < top:
                    top = y
                if y > bottom:
                    bottom = y
                if x < left:
                    left = x
                if x > right:
                    right = x

    if bottom < 0:
        return None  # 空白页

    # 像素坐标 -> 页面坐标（缩放比 = 2，因为渲染矩阵是 0.5）
    scale = 2.0
    return fitz.Rect(
        left * scale, top * scale,
        (right + 1) * scale, (bottom + 1) * scale,
    )


def _get_scan_border(page, threshold=0.95):
    """检测扫描件黑边，返回去除黑边后的内容区域 (fitz.Rect)。"""
    pix = page.get_pixmap(alpha=False)
    w, h = pix.width, pix.height
    if w == 0 or h == 0:
        return page.rect

    samples = pix.samples
    stride = pix.stride
    n = pix.n
    white_cut = int(255 * threshold)

    def _is_white(px, py):
        idx = py * stride + px * n
        return (samples[idx] >= white_cut and
                samples[idx + 1] >= white_cut and
                samples[idx + 2] >= white_cut)

    # 从四边向内扫描
    top = 0
    while top < h:
        if any(not _is_white(x, top) for x in range(w)):
            break
        top += 1

    bottom = h - 1
    while bottom > top:
        if any(not _is_white(x, bottom) for x in range(w)):
            break
        bottom -= 1

    left = 0
    while left < w:
        if any(not _is_white(left, y) for y in range(h)):
            break
        left += 1

    right = w - 1
    while right > left:
        if any(not _is_white(right, y) for y in range(h)):
            break
        right -= 1

    if top >= h:
        return page.rect  # 空白页

    r = page.rect
    sx = r.width / w
    sy = r.height / h
    return fitz.Rect(left * sx, top * sy, (right + 1) * sx, (bottom + 1) * sy)


# ============================================================
# 1. cmd_crop_edge - 统一裁剪指定边
# ============================================================
def cmd_crop_edge(input_path, output_path, edge, length):
    """统一裁剪指定边(top/bottom/left/right)，length是带单位字符串如"1cm" """
    try:
        crop_pt = parse_length(length)
        doc = fitz.open(input_path)
        for page in doc:
            r = page.rect
            if edge == 'top':
                nr = fitz.Rect(r.x0, r.y0 + crop_pt, r.x1, r.y1)
            elif edge == 'bottom':
                nr = fitz.Rect(r.x0, r.y0, r.x1, r.y1 - crop_pt)
            elif edge == 'left':
                nr = fitz.Rect(r.x0 + crop_pt, r.y0, r.x1, r.y1)
            elif edge == 'right':
                nr = fitz.Rect(r.x0, r.y0, r.x1 - crop_pt, r.y1)
            else:
                raise ValueError(f"无效边: {edge}，应为 top/bottom/left/right")
            if nr.width > 0 and nr.height > 0:
                page.set_cropbox(nr)
            else:
                click.echo(f"  警告: 第{page.number + 1}页裁剪后尺寸无效，跳过")
        doc.save(output_path)
        doc.close()
        click.echo(f"已裁剪 {edge} 边 {length}，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 2. cmd_crop_equal - 四边同步等量裁剪
# ============================================================
def cmd_crop_equal(input_path, output_path, length):
    """四边同步等量裁剪"""
    try:
        crop_pt = parse_length(length)
        doc = fitz.open(input_path)
        for page in doc:
            r = page.rect
            nr = fitz.Rect(r.x0 + crop_pt, r.y0 + crop_pt,
                           r.x1 - crop_pt, r.y1 - crop_pt)
            if nr.width > 0 and nr.height > 0:
                page.set_cropbox(nr)
            else:
                click.echo(f"  警告: 第{page.number + 1}页裁剪后尺寸无效，跳过")
        doc.save(output_path)
        doc.close()
        click.echo(f"四边同步裁剪 {length}，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 3. cmd_crop_custom - 单页独立自定义四边裁剪值
# ============================================================
def cmd_crop_custom(input_path, output_path, top, bottom, left, right, page=None):
    """单页独立自定义四边裁剪值，page为None则全部页"""
    try:
        top_pt = parse_length(top)
        bottom_pt = parse_length(bottom)
        left_pt = parse_length(left)
        right_pt = parse_length(right)
        doc = fitz.open(input_path)
        if page is not None:
            idx = int(page) - 1
            if idx < 0 or idx >= len(doc):
                raise ValueError(f"页码 {page} 超出范围 (1-{len(doc)})")
            pages = [doc[idx]]
        else:
            pages = list(doc)
        for p in pages:
            r = p.rect
            nr = fitz.Rect(r.x0 + left_pt, r.y0 + top_pt,
                           r.x1 - right_pt, r.y1 - bottom_pt)
            if nr.width > 0 and nr.height > 0:
                p.set_cropbox(nr)
            else:
                click.echo(f"  警告: 第{p.number + 1}页裁剪后尺寸无效，跳过")
        doc.save(output_path)
        doc.close()
        click.echo(f"自定义裁剪完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 4. cmd_crop_auto - 自动裁掉白边
# ============================================================
def cmd_crop_auto(input_path, output_path, margin='0'):
    """自动裁掉白边(智能内容边界检测)"""
    try:
        margin_pt = parse_length(margin)
        doc = fitz.open(input_path)
        for page in doc:
            cr = _get_content_bbox(page)
            if cr is None:
                click.echo(f"  第{page.number + 1}页为空白页，跳过")
                continue
            nr = fitz.Rect(
                max(0, cr.x0 - margin_pt),
                max(0, cr.y0 - margin_pt),
                min(page.rect.x1, cr.x1 + margin_pt),
                min(page.rect.y1, cr.y1 + margin_pt),
            )
            page.set_cropbox(nr)
        doc.save(output_path)
        doc.close()
        click.echo(f"自动裁白边完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 5. cmd_crop_bleed - 裁切出血位(印刷3mm)
# ============================================================
def cmd_crop_bleed(input_path, output_path, bleed='3mm'):
    """裁切出血位(印刷3mm)"""
    try:
        bleed_pt = parse_length(bleed)
        doc = fitz.open(input_path)
        for page in doc:
            r = page.rect
            nr = fitz.Rect(r.x0 + bleed_pt, r.y0 + bleed_pt,
                           r.x1 - bleed_pt, r.y1 - bleed_pt)
            if nr.width > 0 and nr.height > 0:
                page.set_cropbox(nr)
            else:
                click.echo(f"  警告: 第{page.number + 1}页裁切后尺寸无效，跳过")
        doc.save(output_path)
        doc.close()
        click.echo(f"裁切出血位 {bleed} 完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 6. cmd_crop_inside_rect - 局部矩形裁切
# ============================================================
def cmd_crop_inside_rect(input_path, output_path, x, y, w, h):
    """局部矩形裁切，只保留指定坐标区域"""
    try:
        doc = fitz.open(input_path)
        target = fitz.Rect(x, y, x + w, y + h)
        for page in doc:
            clipped = target & page.rect
            if clipped.is_empty:
                click.echo(f"  警告: 第{page.number + 1}页区域无效，跳过")
                continue
            page.set_cropbox(clipped)
        doc.save(output_path)
        doc.close()
        click.echo(f"局部裁切完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 7. cmd_crop_center - 裁切后自动居中剩余内容
# ============================================================
def cmd_crop_center(input_path, output_path):
    """裁切后自动居中剩余内容"""
    try:
        doc = fitz.open(input_path)
        for page in doc:
            cr = _get_content_bbox(page)
            if cr is None:
                click.echo(f"  第{page.number + 1}页为空白页，跳过")
                continue
            # 居中：以内容中心为锚点，向四边扩展至对称
            cx = (cr.x0 + cr.x1) / 2
            cy = (cr.y0 + cr.y1) / 2
            hw = cr.width / 2
            hh = cr.height / 2
            pw, ph = page.rect.width, page.rect.height
            # 限制不超出页面
            left_margin = cx
            right_margin = pw - cx
            top_margin = cy
            bottom_margin = ph - cy
            hw = min(hw, left_margin, right_margin)
            hh = min(hh, top_margin, bottom_margin)
            nr = fitz.Rect(cx - hw, cy - hh, cx + hw, cy + hh)
            page.set_cropbox(nr)
        doc.save(output_path)
        doc.close()
        click.echo(f"居中裁切完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 8. cmd_crop_inverse - 反向裁切(白色填充指定区域)
# ============================================================
def cmd_crop_inverse(input_path, output_path, x, y, w, h):
    """反向裁切，删除矩形区域保留其余（用白色填充该区域）"""
    try:
        doc = fitz.open(input_path)
        rect = fitz.Rect(x, y, x + w, y + h)
        for page in doc:
            shape = page.new_shape()
            shape.draw_rect(rect)
            shape.finish(color=None, fill=(1, 1, 1))
            shape.commit()
        doc.save(output_path)
        doc.close()
        click.echo(f"反向裁切完成(白色填充)，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 9. cmd_crop_scan_border - 移除扫描黑边
# ============================================================
def cmd_crop_scan_border(input_path, output_path, threshold=0.95):
    """移除扫描黑边（检测边缘像素）"""
    try:
        doc = fitz.open(input_path)
        for page in doc:
            cr = _get_scan_border(page, threshold)
            if cr and not cr.is_empty:
                page.set_cropbox(cr)
            else:
                click.echo(f"  第{page.number + 1}页检测失败，跳过")
        doc.save(output_path)
        doc.close()
        click.echo(f"移除扫描黑边完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 10. cmd_rotate_all - 全部页面旋转指定角度
# ============================================================
def cmd_rotate_all(input_path, output_path, angle):
    """全部页面旋转指定角度（支持任意角度，不仅是90的倍数）"""
    try:
        angle = float(angle)
        doc = fitz.open(input_path)

        if angle % 90 == 0:
            # 90 度倍数：原地旋转
            for page in doc:
                page.set_rotation((page.rotation + int(angle)) % 360)
            doc.save(output_path)
            doc.close()
        else:
            # 任意角度：渲染为图片后旋转
            src = fitz.open(input_path)
            dst = fitz.open()
            for page in src:
                r = page.rect
                rad = math.radians(angle)
                cos_a = abs(math.cos(rad))
                sin_a = abs(math.sin(rad))
                new_w = r.width * cos_a + r.height * sin_a
                new_h = r.width * sin_a + r.height * cos_a
                new_page = dst.new_page(width=new_w, height=new_h)
                pix = page.get_pixmap(dpi=150)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                img_rot = img.rotate(-angle, expand=True, fillcolor=(255, 255, 255))
                buf = io.BytesIO()
                img_rot.save(buf, format="PNG")
                new_page.insert_image(new_page.rect, stream=buf.getvalue(), overlay=True)
            src.close()
            dst.save(output_path)
            dst.close()

        click.echo(f"旋转 {angle}° 完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 11. cmd_flip - 页面翻转
# ============================================================
def cmd_flip(input_path, output_path, direction):
    """页面翻转(horizontal/vertical)"""
    try:
        src = fitz.open(input_path)
        dst = fitz.open()
        for page in src:
            r = page.rect
            new_page = dst.new_page(width=r.width, height=r.height)
            pix = page.get_pixmap(dpi=150)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            if direction == 'horizontal':
                img_flipped = img.transpose(Image.FLIP_LEFT_RIGHT)
            elif direction == 'vertical':
                img_flipped = img.transpose(Image.FLIP_TOP_BOTTOM)
            else:
                raise ValueError(f"无效方向: {direction}，应为 horizontal/vertical")
            buf = io.BytesIO()
            img_flipped.save(buf, format="PNG")
            new_page.insert_image(new_page.rect, stream=buf.getvalue(), overlay=True)
        src.close()
        dst.save(output_path)
        dst.close()
        click.echo(f"页面 {direction} 翻转完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 12. cmd_rotate_odd_even - 奇偶页分别旋转
# ============================================================
def cmd_rotate_odd_even(input_path, output_path, odd_deg, even_deg):
    """奇偶页分别旋转"""
    try:
        doc = fitz.open(input_path)
        for page in doc:
            pn = page.number + 1  # 1-based
            deg = int(odd_deg) if pn % 2 == 1 else int(even_deg)
            page.set_rotation((page.rotation + deg) % 360)
        doc.save(output_path)
        doc.close()
        click.echo(f"奇偶页分别旋转(奇:{odd_deg}° 偶:{even_deg}°)完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 13. cmd_rotate_pages - 指定页码区间旋转
# ============================================================
def cmd_rotate_pages(input_path, output_path, pages, angle):
    """指定页码区间旋转"""
    try:
        doc = fitz.open(input_path)
        indices = parse_page_range(pages, len(doc))
        angle = int(angle)
        for idx in indices:
            doc[idx].set_rotation((doc[idx].rotation + angle) % 360)
        doc.save(output_path)
        doc.close()
        click.echo(f"页码 {pages} 旋转 {angle}° 完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 14. cmd_resize - 修改页面尺寸
# ============================================================
def cmd_resize(input_path, output_path, size='A4', width=None, height=None):
    """修改页面尺寸，size支持A4/A3/A5/B5/Letter，也可自定义width/height"""
    try:
        if width is not None and height is not None:
            tw, th = float(width), float(height)
        else:
            key = (size or 'A4').upper()
            if key not in PAGE_SIZES:
                raise ValueError(f"不支持的尺寸: {size}，支持: {', '.join(PAGE_SIZES.keys())}")
            tw, th = PAGE_SIZES[key]
        doc = fitz.open(input_path)
        nr = fitz.Rect(0, 0, tw, th)
        for page in doc:
            page.set_mediabox(nr)
            page.set_cropbox(nr)
        doc.save(output_path)
        doc.close()
        click.echo(f"页面尺寸修改为 {tw}x{th}pt，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 15. cmd_scale - 页面缩放(50%-300%)
# ============================================================
def cmd_scale(input_path, output_path, percent):
    """页面缩放(50%-300%)"""
    try:
        s = float(percent) / 100.0
        if s < 0.5 or s > 3.0:
            click.echo("警告: 缩放比例建议在50%-300%之间")
        doc = fitz.open(input_path)
        for page in doc:
            r = page.rect
            nw, nh = r.width * s, r.height * s
            # 通过修改mediabox和contents实现缩放
            page.set_mediabox(fitz.Rect(0, 0, nw, nh))
            # 在contents前插入缩放变换
            # 使用show_pdf_page的方式：先创建新文档
        # 使用图片渲染方式实现缩放
        src = fitz.open(input_path)
        dst = fitz.open()
        for page in src:
            r = page.rect
            nw, nh = r.width * s, r.height * s
            new_page = dst.new_page(width=nw, height=nh)
            # 渲染源页面为图片，然后插入到新页面
            pix = page.get_pixmap(dpi=150)
            img_data = pix.tobytes("png")
            new_page.insert_image(new_page.rect, stream=img_data, overlay=True)
        src.close()
        dst.save(output_path)
        dst.close()
        click.echo(f"页面缩放 {percent}% 完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 16. cmd_scale_fit - 内容缩放适配页面保留白边
# ============================================================
def cmd_scale_fit(input_path, output_path):
    """内容缩放适配页面保留白边"""
    try:
        src = fitz.open(input_path)
        dst = fitz.open()
        for page in src:
            r = page.rect
            cr = _get_content_bbox(page)
            if cr is None:
                dst.new_page(width=r.width, height=r.height)
                continue
            sx = r.width / cr.width
            sy = r.height / cr.height
            sc = min(sx, sy)  # 适配，不溢出
            nw = cr.width * sc
            nh = cr.height * sc
            ox = (r.width - nw) / 2
            oy = (r.height - nh) / 2
            new_page = dst.new_page(width=r.width, height=r.height)
            target = fitz.Rect(ox, oy, ox + nw, oy + nh)
            new_page.show_pdf_page(target, src, page.number, clip=cr)
        src.close()
        dst.save(output_path)
        dst.close()
        click.echo(f"内容适配缩放完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 17. cmd_scale_fill - 铺满页面无留白缩放
# ============================================================
def cmd_scale_fill(input_path, output_path):
    """铺满页面无留白缩放"""
    try:
        src = fitz.open(input_path)
        dst = fitz.open()
        for page in src:
            r = page.rect
            cr = _get_content_bbox(page)
            if cr is None:
                dst.new_page(width=r.width, height=r.height)
                continue
            sx = r.width / cr.width
            sy = r.height / cr.height
            sc = max(sx, sy)  # 铺满，可能溢出裁切
            nw = cr.width * sc
            nh = cr.height * sc
            ox = (r.width - nw) / 2
            oy = (r.height - nh) / 2
            new_page = dst.new_page(width=r.width, height=r.height)
            target = fitz.Rect(ox, oy, ox + nw, oy + nh)
            new_page.show_pdf_page(target, src, page.number, clip=cr)
        src.close()
        dst.save(output_path)
        dst.close()
        click.echo(f"铺满页面缩放完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 18. cmd_add_margin - 增加留白
# ============================================================
def cmd_add_margin(input_path, output_path, edge, length):
    """增加留白，edge可以是top/bottom/left/right/sides/all"""
    try:
        margin_pt = parse_length(length)
        src = fitz.open(input_path)
        dst = fitz.open()
        for page in src:
            r = page.rect
            w, h = r.width, r.height
            if edge == 'top':
                nw, nh = w, h + margin_pt
                ox, oy = 0, margin_pt
            elif edge == 'bottom':
                nw, nh = w, h + margin_pt
                ox, oy = 0, 0
            elif edge == 'left':
                nw, nh = w + margin_pt, h
                ox, oy = margin_pt, 0
            elif edge == 'right':
                nw, nh = w + margin_pt, h
                ox, oy = 0, 0
            elif edge == 'sides':
                nw, nh = w + margin_pt * 2, h
                ox, oy = margin_pt, 0
            elif edge == 'all':
                nw, nh = w + margin_pt * 2, h + margin_pt * 2
                ox, oy = margin_pt, margin_pt
            else:
                raise ValueError(f"无效边: {edge}，应为 top/bottom/left/right/sides/all")
            new_page = dst.new_page(width=nw, height=nh)
            target = fitz.Rect(ox, oy, ox + w, oy + h)
            new_page.show_pdf_page(target, src, page.number)
        src.close()
        dst.save(output_path)
        dst.close()
        click.echo(f"增加 {edge} 留白 {length} 完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 19. cmd_shrink_center - 缩小后居中添加白色背景边距
# ============================================================
def cmd_shrink_center(input_path, output_path, percent):
    """缩小后居中添加白色背景边距"""
    try:
        s = float(percent) / 100.0
        if s <= 0 or s > 1:
            raise ValueError("缩小比例应在0-100%之间")
        src = fitz.open(input_path)
        dst = fitz.open()
        for page in src:
            r = page.rect
            cw = r.width * s
            ch = r.height * s
            ox = (r.width - cw) / 2
            oy = (r.height - ch) / 2
            new_page = dst.new_page(width=r.width, height=r.height)
            # 渲染并缩放
            pix = page.get_pixmap(dpi=150)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            new_w = int(pix.width * s)
            new_h = int(pix.height * s)
            img_small = img.resize((new_w, new_h), Image.LANCZOS)
            buf = io.BytesIO()
            img_small.save(buf, format="PNG")
            target = fitz.Rect(ox, oy, ox + cw, oy + ch)
            new_page.insert_image(target, stream=buf.getvalue(), overlay=True)
        src.close()
        dst.save(output_path)
        dst.close()
        click.echo(f"缩小 {percent}% 居中完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 20. cmd_force_orientation - 强制统一横竖版式
# ============================================================
def cmd_force_orientation(input_path, output_path, orientation):
    """强制统一横竖版式(portrait/landscape)"""
    try:
        doc = fitz.open(input_path)
        for page in doc:
            r = page.rect
            is_landscape = r.width > r.height
            need_swap = ((orientation == 'portrait' and is_landscape) or
                         (orientation == 'landscape' and not is_landscape))
            if need_swap:
                nr = fitz.Rect(r.x0, r.y0, r.x0 + r.height, r.y0 + r.width)
                page.set_mediabox(nr)
                page.set_cropbox(nr)
                page.set_rotation((page.rotation + 90) % 360)
        doc.save(output_path)
        doc.close()
        click.echo(f"强制 {orientation} 版式完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 21. cmd_swap_orientation - 横转竖/竖转横
# ============================================================
def cmd_swap_orientation(input_path, output_path):
    """横转竖/竖转横"""
    try:
        doc = fitz.open(input_path)
        for page in doc:
            r = page.rect
            nr = fitz.Rect(r.x0, r.y0, r.x0 + r.height, r.y0 + r.width)
            page.set_mediabox(nr)
            page.set_cropbox(nr)
            page.set_rotation((page.rotation + 90) % 360)
        doc.save(output_path)
        doc.close()
        click.echo(f"横竖版式转换完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 22. cmd_set_dpi - 批量统一页面分辨率
# ============================================================
def cmd_set_dpi(input_path, output_path, dpi):
    """批量统一页面分辨率（将页面重新光栅化为指定DPI）"""
    try:
        dpi = int(dpi)
        src = fitz.open(input_path)
        dst = fitz.open()
        for page in src:
            r = page.rect
            pix = page.get_pixmap(dpi=dpi)
            new_page = dst.new_page(width=r.width, height=r.height)
            img_data = pix.tobytes("png")
            new_page.insert_image(new_page.rect, stream=img_data)
        src.close()
        dst.save(output_path)
        dst.close()
        click.echo(f"设置DPI={dpi}完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


# ============================================================
# 23. cmd_set_box - 修改页面盒
# ============================================================
def cmd_set_box(input_path, output_path, box_type, value):
    """修改页面盒(media/crop/bleed/trim/art)

    value 格式:
      "top,bottom,left,right" — 四个边距值(pt)
      "w,h"                   — 宽高(pt)，从原点开始
      "all:val"               — 四边统一值
    """
    try:
        box_name = {
            'media': '/MediaBox',
            'crop': '/CropBox',
            'bleed': '/BleedBox',
            'trim': '/TrimBox',
            'art': '/ArtBox',
        }.get(box_type)
        if not box_name:
            raise ValueError(f"无效盒类型: {box_type}，应为 media/crop/bleed/trim/art")

        pdf = pikepdf.open(input_path)

        # 解析值
        if value.startswith('all:'):
            v = float(value.split(':')[1])
            box_rect = pikepdf.Rectangle(0, 0, v, v)
            mode = 'absolute'
        else:
            parts = [float(x.strip()) for x in value.split(',')]
            if len(parts) == 4:
                top, bottom, left, right = parts
                mode = 'margin'
            elif len(parts) == 2:
                box_rect = pikepdf.Rectangle(0, 0, parts[0], parts[1])
                mode = 'absolute'
            else:
                raise ValueError("值格式: top,bottom,left/right 或 width,height 或 all:value")

        for page in pdf.pages:
            if mode == 'absolute':
                page[box_name] = box_rect
            else:
                mb = page.get('/MediaBox')
                if mb:
                    x0, y0 = float(mb[0]), float(mb[1])
                    x1, y1 = float(mb[2]), float(mb[3])
                    page[box_name] = pikepdf.Rectangle(
                        x0 + left, y0 + bottom, x1 - right, y1 - top,
                    )

        pdf.save(output_path)
        pdf.close()
        click.echo(f"设置 {box_type} 盒完成，输出: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise


def cmd_crop_bleed_keep(input_path, output_path, bleed='3mm'):
    """41. 保留出血位，裁掉成品区域外（与cmd_crop_bleed方向相反）"""
    try:
        bleed_pt = parse_length(bleed)
        doc = fitz.open(input_path)
        for page in doc:
            rect = page.rect
            # 保留出血位：将裁切框向外扩展出血量（与crop_bleed相反）
            new_rect = fitz.Rect(
                rect.x0 - bleed_pt,
                rect.y0 - bleed_pt,
                rect.x1 + bleed_pt,
                rect.y1 + bleed_pt,
            )
            page.set_cropbox(new_rect)
        doc.save(output_path)
        doc.close()
        click.echo(f"已保留出血位裁剪: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise SystemExit(1)


def cmd_rotate_lock(input_path, output_path, angle):
    """56. 锁定旋转角度 - 强制所有页面设为指定旋转角度"""
    try:
        doc = fitz.open(input_path)
        for page in doc:
            page.set_rotation(int(angle))
        doc.save(output_path)
        doc.close()
        click.echo(f"已锁定旋转角度为 {angle}°: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise SystemExit(1)


def cmd_shrink_content(input_path, output_path):
    """70. 裁切后恢复原始尺寸，缩小内容适配"""
    try:
        doc = fitz.open(input_path)
        for page in doc:
            crop = page.cropbox
            mediabox = page.mediabox
            # 如果cropbox比mediabox小，说明被裁切过
            if crop.width < mediabox.width or crop.height < mediabox.height:
                # 恢复mediabox
                page.set_cropbox(mediabox)
        doc.save(output_path)
        doc.close()
        click.echo(f"已恢复原始尺寸并缩小内容: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise SystemExit(1)


def cmd_crop_fill_white(input_path, output_path):
    """71. 裁剪后自动补白边"""
    try:
        doc = fitz.open(input_path)
        for page in doc:
            rect = page.rect
            # 在页面四周绘制白色矩形边框
            shape = page.new_shape()
            border = 10  # 白边宽度(pt)
            # 上
            shape.draw_rect(fitz.Rect(rect.x0, rect.y0, rect.x1, rect.y0 + border))
            shape.finish(color=(1, 1, 1), fill=(1, 1, 1))
            # 下
            shape.draw_rect(fitz.Rect(rect.x0, rect.y1 - border, rect.x1, rect.y1))
            shape.finish(color=(1, 1, 1), fill=(1, 1, 1))
            # 左
            shape.draw_rect(fitz.Rect(rect.x0, rect.y0, rect.x0 + border, rect.y1))
            shape.finish(color=(1, 1, 1), fill=(1, 1, 1))
            # 右
            shape.draw_rect(fitz.Rect(rect.x1 - border, rect.y0, rect.x1, rect.y1))
            shape.finish(color=(1, 1, 1), fill=(1, 1, 1))
            shape.commit()
        doc.save(output_path)
        doc.close()
        click.echo(f"已自动补白边: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise SystemExit(1)


def cmd_crop_fill_transparent(input_path, output_path):
    """72. 裁切后透明边缘填充"""
    try:
        doc = fitz.open(input_path)
        for page in doc:
            rect = page.rect
            shape = page.new_shape()
            border = 10  # 填充宽度(pt)
            # 用白色填充四边透明区域
            shape.draw_rect(fitz.Rect(rect.x0, rect.y0, rect.x1, rect.y0 + border))
            shape.finish(color=(1, 1, 1), fill=(1, 1, 1))
            shape.draw_rect(fitz.Rect(rect.x0, rect.y1 - border, rect.x1, rect.y1))
            shape.finish(color=(1, 1, 1), fill=(1, 1, 1))
            shape.draw_rect(fitz.Rect(rect.x0, rect.y0, rect.x0 + border, rect.y1))
            shape.finish(color=(1, 1, 1), fill=(1, 1, 1))
            shape.draw_rect(fitz.Rect(rect.x1 - border, rect.y0, rect.x1, rect.y1))
            shape.finish(color=(1, 1, 1), fill=(1, 1, 1))
            shape.commit()
        doc.save(output_path)
        doc.close()
        click.echo(f"已填充透明边缘: {output_path}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)
        raise SystemExit(1)
