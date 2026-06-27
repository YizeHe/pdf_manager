"""模块七：文件压缩、优化、印刷预处理（18项功能）"""
import os
import sys
import io
import struct
import fitz  # PyMuPDF
import pikepdf
from PIL import Image
from typing import List, Optional, Tuple
from pdfcli.utils.file_utils import ensure_dir, get_file_size_str
from pdfcli.utils.pdf_utils import parse_page_range
import click


# ─────────────────────────────────────────────
# 辅助函数
# ─────────────────────────────────────────────
def _get_image_quality_params(quality: str) -> dict:
    """根据质量级别返回对应的图片压缩参数"""
    presets = {
        'lossless': None,  # 无损不降低图片质量
        'high': {'jpeg_quality': 90, 'max_dpi': 300},
        'medium': {'jpeg_quality': 75, 'max_dpi': 200},
        'low': {'jpeg_quality': 50, 'max_dpi': 150},
    }
    return presets.get(quality, presets['medium'])


def _print_size_comparison(label: str, input_path: str, output_path: str):
    """输出压缩前后文件大小对比"""
    old_size = os.path.getsize(input_path)
    new_size = os.path.getsize(output_path)
    ratio = (1 - new_size / old_size) * 100 if old_size > 0 else 0
    click.echo(f"  {label}: {get_file_size_str(input_path)} -> {get_file_size_str(output_path)} "
               f"(压缩 {ratio:.1f}%)")


def _extract_image_from_xref(doc, xref):
    """从fitz文档中按xref提取图片，返回(PIL.Image, ext)或None"""
    try:
        pix = fitz.Pixmap(doc, xref)
        # 跳过带mask的图片（SMask），避免重复处理
        if pix.n > 4:
            pix = fitz.Pixmap(fitz.csRGB, pix)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        return img
    except Exception:
        return None


# ─────────────────────────────────────────────
# 1. PDF压缩
# ─────────────────────────────────────────────
def cmd_compress(input_path, output, quality='medium'):
    """PDF压缩
    quality: lossless(无损)/high(高质量)/medium(中等)/low(低质量)
    """
    try:
        old_size = os.path.getsize(input_path)
        click.echo(f"正在压缩PDF (质量: {quality}) ...")
        click.echo(f"  原始大小: {get_file_size_str(input_path)}")

        if quality == 'lossless':
            # 无损：仅清理冗余数据，用pikepdf打开后save
            pdf = pikepdf.open(input_path)
            ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
            pdf.save(output,
                     compress_streams=True,
                     object_stream_mode=pikepdf.ObjectStreamMode.generate)
            pdf.close()
        else:
            # 有损：遍历内嵌图片，降低质量重新编码
            params = _get_image_quality_params(quality)
            jpeg_quality = params['jpeg_quality']

            pdf = pikepdf.open(input_path)
            image_count = 0

            for page_num, page in enumerate(pdf.pages):
                resources = page.get('/Resources', {})
                xobjects = resources.get('/XObject', {})
                if not isinstance(xobjects, pikepdf.Dictionary):
                    continue

                for key in list(xobjects.keys()):
                    try:
                        obj = xobjects[key]
                        if isinstance(obj, pikepdf.Object):
                            obj = obj._objgen
                        img_obj = pdf.get_object(obj) if isinstance(obj, tuple) else obj

                        if not isinstance(img_obj, pikepdf.Stream):
                            continue
                        subtype = img_obj.get('/Subtype')
                        if str(subtype) != '/Image':
                            continue

                        # 尝试读取并重新编码图片
                        raw_data = img_obj.read_raw_bytes()
                        color_space = img_obj.get('/ColorSpace', '/DeviceRGB')
                        width = int(img_obj.get('/Width', 0))
                        height = int(img_obj.get('/Height', 0))
                        bits = int(img_obj.get('/BitsPerComponent', 8))

                        if width <= 0 or height <= 0:
                            continue

                        # 尝试用Pillow解码
                        try:
                            img = Image.open(io.BytesIO(raw_data))
                        except Exception:
                            # 对于raw数据，尝试构造图片
                            try:
                                if bits == 8 and str(color_space) in ('/DeviceRGB', '/CalRGB'):
                                    img = Image.frombytes('RGB', (width, height), raw_data)
                                elif bits == 8 and str(color_space) in ('/DeviceGray', '/CalGray'):
                                    img = Image.frombytes('L', (width, height), raw_data)
                                else:
                                    continue
                            except Exception:
                                continue

                        # 转为RGB后用JPEG重新编码
                        if img.mode not in ('RGB', 'L'):
                            img = img.convert('RGB')

                        buf = io.BytesIO()
                        img.save(buf, format='JPEG', quality=jpeg_quality, optimize=True)
                        new_data = buf.getvalue()

                        # 仅当新数据更小时才替换
                        if len(new_data) < len(raw_data):
                            img_obj.write(new_data, filter=pikepdf.Name("/DCTDecode"))
                            img_obj.ColorSpace = pikepdf.Name("/DeviceRGB")
                            img_obj.BitsPerComponent = 8
                            image_count += 1
                    except Exception:
                        continue

            click.echo(f"  已重新编码 {image_count} 张图片 (JPEG quality={jpeg_quality})")

            ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
            pdf.save(output,
                     compress_streams=True,
                     object_stream_mode=pikepdf.ObjectStreamMode.generate)
            pdf.close()

        _print_size_comparison("压缩完成", input_path, output)

    except Exception as e:
        click.echo(f"PDF压缩失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 2. 降低内嵌图片分辨率
# ─────────────────────────────────────────────
def cmd_reduce_images(input_path, output, max_dpi=150):
    """降低内嵌图片分辨率，超过max_dpi的图片将被缩小"""
    try:
        click.echo(f"正在降低图片分辨率 (最大 {max_dpi} DPI) ...")
        doc = fitz.open(input_path)
        processed = 0

        for page_num in range(len(doc)):
            page = doc[page_num]
            image_list = page.get_images(full=True)

            for img_info in image_list:
                xref = img_info[0]
                try:
                    pix = fitz.Pixmap(doc, xref)
                    # 跳过mask
                    if pix.n > 4:
                        pix = fitz.Pixmap(fitz.csRGB, pix)

                    # 检查分辨率，页面上的图片通常按72dpi显示
                    # 获取图片在页面上的显示尺寸
                    img_rects = page.get_image_rects(xref)
                    if not img_rects:
                        continue

                    display_rect = img_rects[0]
                    display_w = display_rect.width
                    display_h = display_rect.height

                    if display_w <= 0 or display_h <= 0:
                        continue

                    # 计算当前等效DPI (假设页面坐标系为72dpi)
                    effective_dpi_x = pix.width * 72.0 / display_w
                    effective_dpi_y = pix.height * 72.0 / display_h
                    effective_dpi = max(effective_dpi_x, effective_dpi_y)

                    if effective_dpi <= max_dpi:
                        continue  # 已经低于目标DPI，跳过

                    # 计算缩放比例
                    scale = max_dpi / effective_dpi
                    new_w = max(1, int(pix.width * scale))
                    new_h = max(1, int(pix.height * scale))

                    # 用Pillow缩放
                    img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
                    img = img.resize((new_w, new_h), Image.LANCZOS)

                    # 编码为JPEG
                    buf = io.BytesIO()
                    img.save(buf, format='JPEG', quality=85, optimize=True)

                    # 替换页面上的图片
                    page.replace_image(xref, stream=buf.getvalue())
                    processed += 1
                    click.echo(f"  第{page_num+1}页: {pix.width}x{pix.height} "
                               f"({effective_dpi:.0f}DPI) -> {new_w}x{new_h} ({max_dpi}DPI)")
                except Exception:
                    continue

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        doc.save(output)
        doc.close()
        click.echo(f"图片降采样完成，处理了 {processed} 张图片")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"降低图片分辨率失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 3. 移除重复内嵌图片
# ─────────────────────────────────────────────
def cmd_remove_duplicate_images(input_path, output):
    """移除重复内嵌图片，用hash检测相同图片资源，合并为同一引用"""
    try:
        click.echo("正在检测重复图片 ...")
        doc = fitz.open(input_path)

        # 收集所有图片的xref和hash
        image_hashes = {}  # hash -> (xref, width, height)
        duplicates = []  # (dup_xref, master_xref)

        for page_num in range(len(doc)):
            page = doc[page_num]
            image_list = page.get_images(full=True)

            for img_info in image_list:
                xref = img_info[0]
                try:
                    pix = fitz.Pixmap(doc, xref)
                    # 计算图片数据的hash
                    img_hash = hash(bytes(pix.samples))

                    if img_hash in image_hashes:
                        master_xref = image_hashes[img_hash][0]
                        duplicates.append((xref, master_xref))
                    else:
                        image_hashes[img_hash] = (xref, pix.width, pix.height)
                except Exception:
                    continue

        if not duplicates:
            click.echo("未发现重复图片")
            doc.save(output)
            doc.close()
            return

        # 替换重复图片的引用
        replaced = 0
        for page_num in range(len(doc)):
            page = doc[page_num]
            image_list = page.get_images(full=True)

            for img_info in image_list:
                xref = img_info[0]
                for dup_xref, master_xref in duplicates:
                    if xref == dup_xref:
                        # 用master图片替换dup图片
                        try:
                            page.replace_image(dup_xref, pixmap=fitz.Pixmap(doc, master_xref))
                            replaced += 1
                        except Exception:
                            pass
                        break

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        doc.save(output)
        doc.close()
        click.echo(f"发现 {len(duplicates)} 组重复图片，已替换 {replaced} 处引用")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"移除重复图片失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 4. 转灰度黑白
# ─────────────────────────────────────────────
def cmd_grayscale(input_path, output):
    """将PDF转为灰度黑白"""
    try:
        click.echo("正在转换为灰度 ...")
        doc = fitz.open(input_path)
        new_doc = fitz.open()

        for page_num in range(len(doc)):
            page = doc[page_num]
            # 使用灰度色彩空间重新渲染页面
            pix = page.get_pixmap(colorspace=fitz.csGRAY, alpha=False)
            new_page = new_doc.new_page(width=page.rect.width, height=page.rect.height)
            new_page.insert_image(new_page.rect, pixmap=pix)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo("灰度转换完成")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"灰度转换失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 5. 转CMYK印刷色彩
# ─────────────────────────────────────────────
def cmd_to_cmyk(input_path, output):
    """转CMYK印刷色彩模式"""
    try:
        click.echo("正在转换为CMYK色彩模式 ...")
        doc = fitz.open(input_path)
        new_doc = fitz.open()

        for page_num in range(len(doc)):
            page = doc[page_num]
            # 先渲染为RGB
            pix = page.get_pixmap(colorspace=fitz.csRGB, alpha=False)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)

            # 用Pillow转CMYK
            cmyk_img = img.convert('CMYK')

            # 将CMYK数据写回为TIFF嵌入（CMYK无法直接用fitz pixmap）
            buf = io.BytesIO()
            cmyk_img.save(buf, format='TIFF', compression='tiff_lzw')
            buf.seek(0)

            new_page = new_doc.new_page(width=page.rect.width, height=page.rect.height)
            new_page.insert_image(new_page.rect, stream=buf.read())

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo("CMYK色彩转换完成")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"CMYK转换失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 6. 转RGB屏幕色彩
# ─────────────────────────────────────────────
def cmd_to_rgb(input_path, output):
    """转RGB屏幕色彩模式"""
    try:
        click.echo("正在转换为RGB色彩模式 ...")
        doc = fitz.open(input_path)
        new_doc = fitz.open()

        for page_num in range(len(doc)):
            page = doc[page_num]
            pix = page.get_pixmap(colorspace=fitz.csRGB, alpha=False)
            new_page = new_doc.new_page(width=page.rect.width, height=page.rect.height)
            new_page.insert_image(new_page.rect, pixmap=pix)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo("RGB色彩转换完成")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"RGB转换失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 7. 移除透明效果
# ─────────────────────────────────────────────
def cmd_remove_transparency(input_path, output):
    """移除PDF中的所有透明效果"""
    try:
        click.echo("正在移除透明效果 ...")
        doc = fitz.open(input_path)
        new_doc = fitz.open()

        for page_num in range(len(doc)):
            page = doc[page_num]
            # 使用alpha=False渲染，白色背景替代透明
            pix = page.get_pixmap(colorspace=fitz.csRGB, alpha=False)
            new_page = new_doc.new_page(width=page.rect.width, height=page.rect.height)
            new_page.insert_image(new_page.rect, pixmap=pix)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo("透明效果移除完成")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"移除透明效果失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 8. 扁平化PDF
# ─────────────────────────────────────────────
def cmd_flatten(input_path, output):
    """扁平化PDF（合并图层、批注、水印为单层）"""
    try:
        click.echo("正在扁平化PDF ...")

        # 使用fitz: 渲染每页为图片再重新组装，实现真正的扁平化
        doc = fitz.open(input_path)
        new_doc = fitz.open()

        for page_num in range(len(doc)):
            page = doc[page_num]
            # 使用较高的DPI渲染以保持质量
            pix = page.get_pixmap(colorspace=fitz.csRGB, alpha=False, dpi=300)
            new_page = new_doc.new_page(width=page.rect.width, height=page.rect.height)
            new_page.insert_image(new_page.rect, pixmap=pix)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo("PDF扁平化完成（所有图层、批注已合并为单层图像）")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"扁平化失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 9. 批量扁平化表单域/注释
# ─────────────────────────────────────────────
def cmd_flatten_forms(input_path, output):
    """批量扁平化表单域/注释"""
    try:
        click.echo("正在扁平化表单域和注释 ...")

        # 先用pikepdf扁平化注释
        pdf = pikepdf.open(input_path)
        for page in pdf.pages:
            if '/Annots' in page:
                annots = page['/Annots']
                if isinstance(annots, pikepdf.Array):
                    # 将所有Widget类型注释标记为已锁定/只读
                    for annot_ref in annots:
                        try:
                            annot = annot_ref.resolve() if hasattr(annot_ref, 'resolve') else annot_ref
                            if isinstance(annot, pikepdf.Dictionary):
                                # 设置只读标志
                                annot[pikepdf.Name('/Ff')] = 1
                                annot[pikepdf.Name('/ReadOnly')] = True
                        except Exception:
                            continue

        # 再用fitz渲染为图片，彻底扁平化表单
        buf = io.BytesIO()
        pdf.save(buf)
        buf.seek(0)
        pdf.close()

        doc = fitz.open(stream=buf.read(), filetype="pdf")
        new_doc = fitz.open()

        for page_num in range(len(doc)):
            page = doc[page_num]
            pix = page.get_pixmap(colorspace=fitz.csRGB, alpha=False, dpi=300)
            new_page = new_doc.new_page(width=page.rect.width, height=page.rect.height)
            new_page.insert_image(new_page.rect, pixmap=pix)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo("表单域和注释扁平化完成")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"表单扁平化失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 10. 清理空白冗余隐藏图层
# ─────────────────────────────────────────────
def cmd_remove_unused_layers(input_path, output):
    """清理空白冗余隐藏图层"""
    try:
        click.echo("正在清理未使用的图层 ...")
        pdf = pikepdf.open(input_path)

        removed = 0
        for page in pdf.pages:
            resources = page.get('/Resources', {})
            if not isinstance(resources, pikepdf.Dictionary):
                continue

            # 检查可选内容组（OCG）
            properties = resources.get('/Properties', {})
            if isinstance(properties, pikepdf.Dictionary):
                ocg_keys = list(properties.keys())
                for key in ocg_keys:
                    try:
                        ocg = properties[key]
                        if isinstance(ocg, pikepdf.Dictionary):
                            usage = ocg.get('/Usage', {})
                            # 检查是否为关闭状态的图层
                            view_state = usage.get('/View', {}).get('/ViewState', None)
                            print_state = usage.get('/Print', {}).get('/PrintState', None)

                            # 如果图层在视图和打印中都是关闭的，移除
                            if (view_state and str(view_state) == '/OFF') or \
                               (print_state and str(print_state) == '/OFF'):
                                del properties[key]
                                removed += 1
                    except Exception:
                        continue

            # 清理空的Optional Content
            if '/OCProperties' in pdf.Root:
                oc_props = pdf.Root['/OCProperties']
                if isinstance(oc_props, pikepdf.Dictionary):
                    ocgs = oc_props.get('/OCGs', [])
                    if isinstance(ocgs, pikepdf.Array) and len(ocgs) == 0:
                        del pdf.Root['/OCProperties']

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        pdf.save(output)
        pdf.close()
        click.echo(f"已清理 {removed} 个未使用的图层")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"清理图层失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 11. 去除多余隐藏缩略图缓存
# ─────────────────────────────────────────────
def cmd_remove_thumbnails(input_path, output):
    """去除多余隐藏缩略图缓存"""
    try:
        click.echo("正在去除缩略图缓存 ...")
        pdf = pikepdf.open(input_path)
        removed = 0

        for page in pdf.pages:
            if '/Thumb' in page:
                del page['/Thumb']
                removed += 1

        # 同时清理文档级别的缩略图
        if hasattr(pdf, 'Root') and isinstance(pdf.Root, pikepdf.Dictionary):
            # 检查Names中的缩略图
            names = pdf.Root.get('/Names', {})
            if isinstance(names, pikepdf.Dictionary) and '/EmbeddedFiles' not in names:
                if len(names) == 0:
                    del pdf.Root['/Names']

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        pdf.save(output)
        pdf.close()
        click.echo(f"已去除 {removed} 个页面的缩略图缓存")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"去除缩略图失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 12. 优化增量保存/线性化
# ─────────────────────────────────────────────
def cmd_linearize(input_path, output):
    """优化增量保存/线性化（使PDF可快速Web浏览）"""
    try:
        click.echo("正在线性化PDF ...")
        pdf = pikepdf.open(input_path)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        pdf.save(output, linearize=True)
        pdf.close()
        click.echo("PDF线性化完成")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"线性化失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 13. 修复损坏PDF文件结构
# ─────────────────────────────────────────────
def cmd_repair(input_path, output):
    """修复损坏PDF文件结构"""
    try:
        click.echo("正在尝试修复PDF文件 ...")

        repaired = False

        # 方法1: 用pikepdf强制打开并保存
        try:
            pdf = pikepdf.open(input_path, allow_overwriting_input=True)
            ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
            pdf.save(output)
            pdf.close()
            repaired = True
            click.echo("  使用pikepdf修复成功")
        except Exception as e1:
            click.echo(f"  pikepdf修复失败: {e1}")

        # 方法2: 用fitz尝试修复
        if not repaired:
            try:
                doc = fitz.open(input_path)
                ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
                doc.save(output, garbage=4, deflate=True)
                doc.close()
                repaired = True
                click.echo("  使用PyMuPDF修复成功")
            except Exception as e2:
                click.echo(f"  PyMuPDF修复失败: {e2}")

        # 方法3: 逐页提取可读内容
        if not repaired:
            try:
                doc = fitz.open(input_path)
                new_doc = fitz.open()
                fixed_pages = 0

                for page_num in range(len(doc)):
                    try:
                        page = doc[page_num]
                        # 尝试渲染页面来验证其可读性
                        pix = page.get_pixmap(colorspace=fitz.csRGB, alpha=False)
                        new_page = new_doc.new_page(width=page.rect.width, height=page.rect.height)
                        new_page.insert_image(new_page.rect, pixmap=pix)
                        fixed_pages += 1
                    except Exception:
                        click.echo(f"  跳过损坏的第{page_num+1}页")
                        continue

                if fixed_pages > 0:
                    ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
                    new_doc.save(output)
                    repaired = True
                    click.echo(f"  部分修复成功: 恢复了 {fixed_pages} 页")
                new_doc.close()
                doc.close()
            except Exception as e3:
                click.echo(f"  逐页修复也失败: {e3}")

        if repaired:
            click.echo(f"PDF修复完成 -> {output}")
            _print_size_comparison("文件大小", input_path, output)
        else:
            click.echo("PDF文件无法修复，可能已严重损坏", err=True)
            sys.exit(1)

    except Exception as e:
        click.echo(f"修复失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 14. 移除所有隐藏内容
# ─────────────────────────────────────────────
def cmd_remove_hidden_content(input_path, output):
    """移除所有隐藏内容（隐藏图层、注释、元数据中的隐藏信息等）"""
    try:
        click.echo("正在移除隐藏内容 ...")
        pdf = pikepdf.open(input_path)

        removed_items = []

        for page_num, page in enumerate(pdf.pages):
            # 移除注释
            if '/Annots' in page:
                annot_count = len(page['/Annots']) if isinstance(page.get('/Annots'), pikepdf.Array) else 0
                del page['/Annots']
                if annot_count > 0:
                    removed_items.append(f"{annot_count}个注释(第{page_num+1}页)")

            # 移除链接
            if '/Annots' in page:
                del page['/Annots']

            # 移除缩略图
            if '/Thumb' in page:
                del page['/Thumb']
                removed_items.append(f"缩略图(第{page_num+1}页)")

            # 移除元数据流中的隐藏内容
            if '/Metadata' in page:
                del page['/Metadata']

        # 移除文档级隐藏内容
        root = pdf.Root

        # 移除可选内容（图层）
        if '/OCProperties' in root:
            del root['/OCProperties']
            removed_items.append("可选内容/图层")

        # 移除文档级元数据中的隐藏标记
        if '/Metadata' in root:
            del root['/Metadata']
            removed_items.append("文档元数据流")

        # 移除StructTreeRoot
        if '/StructTreeRoot' in root:
            del root['/StructTreeRoot']
            removed_items.append("结构树")

        # 移除MarkInfo
        if '/MarkInfo' in root:
            del root['/MarkInfo']
            removed_items.append("标记信息")

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        pdf.save(output)
        pdf.close()

        if removed_items:
            click.echo(f"已移除: {', '.join(removed_items)}")
        else:
            click.echo("未发现需要移除的隐藏内容")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"移除隐藏内容失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 15. 重构PDF内部结构
# ─────────────────────────────────────────────
def cmd_optimize_structure(input_path, output):
    """重构PDF内部结构，优化对象存储"""
    try:
        click.echo("正在优化PDF内部结构 ...")

        # 用pikepdf的garbage collection和deflate优化
        pdf = pikepdf.open(input_path)

        # 收集优化前的对象数量
        obj_count_before = len(pdf.objects)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        pdf.save(output,
                 compress_streams=True,
                 object_stream_mode=pikepdf.ObjectStreamMode.generate,
                 linearize=True)
        pdf.close()

        # 用fitz进一步优化（garbage collection）
        doc = fitz.open(output)
        optimized_path = output + ".tmp"
        doc.save(optimized_path, garbage=4, deflate=True, clean=True)
        doc.close()

        # 替换文件
        os.replace(optimized_path, output)

        # 检查优化后的对象数量
        pdf2 = pikepdf.open(output)
        obj_count_after = len(pdf2.objects)
        pdf2.close()

        click.echo(f"对象数量: {obj_count_before} -> {obj_count_after} "
                   f"(减少 {obj_count_before - obj_count_after} 个)")
        click.echo("PDF结构优化完成")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"结构优化失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 16. 印刷高质量压缩(300DPI无损)
# ─────────────────────────────────────────────
def cmd_print_prepress(input_path, output):
    """印刷高质量压缩(300DPI无损)"""
    try:
        click.echo("正在进行印刷预处理 (300DPI无损) ...")
        doc = fitz.open(input_path)
        new_doc = fitz.open()

        for page_num in range(len(doc)):
            page = doc[page_num]
            # 使用300DPI渲染，无损质量
            pix = page.get_pixmap(colorspace=fitz.csRGB, alpha=False, dpi=300)
            new_page = new_doc.new_page(width=page.rect.width, height=page.rect.height)
            new_page.insert_image(new_page.rect, pixmap=pix)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output, garbage=4, deflate=True)
        new_doc.close()
        doc.close()
        click.echo("印刷预处理完成 (300DPI无损)")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"印刷预处理失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 17. 屏幕预览轻度压缩(72DPI)
# ─────────────────────────────────────────────
def cmd_screen_preview(input_path, output):
    """屏幕预览轻度压缩(72DPI)"""
    try:
        click.echo("正在进行屏幕预览压缩 (72DPI) ...")
        doc = fitz.open(input_path)
        new_doc = fitz.open()

        for page_num in range(len(doc)):
            page = doc[page_num]
            # 使用72DPI渲染，适合屏幕预览
            pix = page.get_pixmap(colorspace=fitz.csRGB, alpha=False, dpi=72)
            new_page = new_doc.new_page(width=page.rect.width, height=page.rect.height)
            new_page.insert_image(new_page.rect, pixmap=pix)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output, garbage=4, deflate=True)
        new_doc.close()
        doc.close()
        click.echo("屏幕预览压缩完成 (72DPI)")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"屏幕预览压缩失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 18. 移除未使用对象
# ─────────────────────────────────────────────
def cmd_remove_unused_objects(input_path, output):
    """移除未使用的对象，减小文件体积"""
    try:
        click.echo("正在移除未使用对象 ...")

        # 用pikepdf打开，利用其garbage collection
        pdf = pikepdf.open(input_path)
        obj_count_before = len(pdf.objects)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        # pikepdf的save时会自动进行garbage collection
        pdf.save(output,
                 compress_streams=True,
                 object_stream_mode=pikepdf.ObjectStreamMode.generate)
        pdf.close()

        # 再用fitz进行深度garbage collection
        doc = fitz.open(output)
        temp_path = output + ".tmp"
        doc.save(temp_path, garbage=4, deflate=True, clean=True)
        doc.close()
        os.replace(temp_path, output)

        # 检查优化结果
        pdf2 = pikepdf.open(output)
        obj_count_after = len(pdf2.objects)
        pdf2.close()

        click.echo(f"对象数量: {obj_count_before} -> {obj_count_after} "
                   f"(移除 {obj_count_before - obj_count_after} 个未使用对象)")
        _print_size_comparison("文件大小", input_path, output)

    except Exception as e:
        click.echo(f"移除未使用对象失败: {e}", err=True)
        sys.exit(1)
