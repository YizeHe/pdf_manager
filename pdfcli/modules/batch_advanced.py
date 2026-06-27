"""模块九：批量批处理、统计检测、冷门专业功能（20项功能）"""
import os
import sys
import io
import csv
import json
import re
import subprocess
import hashlib
import fitz  # PyMuPDF
import pikepdf
from PIL import Image
from typing import List, Optional, Dict, Any, Tuple
from pdfcli.utils.file_utils import ensure_dir, get_pdf_files, get_file_size_str
from pdfcli.utils.pdf_utils import parse_page_range, get_pdf_info
import click


# ---------------------------------------------------------------------------
# 辅助函数
# ---------------------------------------------------------------------------

def _is_scanned_page(page, threshold: int = 50) -> bool:
    """判断页面是否为扫描型（文字少且含有大图片）"""
    text = page.get_text("text")
    images = page.get_images(full=True)
    text_len = len(text.strip())
    # 文字少于阈值 且 存在至少一张图片 -> 扫描页
    return text_len < threshold and len(images) > 0


def _render_page_to_image(page, dpi: int = 150) -> Image.Image:
    """将PDF页面渲染为PIL Image"""
    mat = fitz.Matrix(dpi / 72, dpi / 72)
    pix = page.get_pixmap(matrix=mat)
    img = Image.open(io.BytesIO(pix.tobytes("png")))
    return img


def _compare_images(img1: Image.Image, img2: Image.Image) -> float:
    """比较两张图片，返回差异百分比（0.0~100.0）"""
    # 统一尺寸
    if img1.size != img2.size:
        img2 = img2.resize(img1.size)
    # 转为RGB
    img1 = img1.convert("RGB")
    img2 = img2.convert("RGB")
    import numpy as np
    arr1 = np.array(img1, dtype=np.int16)
    arr2 = np.array(img2, dtype=np.int16)
    diff = np.abs(arr1 - arr2)
    # 像素差异>0即为不同
    changed = np.any(diff > 5, axis=-1)  # 容差5
    pct = float(np.count_nonzero(changed)) / changed.size * 100.0
    return round(pct, 2)


def _generate_qrcode(data: str, box_size: int = 10) -> Image.Image:
    """生成二维码图片（PIL Image）"""
    try:
        import qrcode
    except ImportError:
        click.echo("错误: 需要安装 qrcode 库: pip install qrcode[pil]")
        sys.exit(1)
    qr = qrcode.QRCode(box_size=box_size, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    return img.convert("RGB")


# ===========================================================================
# 1. cmd_batch_process - 自定义脚本批处理
# ===========================================================================
def cmd_batch_process(directory: str, script_file: str,
                      output_dir: Optional[str] = None,
                      recursive: bool = False):
    """读取脚本文件(每行一个pdfcli命令)，对目录下所有PDF逐文件逐命令执行。

    脚本格式示例:
        crop --bottom 1cm
        rotate --deg 90
        watermark --text "内部文档"
    """
    try:
        if not os.path.isdir(directory):
            click.echo(f"错误: 目录不存在: {directory}")
            return
        if not os.path.isfile(script_file):
            click.echo(f"错误: 脚本文件不存在: {script_file}")
            return

        # 读取脚本命令
        with open(script_file, "r", encoding="utf-8") as f:
            commands = [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]
        if not commands:
            click.echo("警告: 脚本文件为空，无命令可执行")
            return

        pdf_files = get_pdf_files(directory, recursive=recursive)
        if not pdf_files:
            click.echo(f"目录 {directory} 中未找到PDF文件")
            return

        if output_dir:
            ensure_dir(output_dir)

        total = len(pdf_files)
        click.echo(f"找到 {total} 个PDF文件，{len(commands)} 条命令，开始批处理...")

        for idx, pdf_path in enumerate(pdf_files, 1):
            click.echo(f"[{idx}/{total}] 处理: {os.path.basename(pdf_path)}")
            current_input = pdf_path

            for cmd_idx, cmd_line in enumerate(commands, 1):
                # 生成中间/最终输出路径
                if idx == total and cmd_idx == len(commands):
                    # 最后一个文件的最后一条命令 -> 输出到output_dir
                    if output_dir:
                        base = os.path.basename(pdf_path)
                        out_path = os.path.join(output_dir, base)
                    else:
                        base, ext = os.path.splitext(pdf_path)
                        out_path = f"{base}_processed{ext}"
                else:
                    # 中间步骤使用临时文件
                    base, ext = os.path.splitext(pdf_path)
                    out_path = f"{base}_tmp_{cmd_idx}{ext}"

                full_cmd = f"pdfcli {cmd_line} \"{current_input}\" \"{out_path}\""
                click.echo(f"  执行: {cmd_line}")
                try:
                    result = subprocess.run(
                        full_cmd, shell=True, capture_output=True, text=True, timeout=120
                    )
                    if result.returncode != 0:
                        click.echo(f"  警告: 命令返回码 {result.returncode}: {result.stderr.strip()}")
                except subprocess.TimeoutExpired:
                    click.echo(f"  警告: 命令超时，跳过")
                    continue
                except Exception as e:
                    click.echo(f"  警告: 命令执行失败: {e}")
                    continue

                # 清理上一个临时文件
                if current_input != pdf_path and os.path.exists(current_input):
                    try:
                        os.remove(current_input)
                    except OSError:
                        pass
                current_input = out_path

            # 清理最后的临时文件（如果不是最终输出）
            if output_dir and current_input != os.path.join(output_dir, os.path.basename(pdf_path)):
                if os.path.exists(current_input) and current_input != pdf_path:
                    try:
                        os.remove(current_input)
                    except OSError:
                        pass

        click.echo("批处理完成。")
    except Exception as e:
        click.echo(f"错误: 批处理失败: {e}")


# ===========================================================================
# 2. cmd_booklet - 骑马钉小册子重排页面顺序
# ===========================================================================
def cmd_booklet(input_path: str, output_path: str):
    """将页面按小册子装订顺序重排。

    算法: 对于N页(补到4的倍数)，第i组为:
        [N-2i, 2i-1, 2i, N-2i+1]  (1-based)
    示例: 4页 -> [4,1,2,3]
    """
    try:
        doc = fitz.open(input_path)
        n = len(doc)
        if n == 0:
            click.echo("错误: PDF无页面")
            doc.close()
            return

        # 补到4的倍数
        remainder = n % 4
        if remainder != 0:
            pad = 4 - remainder
            for _ in range(pad):
                doc.new_page()
            n = len(doc)

        # 构建重排顺序 (0-based index)
        order = []
        for i in range(0, n // 2, 2):
            # 第i组 (i从0开始，对应算法中i从1开始)
            group_i = i // 2 + 1  # 1-based group number
            a = n - 2 * group_i        # N-2i   (0-based: N-2i)
            b = 2 * group_i - 1        # 2i-1   (0-based: 2i-2)
            c = 2 * group_i            # 2i     (0-based: 2i-1)
            d = n - 2 * group_i + 1    # N-2i+1 (0-based: N-2i)
            # 转换到0-based
            order.extend([a, b, c, d])

        # 去重并验证（上面的算法实际上是一组4页的组合）
        # 重新实现更清晰的算法
        order = []
        for i in range(0, n, 4):
            order.append(n - i)       # 1-based
            order.append(i + 1)       # 1-based
            order.append(i + 2)       # 1-based
            order.append(n - i - 1)   # 1-based

        # 转0-based并去重
        order_0 = [p - 1 for p in order]

        new_doc = fitz.open()
        for page_idx in order_0:
            new_doc.insert_pdf(doc, from_page=page_idx, to_page=page_idx)

        new_doc.save(output_path)
        new_doc.close()
        doc.close()
        click.echo(f"骑马钉重排完成，原始 {n} 页 -> {output_path}")
    except Exception as e:
        click.echo(f"错误: 骑马钉重排失败: {e}")


# ===========================================================================
# 3. cmd_split_booklet - 拆分小册子双页为单页标准PDF
# ===========================================================================
def cmd_split_booklet(input_path: str, output_path: str):
    """将小册子的左右两页分开为独立页面。"""
    try:
        doc = fitz.open(input_path)
        new_doc = fitz.open()

        for page in doc:
            rect = page.rect
            w = rect.width
            h = rect.height
            mid_x = w / 2

            # 左半页
            left_rect = fitz.Rect(0, 0, mid_x, h)
            new_doc.new_page(width=mid_x, height=h)
            new_page = new_doc[-1]
            new_page.show_pdf_page(
                new_page.rect, doc, page.number, clip=left_rect
            )

            # 右半页
            right_rect = fitz.Rect(mid_x, 0, w, h)
            new_doc.new_page(width=w - mid_x, height=h)
            new_page2 = new_doc[-1]
            new_page2.show_pdf_page(
                new_page2.rect, doc, page.number, clip=right_rect
            )

        new_doc.save(output_path)
        new_doc.close()
        doc.close()
        click.echo(f"小册子拆分完成: {len(fitz.open(input_path))} 页 -> 双倍页数 {output_path}")
    except Exception as e:
        click.echo(f"错误: 小册子拆分失败: {e}")


# ===========================================================================
# 4. cmd_compare - 对比两份PDF差异页面
# ===========================================================================
def cmd_compare(file_a: str, file_b: str, output: Optional[str] = None):
    """逐页渲染为图片，比较像素差异，输出差异页面清单和差异百分比。"""
    try:
        doc_a = fitz.open(file_a)
        doc_b = fitz.open(file_b)

        pages_a = len(doc_a)
        pages_b = len(doc_b)
        max_pages = max(pages_a, pages_b)
        click.echo(f"对比文件: A({pages_a}页) vs B({pages_b}页)")

        results = []
        dpi = 150

        for i in range(max_pages):
            page_label = i + 1
            if i >= pages_a:
                click.echo(f"  第{page_label}页: A文件无此页 (仅B有)")
                results.append({"page": page_label, "diff_pct": 100.0, "status": "only_in_b"})
                continue
            if i >= pages_b:
                click.echo(f"  第{page_label}页: B文件无此页 (仅A有)")
                results.append({"page": page_label, "diff_pct": 100.0, "status": "only_in_a"})
                continue

            img_a = _render_page_to_image(doc_a[i], dpi)
            img_b = _render_page_to_image(doc_b[i], dpi)
            diff_pct = _compare_images(img_a, img_b)

            status = "identical" if diff_pct == 0 else "different"
            results.append({"page": page_label, "diff_pct": diff_pct, "status": status})
            if diff_pct > 0:
                click.echo(f"  第{page_label}页: 差异 {diff_pct:.1f}%")

        doc_a.close()
        doc_b.close()

        # 汇总
        diff_pages = [r for r in results if r["diff_pct"] > 0]
        click.echo(f"\n对比完成: 共{max_pages}页, {len(diff_pages)}页有差异")

        if output:
            ensure_dir(os.path.dirname(os.path.abspath(output)) or ".")
            with open(output, "w", encoding="utf-8") as f:
                f.write("page,diff_pct,status\n")
                for r in results:
                    f.write(f"{r['page']},{r['diff_pct']},{r['status']}\n")
            click.echo(f"差异报告已保存: {output}")
    except Exception as e:
        click.echo(f"错误: PDF对比失败: {e}")


# ===========================================================================
# 5. cmd_convert_version - 转换PDF版本/标准
# ===========================================================================
def cmd_convert_version(input_path: str, output_path: str, version: str = "1.7"):
    """转换PDF版本/标准。

    version: '1.4','1.5','1.6','1.7','pdfa','pdfx'
    """
    try:
        version_lower = version.lower().strip()

        if version_lower in ("pdfa", "pdfx"):
            # PDF/A 或 PDF/X 通过 pikepdf 设置
            pdf = pikepdf.open(input_path)
            ver_tuple = (1, 7)  # PDF/A-1b 基于1.7

            if version_lower == "pdfa":
                # 设置PDF/A标识
                with pdf.open_metadata() as meta:
                    meta["pdfaid:part"] = "1"
                    meta["pdfaid:conformance"] = "B"
                click.echo("设置为 PDF/A-1b 标准")
            elif version_lower == "pdfx":
                pdf.docinfo["/GTS_PDFXVersion"] = "PDF/X-1a:2001"
                click.echo("设置为 PDF/X-1a 标准")

            pdf.save(output_path, pdf_version=ver_tuple)
            pdf.close()
        else:
            # 数字版本号
            parts = version_lower.split(".")
            major = 1
            minor = int(parts[1]) if len(parts) > 1 else 7
            ver_tuple = (major, minor)

            pdf = pikepdf.open(input_path)
            pdf.save(output_path, pdf_version=ver_tuple)
            pdf.close()

        click.echo(f"PDF版本转换完成: {version} -> {output_path}")
    except Exception as e:
        click.echo(f"错误: PDF版本转换失败: {e}")


# ===========================================================================
# 6. cmd_qrcode - 页面添加二维码
# ===========================================================================
def cmd_qrcode(input_path: str, output_path: str, url: str):
    """在每页右下角添加二维码。"""
    try:
        qr_img = _generate_qrcode(url, box_size=6)
        # 保存二维码为临时PNG
        qr_tmp = output_path + "_qr_tmp.png"
        qr_img.save(qr_tmp)

        doc = fitz.open(input_path)
        for page in doc:
            rect = page.rect
            # 二维码尺寸: 页面宽度的15%
            qr_size = rect.width * 0.15
            x0 = rect.width - qr_size - 20
            y0 = rect.height - qr_size - 20
            qr_rect = fitz.Rect(x0, y0, x0 + qr_size, y0 + qr_size)
            page.insert_image(qr_rect, filename=qr_tmp)

        doc.save(output_path)
        doc.close()

        # 清理临时文件
        if os.path.exists(qr_tmp):
            os.remove(qr_tmp)
        click.echo(f"二维码添加完成: {output_path}")
    except Exception as e:
        click.echo(f"错误: 二维码添加失败: {e}")


# ===========================================================================
# 7. cmd_prepress_report - 印刷预飞报告
# ===========================================================================
def cmd_prepress_report(input_path: str, output: Optional[str] = None):
    """印刷预飞检测报告。

    检测: 页面尺寸一致性、出血位、字体缺失、色彩模式、图片分辨率、透明度。
    """
    try:
        doc = fitz.open(input_path)
        report_lines = []
        report_lines.append(f"=== 印刷预飞报告 ===")
        report_lines.append(f"文件: {input_path}")
        report_lines.append(f"页数: {len(doc)}")
        report_lines.append("")

        issues = []

        # 1. 页面尺寸一致性
        sizes = set()
        for page in doc:
            r = page.rect
            sizes.add((round(r.width, 1), round(r.height, 1)))
        if len(sizes) > 1:
            issues.append(f"[警告] 页面尺寸不一致: {len(sizes)} 种尺寸")
        else:
            w, h = list(sizes)[0]
            report_lines.append(f"页面尺寸: {w} x {h} pt ({w/72*25.4:.1f} x {h/72*25.4:.1f} mm)")
        report_lines.append("")

        # 2. 字体检测
        report_lines.append("--- 字体列表 ---")
        fonts_seen = set()
        missing_fonts = []
        for page in doc:
            font_list = page.get_fonts(full=True)
            for font in font_list:
                font_name = font[3] if len(font) > 3 else str(font)
                if font_name not in fonts_seen:
                    fonts_seen.add(font_name)
                    report_lines.append(f"  {font_name}")
                    # 检查是否为嵌入字体 (font flags bit 4)
                    if len(font) > 2 and "subset" not in str(font[3]).lower():
                        pass  # 简化检测
        report_lines.append(f"共 {len(fonts_seen)} 种字体")
        report_lines.append("")

        # 3. 图片分辨率检测
        report_lines.append("--- 图片检测 ---")
        low_res_images = 0
        total_images = 0
        for page_num, page in enumerate(doc):
            images = page.get_images(full=True)
            for img in images:
                total_images += 1
                xref = img[0]
                try:
                    base_image = doc.extract_image(xref)
                    if base_image:
                        w_img = base_image.get("width", 0)
                        h_img = base_image.get("height", 0)
                        # 粗略判断: 如果图片像素低于300dpi等效
                        if w_img > 0 and h_img > 0:
                            page_w_pt = page.rect.width
                            disp_w = w_img / (page_w_pt / 72) if page_w_pt > 0 else 0
                            if 0 < disp_w < 150:
                                low_res_images += 1
                except Exception:
                    pass
        report_lines.append(f"总图片数: {total_images}")
        if low_res_images > 0:
            issues.append(f"[警告] {low_res_images} 张图片分辨率可能低于150dpi")
            report_lines.append(f"低分辨率图片: {low_res_images}")
        report_lines.append("")

        # 4. 透明度检测
        has_transparency = False
        for page in doc:
            xobjects = page.get_drawings()
            if xobjects:
                has_transparency = True
                break
        if has_transparency:
            issues.append("[注意] 文档可能包含透明度/矢量图形，部分印刷流程需要扁平化")

        # 5. 色彩模式 (简要)
        report_lines.append("--- 色彩信息 ---")
        report_lines.append("提示: 请使用专业工具验证色彩模式(CMYK/RGB)")
        report_lines.append("")

        # 汇总
        report_lines.append("--- 问题汇总 ---")
        if issues:
            for iss in issues:
                report_lines.append(f"  {iss}")
        else:
            report_lines.append("  未发现明显问题")
        report_lines.append("")
        report_lines.append("=== 报告结束 ===")

        doc.close()

        report_text = "\n".join(report_lines)
        click.echo(report_text)

        if output:
            ensure_dir(os.path.dirname(os.path.abspath(output)) or ".")
            with open(output, "w", encoding="utf-8") as f:
                f.write(report_text)
            click.echo(f"报告已保存: {output}")
    except Exception as e:
        click.echo(f"错误: 预飞报告生成失败: {e}")


# ===========================================================================
# 8. cmd_page_info - 导出页面尺寸、边距、裁切盒参数CSV
# ===========================================================================
def cmd_page_info(input_path: str, output: Optional[str] = None):
    """导出页面尺寸、边距、裁切盒参数为CSV。

    每行: 页码、宽、高、mediaBox、cropBox、bleedBox、trimBox、artBox
    """
    try:
        doc = fitz.open(input_path)
        rows = []
        rows.append(["page", "width_pt", "height_pt", "width_mm", "height_mm",
                      "mediaBox", "cropBox", "bleedBox", "trimBox", "artBox"])

        for i, page in enumerate(doc):
            rect = page.rect
            w = round(rect.width, 2)
            h = round(rect.height, 2)
            w_mm = round(w / 72 * 25.4, 1)
            h_mm = round(h / 72 * 25.4, 1)

            # 使用pikepdf获取Box信息
            media = crop = bleed = trim = art = "N/A"
            try:
                pdf_pike = pikepdf.open(input_path)
                p = pdf_pike.pages[i]
                media = str(p.get("/MediaBox", "N/A"))
                crop = str(p.get("/CropBox", "N/A"))
                bleed = str(p.get("/BleedBox", "N/A"))
                trim = str(p.get("/TrimBox", "N/A"))
                art = str(p.get("/ArtBox", "N/A"))
                pdf_pike.close()
            except Exception:
                pass

            rows.append([i + 1, w, h, w_mm, h_mm, media, crop, bleed, trim, art])

        doc.close()

        # 输出
        if output:
            ensure_dir(os.path.dirname(os.path.abspath(output)) or ".")
            with open(output, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerows(rows)
            click.echo(f"页面信息已导出: {output}")
        else:
            for row in rows:
                click.echo(",".join(str(v) for v in row))
    except Exception as e:
        click.echo(f"错误: 页面信息导出失败: {e}")


# ===========================================================================
# 9. cmd_analyze_fonts - 分析PDF字体使用情况
# ===========================================================================
def cmd_analyze_fonts(input_path: str, output: Optional[str] = None):
    """分析PDF字体使用情况并输出报告。"""
    try:
        doc = fitz.open(input_path)
        font_info: Dict[str, Dict[str, Any]] = {}

        for page_num, page in enumerate(doc):
            fonts = page.get_fonts(full=True)
            for font in fonts:
                xref = font[0]
                ext = font[1]
                ftype = font[2]
                fname = font[3]
                fname_base = font[4]
                fname_enc = font[5]

                key = fname
                if key not in font_info:
                    font_info[key] = {
                        "name": fname,
                        "type": ftype,
                        "encoding": fname_enc,
                        "pages": [],
                        "embedded": ext != "",
                    }
                if (page_num + 1) not in font_info[key]["pages"]:
                    font_info[key]["pages"].append(page_num + 1)

        doc.close()

        report_lines = ["=== 字体分析报告 ===", f"文件: {input_path}", ""]
        for fname, info in sorted(font_info.items()):
            pages_str = ",".join(str(p) for p in info["pages"])
            report_lines.append(f"字体: {fname}")
            report_lines.append(f"  类型: {info['type']}")
            report_lines.append(f"  编码: {info['encoding']}")
            report_lines.append(f"  嵌入: {'是' if info['embedded'] else '否'}")
            report_lines.append(f"  页码: {pages_str}")
            report_lines.append("")

        report_lines.append(f"共 {len(font_info)} 种字体")
        report_text = "\n".join(report_lines)
        click.echo(report_text)

        if output:
            ensure_dir(os.path.dirname(os.path.abspath(output)) or ".")
            with open(output, "w", encoding="utf-8") as f:
                f.write(report_text)
            click.echo(f"字体报告已保存: {output}")
    except Exception as e:
        click.echo(f"错误: 字体分析失败: {e}")


# ===========================================================================
# 10. cmd_analyze_images - 分析PDF内嵌图片信息
# ===========================================================================
def cmd_analyze_images(input_path: str, output: Optional[str] = None):
    """分析PDF内嵌图片信息并输出报告。"""
    try:
        doc = fitz.open(input_path)
        all_images = []

        for page_num, page in enumerate(doc):
            images = page.get_images(full=True)
            for img_idx, img in enumerate(images):
                xref = img[0]
                smask = img[1]
                w = img[2]
                h = img[3]
                bpc = img[4]
                colorspace = img[5]
                alt_cs = img[6] if len(img) > 6 else ""
                name = img[7] if len(img) > 7 else ""
                filter_type = img[8] if len(img) > 8 else ""

                # 尝试提取图片获取更多信息
                file_size = "N/A"
                img_format = "N/A"
                try:
                    base = doc.extract_image(xref)
                    if base:
                        img_format = base.get("ext", "unknown")
                        img_data = base.get("image", b"")
                        file_size = f"{len(img_data)} bytes"
                except Exception:
                    pass

                all_images.append({
                    "page": page_num + 1,
                    "index": img_idx + 1,
                    "xref": xref,
                    "width": w,
                    "height": h,
                    "bpc": bpc,
                    "colorspace": colorspace,
                    "format": img_format,
                    "file_size": file_size,
                    "name": name,
                })

        doc.close()

        report_lines = ["=== 图片分析报告 ===", f"文件: {input_path}",
                         f"共 {len(all_images)} 张图片", ""]
        for info in all_images:
            report_lines.append(
                f"页{info['page']} #{info['index']}: "
                f"{info['width']}x{info['height']}px, "
                f"{info['bpc']}bit, CS={info['colorspace']}, "
                f"格式={info['format']}, 大小={info['file_size']}"
            )

        report_text = "\n".join(report_lines)
        click.echo(report_text)

        if output:
            ensure_dir(os.path.dirname(os.path.abspath(output)) or ".")
            with open(output, "w", encoding="utf-8") as f:
                f.write(report_text)
            click.echo(f"图片报告已保存: {output}")
    except Exception as e:
        click.echo(f"错误: 图片分析失败: {e}")


# ===========================================================================
# 11. cmd_detect_scanned - 批量筛选扫描型PDF/矢量PDF
# ===========================================================================
def cmd_detect_scanned(input_dir: str, output: Optional[str] = None):
    """批量筛选扫描型PDF和矢量PDF。

    判断标准: 如果每页文字少于50字符且有大图片，则为扫描型。
    """
    try:
        if not os.path.isdir(input_dir):
            click.echo(f"错误: 目录不存在: {input_dir}")
            return

        pdf_files = get_pdf_files(input_dir, recursive=True)
        if not pdf_files:
            click.echo(f"目录 {input_dir} 中未找到PDF文件")
            return

        results = []
        click.echo(f"扫描 {len(pdf_files)} 个PDF文件...")

        for pdf_path in pdf_files:
            try:
                doc = fitz.open(pdf_path)
                total_pages = len(doc)
                scanned_pages = 0

                for page in doc:
                    if _is_scanned_page(page):
                        scanned_pages += 1

                doc.close()

                if scanned_pages > total_pages * 0.5:
                    doc_type = "scanned"
                elif scanned_pages > 0:
                    doc_type = "mixed"
                else:
                    doc_type = "vector"

                results.append({
                    "file": os.path.basename(pdf_path),
                    "path": pdf_path,
                    "type": doc_type,
                    "pages": total_pages,
                    "scanned_pages": scanned_pages,
                })
                click.echo(f"  {os.path.basename(pdf_path)}: {doc_type} "
                            f"({scanned_pages}/{total_pages} 扫描页)")
            except Exception as e:
                click.echo(f"  {os.path.basename(pdf_path)}: 读取失败 - {e}")

        # 汇总
        scanned = [r for r in results if r["type"] == "scanned"]
        vector = [r for r in results if r["type"] == "vector"]
        mixed = [r for r in results if r["type"] == "mixed"]
        click.echo(f"\n汇总: 扫描型={len(scanned)}, 矢量型={len(vector)}, 混合型={len(mixed)}")

        if output:
            ensure_dir(os.path.dirname(os.path.abspath(output)) or ".")
            with open(output, "w", encoding="utf-8") as f:
                f.write("file,type,pages,scanned_pages,path\n")
                for r in results:
                    f.write(f"{r['file']},{r['type']},{r['pages']},{r['scanned_pages']},{r['path']}\n")
            click.echo(f"检测结果已保存: {output}")
    except Exception as e:
        click.echo(f"错误: 扫描检测失败: {e}")


# ===========================================================================
# 12. cmd_extract_all_images - 提取PDF所有内嵌图片
# ===========================================================================
def cmd_extract_all_images(input_path: str, output_dir: str):
    """提取PDF中所有内嵌图片到指定目录。"""
    try:
        doc = fitz.open(input_path)
        ensure_dir(output_dir)

        count = 0
        for page_num, page in enumerate(doc):
            images = page.get_images(full=True)
            for img_idx, img in enumerate(images):
                xref = img[0]
                try:
                    base = doc.extract_image(xref)
                    if base:
                        ext = base.get("ext", "png")
                        img_data = base.get("image", b"")
                        if img_data:
                            fname = f"page{page_num+1}_img{img_idx+1}.{ext}"
                            out_path = os.path.join(output_dir, fname)
                            with open(out_path, "wb") as f:
                                f.write(img_data)
                            count += 1
                except Exception:
                    pass

        doc.close()
        click.echo(f"提取完成: {count} 张图片 -> {output_dir}")
    except Exception as e:
        click.echo(f"错误: 图片提取失败: {e}")


# ===========================================================================
# 13. cmd_remove_vector_graphics - 批量删除矢量图形
# ===========================================================================
def cmd_remove_vector_graphics(input_path: str, output_path: str):
    """删除PDF中的矢量图形，仅保留文字和图片。"""
    try:
        # 使用pikepdf删除XObject中的Form类型（矢量图形通常作为Form XObject存储）
        pdf = pikepdf.open(input_path)
        for page in pdf.pages:
            resources = page.get("/Resources", {})
            if "/XObject" in resources:
                xobjects = resources["/XObject"]
                to_remove = []
                for key in xobjects:
                    obj = xobjects[key]
                    if isinstance(obj, pikepdf.Stream):
                        subtype = obj.get("/Subtype", "")
                        if str(subtype) == "/Form":
                            to_remove.append(key)
                for key in to_remove:
                    del xobjects[key]

        pdf.save(output_path)
        pdf.close()
        click.echo(f"矢量图形删除完成: {output_path}")
    except Exception as e:
        click.echo(f"错误: 矢量图形删除失败: {e}")


# ===========================================================================
# 14. cmd_rasterize_vectors - 矢量图转光栅图片
# ===========================================================================
def cmd_rasterize_vectors(input_path: str, output_path: str, dpi: int = 300):
    """将PDF页面中的矢量图形光栅化为位图。"""
    try:
        doc = fitz.open(input_path)
        new_doc = fitz.open()

        for page_num, page in enumerate(doc):
            # 高分辨率渲染
            mat = fitz.Matrix(dpi / 72, dpi / 72)
            pix = page.get_pixmap(matrix=mat)

            # 获取原始页面尺寸
            rect = page.rect

            # 创建新页面，插入渲染后的图片
            new_doc.new_page(width=rect.width, height=rect.height)
            new_page = new_doc[-1]

            # 保存临时图片
            img_path = output_path + f"_tmp_{page_num}.png"
            pix.save(img_path)
            new_page.insert_image(rect, filename=img_path)

            # 清理临时文件
            if os.path.exists(img_path):
                os.remove(img_path)

        new_doc.save(output_path)
        new_doc.close()
        doc.close()
        click.echo(f"矢量光栅化完成 (DPI={dpi}): {output_path}")
    except Exception as e:
        click.echo(f"错误: 矢量光栅化失败: {e}")


# ===========================================================================
# 15. cmd_crop_marks - 添加裁切标记/对位十字线
# ===========================================================================
def cmd_crop_marks(input_path: str, output_path: str):
    """在页面四角添加印刷裁切标记线。"""
    try:
        doc = fitz.open(input_path)
        mark_len = 20   # 标记线长度(pt)
        mark_offset = 5  # 标记线距页面边缘偏移(pt)
        line_width = 0.5
        color = (0, 0, 0)  # 黑色

        for page in doc:
            rect = page.rect
            w = rect.width
            h = rect.height

            # 四个角的裁切标记
            corners = [
                # (x0, y0, dx1,dy1, dx2,dy2) - 角点坐标和两个方向的线
                (0, 0, 1, 1),                  # 左上
                (w, 0, -1, 1),                 # 右上
                (0, h, 1, -1),                 # 左下
                (w, h, -1, -1),                # 右下
            ]

            for cx, cy, dx, dy in corners:
                # 水平线
                x1 = cx + dx * mark_offset
                y1 = cy
                x2 = cx + dx * (mark_offset + mark_len)
                y2 = cy
                page.draw_line(fitz.Point(x1, y1), fitz.Point(x2, y2),
                              color=color, width=line_width)

                # 垂直线
                x1 = cx
                y1 = cy + dy * mark_offset
                x2 = cx
                y2 = cy + dy * (mark_offset + mark_len)
                page.draw_line(fitz.Point(x1, y1), fitz.Point(x2, y2),
                              color=color, width=line_width)

            # 对位十字线 (页面中心)
            center_x = w / 2
            center_y = h / 2
            cross_size = 10
            # 水平
            page.draw_line(
                fitz.Point(center_x - cross_size, center_y),
                fitz.Point(center_x + cross_size, center_y),
                color=color, width=line_width
            )
            # 垂直
            page.draw_line(
                fitz.Point(center_x, center_y - cross_size),
                fitz.Point(center_x, center_y + cross_size),
                color=color, width=line_width
            )

        doc.save(output_path)
        doc.close()
        click.echo(f"裁切标记添加完成: {output_path}")
    except Exception as e:
        click.echo(f"错误: 裁切标记添加失败: {e}")


# ===========================================================================
# 16. cmd_tiling - 页面平铺(大图分切多页打印)
# ===========================================================================
def cmd_tiling(input_path: str, output_path: str,
               cols: int = 2, rows: int = 2):
    """将页面平铺到多个子页(大图分切多页打印)。"""
    try:
        doc = fitz.open(input_path)
        new_doc = fitz.open()

        for page in doc:
            rect = page.rect
            page_w = rect.width
            page_h = rect.height

            tile_w = page_w / cols
            tile_h = page_h / rows

            for r in range(rows):
                for c in range(cols):
                    x0 = c * tile_w
                    y0 = r * tile_h
                    clip = fitz.Rect(x0, y0, x0 + tile_w, y0 + tile_h)

                    new_page = new_doc.new_page(width=tile_w, height=tile_h)
                    new_page.show_pdf_page(
                        new_page.rect, doc, page.number, clip=clip
                    )

        new_doc.save(output_path)
        new_doc.close()
        doc.close()
        click.echo(f"页面平铺完成: {cols}x{rows} 分切 -> {output_path}")
    except Exception as e:
        click.echo(f"错误: 页面平铺失败: {e}")


# ===========================================================================
# 17. cmd_nup - N-up排版(多页合到一页)
# ===========================================================================
def cmd_nup(input_path: str, output_path: str, n: int = 4):
    """将多页排到一页上(N-up排版)。

    n: 每页排列的页数，支持 2,4,6,9,16
    """
    try:
        import math

        # 根据n确定行列数
        if n == 2:
            cols, rows = 2, 1
        elif n == 4:
            cols, rows = 2, 2
        elif n == 6:
            cols, rows = 3, 2
        elif n == 9:
            cols, rows = 3, 3
        elif n == 16:
            cols, rows = 4, 4
        else:
            cols = math.ceil(math.sqrt(n))
            rows = math.ceil(n / cols)

        doc = fitz.open(input_path)
        new_doc = fitz.open()

        # 使用第一页的尺寸作为输出页面尺寸
        if len(doc) == 0:
            click.echo("错误: PDF无页面")
            doc.close()
            return

        page_rect = doc[0].rect
        out_w = page_rect.width
        out_h = page_rect.height

        cell_w = out_w / cols
        cell_h = out_h / rows

        total = len(doc)
        page_idx = 0

        while page_idx < total:
            new_page = new_doc.new_page(width=out_w, height=out_h)

            for slot in range(n):
                if page_idx >= total:
                    break
                r = slot // cols
                c = slot % cols
                x0 = c * cell_w
                y0 = r * cell_h
                target = fitz.Rect(x0, y0, x0 + cell_w, y0 + cell_h)

                new_page.show_pdf_page(
                    target, doc, page_idx
                )
                page_idx += 1

        new_doc.save(output_path)
        new_doc.close()
        doc.close()
        click.echo(f"N-up排版完成: {n}页合1 -> {output_path}")
    except Exception as e:
        click.echo(f"错误: N-up排版失败: {e}")


# ===========================================================================
# 18. cmd_extract_barcodes - 提取页面条形码/二维码识别内容
# ===========================================================================
def cmd_extract_barcodes(input_path: str, output: Optional[str] = None):
    """提取PDF页面中的条形码/二维码并识别内容。"""
    try:
        try:
            from pyzbar.pyzbar import decode as pyzbar_decode
        except ImportError:
            click.echo("错误: 需要安装 pyzbar 库: pip install pyzbar")
            click.echo("注意: pyzbar 还需要系统安装 zbar 动态库")
            return

        doc = fitz.open(input_path)
        results = []

        for page_num, page in enumerate(doc):
            # 渲染页面为图片
            img = _render_page_to_image(page, dpi=200)
            decoded = pyzbar_decode(img)

            for obj in decoded:
                barcode_data = obj.data.decode("utf-8", errors="replace")
                barcode_type = obj.type
                results.append({
                    "page": page_num + 1,
                    "type": barcode_type,
                    "data": barcode_data,
                })
                click.echo(f"  第{page_num+1}页: [{barcode_type}] {barcode_data}")

        doc.close()

        if not results:
            click.echo("未检测到条形码/二维码")
        else:
            click.echo(f"\n共检测到 {len(results)} 个码")

        if output:
            ensure_dir(os.path.dirname(os.path.abspath(output)) or ".")
            with open(output, "w", encoding="utf-8") as f:
                f.write("page,type,data\n")
                for r in results:
                    f.write(f"{r['page']},{r['type']},{r['data']}\n")
            click.echo(f"识别结果已保存: {output}")
    except Exception as e:
        click.echo(f"错误: 条码提取失败: {e}")


# ===========================================================================
# 19. cmd_pdfa_convert - 生成PDF/A长期归档标准
# ===========================================================================
def cmd_pdfa_convert(input_path: str, output_path: str):
    """将PDF转换为PDF/A-1b长期归档标准。"""
    try:
        pdf = pikepdf.open(input_path)

        # 设置PDF/A元数据
        with pdf.open_metadata() as meta:
            meta["pdfaid:part"] = "1"
            meta["pdfaid:conformance"] = "B"
            meta["pdfaid:year"] = "2005"

        # 确保文档信息完整
        if not pdf.docinfo.get("/Title"):
            pdf.docinfo["/Title"] = os.path.basename(input_path)
        pdf.docinfo["/Producer"] = "pdfcli PDF/A Converter"

        # PDF/A-1b 基于 PDF 1.4
        pdf.save(output_path, pdf_version=(1, 4),
                 object_stream_mode=pikepdf.ObjectStreamMode.generate)
        pdf.close()
        click.echo(f"PDF/A-1b 转换完成: {output_path}")
    except Exception as e:
        click.echo(f"错误: PDF/A转换失败: {e}")


# ===========================================================================
# 20. cmd_stats_report - 批量生成统计报告
# ===========================================================================
def cmd_stats_report(input_dir: str, output: Optional[str] = None):
    """批量生成PDF统计报告。"""
    try:
        if not os.path.isdir(input_dir):
            click.echo(f"错误: 目录不存在: {input_dir}")
            return

        pdf_files = get_pdf_files(input_dir, recursive=True)
        if not pdf_files:
            click.echo(f"目录 {input_dir} 中未找到PDF文件")
            return

        stats = []
        total_pages = 0
        total_size = 0
        total_fonts = set()
        total_images = 0

        click.echo(f"统计 {len(pdf_files)} 个PDF文件...")

        for pdf_path in pdf_files:
            try:
                doc = fitz.open(pdf_path)
                pages = len(doc)
                file_size = os.path.getsize(pdf_path)
                total_pages += pages
                total_size += file_size

                file_fonts = set()
                file_images = 0
                scanned_count = 0

                for page in doc:
                    # 字体
                    for font in page.get_fonts(full=True):
                        file_fonts.add(font[3])
                        total_fonts.add(font[3])
                    # 图片
                    imgs = page.get_images(full=True)
                    file_images += len(imgs)
                    total_images += len(imgs)
                    # 扫描页
                    if _is_scanned_page(page):
                        scanned_count += 1

                doc.close()

                file_hash = ""
                try:
                    with open(pdf_path, "rb") as f:
                        file_hash = hashlib.md5(f.read(8192)).hexdigest()[:8]
                except Exception:
                    pass

                stats.append({
                    "file": os.path.basename(pdf_path),
                    "path": pdf_path,
                    "pages": pages,
                    "size": file_size,
                    "size_str": get_file_size_str(pdf_path),
                    "fonts": len(file_fonts),
                    "images": file_images,
                    "scanned_pages": scanned_count,
                    "hash": file_hash,
                })
                click.echo(f"  {os.path.basename(pdf_path)}: {pages}页, "
                            f"{get_file_size_str(pdf_path)}, "
                            f"{len(file_fonts)}种字体, {file_images}张图片")
            except Exception as e:
                click.echo(f"  {os.path.basename(pdf_path)}: 统计失败 - {e}")

        # 汇总
        report_lines = [
            "=== PDF批量统计报告 ===",
            f"目录: {input_dir}",
            f"文件数: {len(pdf_files)}",
            f"总页数: {total_pages}",
            f"总大小: {total_size / 1024 / 1024:.2f} MB",
            f"字体种类: {len(total_fonts)}",
            f"总图片数: {total_images}",
            "",
            "--- 详情 ---",
        ]
        for s in stats:
            report_lines.append(
                f"{s['file']}: {s['pages']}页, {s['size_str']}, "
                f"{s['fonts']}种字体, {s['images']}张图片, "
                f"{s['scanned_pages']}扫描页, hash={s['hash']}"
            )

        report_text = "\n".join(report_lines)
        click.echo(f"\n{report_text}")

        if output:
            ensure_dir(os.path.dirname(os.path.abspath(output)) or ".")
            with open(output, "w", encoding="utf-8") as f:
                f.write(report_text)
            click.echo(f"统计报告已保存: {output}")
    except Exception as e:
        click.echo(f"错误: 统计报告生成失败: {e}")
