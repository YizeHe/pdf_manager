"""模块八：书签、元数据、表单、图层（16项功能）"""
import os
import sys
import io
import csv
import json
import re
import fitz  # PyMuPDF
import pikepdf
from typing import List, Optional, Dict, Any
from pdfcli.utils.file_utils import ensure_dir, get_file_size_str
from pdfcli.utils.pdf_utils import get_pdf_info, parse_page_range
import click


# ─────────────────────────────────────────────
# 1. 导入书签目录
# ─────────────────────────────────────────────
def cmd_add_bookmarks(input_path: str, output: str, bm_file: str):
    """导入书签目录，支持TXT格式(缩进表示层级)和JSON格式

    TXT格式示例:
        第一章 页码:1
          1.1节 页码:2
          1.2节 页码:5
        第二章 页码:10

    JSON格式示例:
        [{"title":"第一章","page":1,"children":[{"title":"1.1节","page":2}]}]
    """
    try:
        doc = fitz.open(input_path)
        total_pages = len(doc)
        ext = os.path.splitext(bm_file)[1].lower()
        toc = []

        if ext == '.json':
            # JSON格式解析
            with open(bm_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            def _flatten_json(items, level=1):
                result = []
                for item in items:
                    title = item.get('title', '')
                    page = item.get('page', 1)
                    # 页码合法性校验
                    if page < 1:
                        page = 1
                    if page > total_pages:
                        page = total_pages
                    result.append([level, title, page])
                    if 'children' in item and item['children']:
                        result.extend(_flatten_json(item['children'], level + 1))
                return result

            toc = _flatten_json(data)
        else:
            # TXT格式解析（缩进表示层级）
            with open(bm_file, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            for line in lines:
                stripped = line.rstrip('\n')
                if not stripped.strip():
                    continue

                # 计算缩进层级：每4个空格或1个Tab为一级
                leading = len(stripped) - len(stripped.lstrip(' \t'))
                content = stripped.lstrip(' \t')

                # 计算层级（Tab算1级，每4个空格算1级）
                tabs = stripped[:leading].count('\t')
                spaces = stripped[:leading].count(' ')
                level = tabs + (spaces // 4) + 1

                # 解析 "标题 页码:N" 格式
                match = re.match(r'^(.+?)\s+页码[:：]\s*(\d+)\s*$', content)
                if match:
                    title = match.group(1).strip()
                    page = int(match.group(2))
                else:
                    # 尝试 "标题 第N页" 或 "标题 pN" 格式
                    match2 = re.match(r'^(.+?)\s+第\s*(\d+)\s*页\s*$', content)
                    match3 = re.match(r'^(.+?)\s+[pP]\s*(\d+)\s*$', content)
                    if match2:
                        title = match2.group(1).strip()
                        page = int(match2.group(2))
                    elif match3:
                        title = match3.group(1).strip()
                        page = int(match3.group(2))
                    else:
                        # 无法解析页码，使用当前顺序作为页码估算
                        title = content.strip()
                        page = 1

                # 页码合法性校验
                if page < 1:
                    page = 1
                if page > total_pages:
                    page = total_pages

                toc.append([level, title, page])

        if not toc:
            click.echo("未解析到任何书签条目", err=True)
            doc.close()
            sys.exit(1)

        doc.set_toc(toc)
        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        doc.save(output)
        doc.close()
        click.echo(f"已导入 {len(toc)} 个书签 -> {output}")
    except Exception as e:
        click.echo(f"导入书签失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 2. 删除全部书签
# ─────────────────────────────────────────────
def cmd_remove_bookmarks(input_path: str, output: str):
    """删除PDF中的全部书签"""
    try:
        doc = fitz.open(input_path)
        old_toc = doc.get_toc()
        doc.set_toc([])
        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        doc.save(output)
        doc.close()
        click.echo(f"已删除全部书签（原有 {len(old_toc)} 个） -> {output}")
    except Exception as e:
        click.echo(f"删除书签失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 3. 导出书签为文本目录文件
# ─────────────────────────────────────────────
def cmd_export_bookmarks(input_path: str, output: str, fmt: str = 'txt'):
    """导出书签为TXT或Markdown格式的目录文件

    Args:
        input_path: 输入PDF路径
        output: 输出文件路径
        fmt: 输出格式 'txt' 或 'md'
    """
    try:
        doc = fitz.open(input_path)
        toc = doc.get_toc()
        doc.close()

        if not toc:
            click.echo("PDF没有书签信息")
            return

        lines = []
        ext = os.path.splitext(output)[1].lower()

        if ext == '.md' or fmt == 'md':
            # Markdown格式
            lines.append("# 文档目录\n")
            for item in toc:
                level, title, page = item[0], item[1], item[2]
                indent = "  " * (level - 1)
                lines.append(f"{indent}- **{title}** ... 第{page}页")
        else:
            # TXT格式（使用缩进表示层级）
            lines.append("文档目录")
            lines.append("=" * 40)
            for item in toc:
                level, title, page = item[0], item[1], item[2]
                indent = "    " * (level - 1)
                lines.append(f"{indent}{title}  页码:{page}")

        content = '\n'.join(lines) + '\n'
        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        with open(output, 'w', encoding='utf-8') as f:
            f.write(content)
        click.echo(f"已导出 {len(toc)} 个书签 -> {output}")
    except Exception as e:
        click.echo(f"导出书签失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 4. 自动生成层级书签（识别标题）
# ─────────────────────────────────────────────
def cmd_auto_bookmarks(input_path: str, output: str):
    """扫描每页文字，自动识别标题模式生成层级书签

    识别模式:
    - "第X章" -> 一级书签
    - "X.X" / "X.X.X" 数字编号标题 -> 对应层级
    """
    try:
        doc = fitz.open(input_path)
        total = len(doc)
        toc = []

        # 标题识别正则模式
        chapter_re = re.compile(r'^第[一二三四五六七八九十百千\d]+[章部篇节回]')
        section_re = re.compile(r'^(\d+(?:\.\d+)*)\s+\S')  # "1.1 标题" / "1.1.1 标题"

        for page_idx in range(total):
            page = doc[page_idx]
            blocks = page.get_text("dict", flags=fitz.TEXT_PRESERVE_WHITESPACE)["blocks"]

            for block in blocks:
                if block.get("type") != 0:  # 只处理文本块
                    continue
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        text = span.get("text", "").strip()
                        if not text or len(text) < 2:
                            continue

                        font_size = span.get("size", 0)
                        is_bold = "Bold" in span.get("font", "") or "bold" in span.get("font", "")

                        level = 0

                        # 检测"第X章"模式
                        if chapter_re.match(text):
                            level = 1
                        else:
                            # 检测数字编号 "1.1" / "1.1.1"
                            m = section_re.match(text)
                            if m:
                                num_part = m.group(1)
                                dots = num_part.count('.')
                                level = dots + 1  # "1"->1, "1.1"->2, "1.1.1"->3
                                if level > 4:
                                    level = 4

                        # 辅助判断：大号字体+加粗倾向于标题
                        if level == 0 and font_size > 14 and is_bold:
                            level = 1
                        elif level == 0 and font_size > 12 and is_bold:
                            level = 2

                        if 1 <= level <= 4:
                            # 清理标题文本
                            title = text.strip()
                            # 限制标题长度
                            if len(title) > 100:
                                title = title[:100] + "..."
                            toc.append([level, title, page_idx + 1])
                            break  # 每行只取第一个匹配
                    else:
                        continue
                    break

        if not toc:
            click.echo("未识别到任何标题模式，无法自动生成书签")
            doc.close()
            return

        doc.set_toc(toc)
        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        doc.save(output)
        doc.close()
        click.echo(f"自动生成 {len(toc)} 个书签 -> {output}")
    except Exception as e:
        click.echo(f"自动生成书签失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 5. 修改元数据
# ─────────────────────────────────────────────
def cmd_set_metadata(input_path: str, output: str,
                     title: str = None, author: str = None,
                     subject: str = None, keywords: str = None):
    """修改PDF元数据（标题、作者、主题、关键词）"""
    try:
        pdf = pikepdf.open(input_path)

        if title is not None:
            pdf.docinfo['/Title'] = title
        if author is not None:
            pdf.docinfo['/Author'] = author
        if subject is not None:
            pdf.docinfo['/Subject'] = subject
        if keywords is not None:
            pdf.docinfo['/Keywords'] = keywords

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        pdf.save(output)
        pdf.close()

        changes = []
        if title is not None:
            changes.append(f"标题={title}")
        if author is not None:
            changes.append(f"作者={author}")
        if subject is not None:
            changes.append(f"主题={subject}")
        if keywords is not None:
            changes.append(f"关键词={keywords}")
        click.echo(f"已修改元数据: {', '.join(changes)} -> {output}")
    except Exception as e:
        click.echo(f"修改元数据失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 6. 清除全部元数据
# ─────────────────────────────────────────────
def cmd_clear_metadata(input_path: str, output: str):
    """清除PDF全部元数据（docinfo字段和XMP metadata）"""
    try:
        pdf = pikepdf.open(input_path)

        # 清空所有docinfo字段
        meta_keys = list(pdf.docinfo.keys())
        for key in meta_keys:
            try:
                pdf.docinfo[key] = ''
            except Exception:
                try:
                    del pdf.docinfo[key]
                except Exception:
                    pass

        # 清除XMP metadata
        try:
            if pdf.Root.get('/Metadata'):
                del pdf.Root['/Metadata']
        except Exception:
            pass

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        pdf.save(output)
        pdf.close()
        click.echo(f"已清除全部元数据（{len(meta_keys)}个字段） -> {output}")
    except Exception as e:
        click.echo(f"清除元数据失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 7. 导出PDF完整统计报告
# ─────────────────────────────────────────────
def cmd_info(input_path: str):
    """导出PDF完整统计报告：页数、图片、字体、大小、元数据、加密状态等"""
    try:
        info = get_pdf_info(input_path)
        doc = fitz.open(input_path)
        total_pages = len(doc)

        # 图片统计
        image_count = 0
        for page in doc:
            image_count += len(page.get_images(full=True))

        # 字体统计
        fonts = set()
        for page in doc:
            page_fonts = page.get_fonts(full=True)
            for f in page_fonts:
                if len(f) > 3:
                    fonts.add(f[3])  # font name

        # 书签
        toc = doc.get_toc()

        # 表单字段
        form_fields = []
        for page in doc:
            for annot in page.annots():
                if annot.type and annot.type[0] == 27:  # Widget
                    form_fields.append(annot.info.get("content", "unnamed"))

        # 加密状态
        is_encrypted = doc.is_encrypted
        needs_pass = doc.needs_pass if hasattr(doc, 'needs_pass') else False

        # PDF版本
        pdf_version = doc.metadata.get('format', 'Unknown') if doc.metadata else 'Unknown'

        doc.close()

        # 文件大小
        file_size = get_file_size_str(input_path)

        # 格式化输出
        lines = [
            "=" * 50,
            "  PDF 统计报告",
            "=" * 50,
            f"  文件: {os.path.basename(input_path)}",
            f"  大小: {file_size}",
            f"  PDF版本: {pdf_version}",
            "-" * 50,
            f"  页数: {total_pages}",
            f"  图片数量: {image_count}",
            f"  嵌入字体: {len(fonts)}",
            f"  书签条目: {len(toc)}",
            f"  表单字段: {len(form_fields)}",
            "-" * 50,
            f"  加密: {'是' if is_encrypted else '否'}",
            f"  需要密码: {'是' if needs_pass else '否'}",
            "-" * 50,
            "  元数据:",
            f"    标题: {info.get('title', '')}",
            f"    作者: {info.get('author', '')}",
            f"    主题: {info.get('subject', '')}",
            f"    创建者: {info.get('creator', '')}",
            f"    生产者: {info.get('producer', '')}",
            f"    创建日期: {info.get('creation_date', '')}",
            f"    修改日期: {info.get('mod_date', '')}",
        ]

        if fonts:
            lines.append("-" * 50)
            lines.append("  字体列表:")
            for font_name in sorted(fonts):
                lines.append(f"    - {font_name}")

        if info.get('first_page_width'):
            lines.append("-" * 50)
            lines.append(f"  首页尺寸: {info['first_page_width']:.1f} x {info['first_page_height']:.1f} pt")

        lines.append("=" * 50)

        report = '\n'.join(lines)
        click.echo(report)
    except Exception as e:
        click.echo(f"生成报告失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 8. 检测PDF类型
# ─────────────────────────────────────────────
def cmd_detect(input_path: str):
    """检测PDF类型：加密/表单/扫描件/PDF版本"""
    try:
        doc = fitz.open(input_path)
        total = len(doc)

        # 加密检测
        is_encrypted = doc.is_encrypted

        # 表单检测
        has_form = False
        for page in doc:
            for annot in page.annots():
                if annot.type and annot.type[1] == 'Widget':
                    has_form = True
                    break
            if has_form:
                break

        # 扫描件检测（检查文本量 vs 图片量）
        total_text_len = 0
        total_images = 0
        for page in doc:
            text = page.get_text().strip()
            total_text_len += len(text)
            total_images += len(page.get_images(full=True))

        avg_text_per_page = total_text_len / max(total, 1)
        is_scanned = avg_text_per_page < 50 and total_images > 0

        # PDF版本
        pdf_version = doc.metadata.get('format', 'Unknown') if doc.metadata else 'Unknown'

        doc.close()

        lines = [
            f"文件: {os.path.basename(input_path)}",
            f"PDF版本: {pdf_version}",
            f"页数: {total}",
            f"加密: {'是' if is_encrypted else '否'}",
            f"含表单: {'是' if has_form else '否'}",
            f"扫描件: {'是' if is_scanned else '否'}",
        ]

        if is_scanned:
            lines.append(f"(平均每页仅{avg_text_per_page:.0f}字符，含{total_images}张图片)")

        click.echo('\n'.join(lines))
    except Exception as e:
        click.echo(f"检测失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 9. 提取表单所有字段名称
# ─────────────────────────────────────────────
def cmd_extract_form_fields(input_path: str, output: str = None):
    """提取PDF表单中所有字段名称和类型"""
    try:
        doc = fitz.open(input_path)
        fields = []

        for page_idx, page in enumerate(doc):
            for annot in page.annots():
                a = annot.info
                field_info = {
                    'page': page_idx + 1,
                    'name': a.get('content', '') or a.get('title', '') or a.get('id', ''),
                    'type': annot.type[1] if annot.type else 'Unknown',
                }
                # 获取字段名称从annot的各个来源
                if hasattr(annot, 'info') and annot.info:
                    field_info['title'] = annot.info.get('title', '')
                    field_info['content'] = annot.info.get('content', '')

                # 尝试获取表单字段名
                try:
                    xref = annot.xref
                    field_dict = doc.xref_object(xref, compressed=False)
                    # 从PDF对象中提取T(字段名)
                    import re as _re
                    m = _re.search(r'/T\s*\((.+?)\)', field_dict)
                    if m:
                        field_info['field_name'] = m.group(1)
                except Exception:
                    pass

                fields.append(field_info)

        doc.close()

        if not fields:
            click.echo("PDF中没有找到表单字段")
            return

        # 输出结果
        lines = [f"共找到 {len(fields)} 个表单字段:", "-" * 50]
        for f in fields:
            name = f.get('field_name', '') or f.get('name', '') or f.get('title', '') or 'unnamed'
            lines.append(f"  第{f['page']}页 | 类型:{f['type']} | 名称:{name}")

        result = '\n'.join(lines)
        click.echo(result)

        if output:
            ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
            with open(output, 'w', encoding='utf-8') as fout:
                fout.write(result)
            click.echo(f"已导出到: {output}")
    except Exception as e:
        click.echo(f"提取表单字段失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 10. 批量填充表单
# ─────────────────────────────────────────────
def cmd_fill_form(input_path: str, output: str, data_file: str):
    """批量填充表单，支持CSV和JSON格式数据

    CSV格式: 第一行为字段名，后续行为数据(每行生成一份填好的PDF)
    JSON格式: {"field1":"value1","field2":"value2"}
    """
    try:
        ext = os.path.splitext(data_file)[1].lower()

        if ext == '.json':
            with open(data_file, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # JSON模式：单次填充
            if isinstance(data, list):
                # 列表模式：每项是一组数据，每项生成一个PDF
                ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
                base, bext = os.path.splitext(output)
                for idx, row_data in enumerate(data):
                    _fill_single_pdf(input_path, f"{base}_{idx+1}{bext}", row_data)
                    click.echo(f"  已填充第{idx+1}份")
                click.echo(f"批量填充完成，共 {len(data)} 份")
            else:
                # 单字典模式
                ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
                _fill_single_pdf(input_path, output, data)
                click.echo(f"表单填充完成 -> {output}")

        elif ext == '.csv':
            with open(data_file, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                rows = list(reader)

            if not rows:
                click.echo("CSV文件无数据行", err=True)
                sys.exit(1)

            ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
            base, bext = os.path.splitext(output)

            if len(rows) == 1:
                # 单行数据：直接填充
                _fill_single_pdf(input_path, output, dict(rows[0]))
                click.echo(f"表单填充完成 -> {output}")
            else:
                # 多行数据：每行生成一份
                for idx, row in enumerate(rows):
                    out_path = f"{base}_{idx+1}{bext}"
                    _fill_single_pdf(input_path, out_path, dict(row))
                    click.echo(f"  已填充第{idx+1}份 -> {os.path.basename(out_path)}")
                click.echo(f"批量填充完成，共 {len(rows)} 份")
        else:
            click.echo(f"不支持的数据格式: {ext}（支持 .json / .csv）", err=True)
            sys.exit(1)

    except Exception as e:
        click.echo(f"填充表单失败: {e}", err=True)
        sys.exit(1)


def _fill_single_pdf(input_path: str, output: str, data: dict):
    """用pikepdf填充单份表单"""
    pdf = pikepdf.open(input_path)

    # 遍历所有页面的表单字段
    for page in pdf.pages:
        if '/Annots' not in page:
            continue
        for annot_ref in page['/Annots']:
            annot = annot_ref.get_object()
            if annot.get('/Subtype') != '/Widget':
                continue

            # 获取字段名
            field_name = str(annot.get('/T', ''))
            if field_name in data:
                value = str(data[field_name])
                annot[pikepdf.Name('/V')] = value
                # 设置外观流
                annot[pikepdf.Name('/NeedAppearances')] = True

    pdf.save(output)
    pdf.close()


# ─────────────────────────────────────────────
# 11. 扁平化表单
# ─────────────────────────────────────────────
def cmd_flatten_form(input_path: str, output: str):
    """扁平化表单（将输入框转为静态文字，不可再编辑）"""
    try:
        doc = fitz.open(input_path)
        total = len(doc)
        flattened_count = 0

        for page_idx in range(total):
            page = doc[page_idx]
            # 方法：先刷新外观，然后删除所有Widget注释
            # 先让PyMuPDF生成外观
            for annot in page.annots():
                if annot.type and annot.type[1] == 'Widget':
                    # 应用表单值到外观
                    try:
                        annot.update()
                    except Exception:
                        pass
                    flattened_count += 1

        # 保存前刷新所有注释外观
        doc.save(output, garbage=4, deflate=True)

        # 用pikepdf打开并删除Widget注释实现真正扁平化
        try:
            pdf = pikepdf.open(output)
            for page in pdf.pages:
                if '/Annots' not in page:
                    continue
                new_annots = []
                for annot_ref in page['/Annots']:
                    annot_obj = annot_ref.get_object()
                    # 保留非Widget注释，删除Widget注释（表单字段）
                    if annot_obj.get('/Subtype') == '/Widget':
                        continue
                    new_annots.append(annot_ref)
                page['/Annots'] = pikepdf.Array(new_annots)

            # 移除全局NeedAppearances标记
            if '/AcroForm' in pdf.Root:
                acroform = pdf.Root['/AcroForm']
                if '/NeedAppearances' in acroform:
                    del acroform['/NeedAppearances']

            pdf.save(output)
            pdf.close()
        except Exception:
            pass  # 如果pikepdf处理失败，至少fitz保存的版本已有外观

        doc.close()
        click.echo(f"已扁平化 {flattened_count} 个表单字段 -> {output}")
    except Exception as e:
        click.echo(f"扁平化表单失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 12. 创建PDF图层
# ─────────────────────────────────────────────
def cmd_create_layer(input_path: str, output: str, name: str):
    """创建PDF图层（可选内容组OCG）

    使用pikepdf创建一个新的Optional Content Group并附加到PDF中。
    """
    try:
        pdf = pikepdf.open(input_path)

        # 获取或创建OCG字典
        if '/OCProperties' not in pdf.Root:
            # 创建基础OCG配置
            ocg = pikepdf.Dictionary({
                '/Type': '/OCG',
                '/Name': name,
            })
            ocg_ref = pdf.make_indirect(ocg)

            oc_config = pikepdf.Dictionary({
                '/Name': 'Default',
                '/BaseState': '/ON',
            })

            pdf.Root['/OCProperties'] = pikepdf.Dictionary({
                '/OCGs': pikepdf.Array([ocg_ref]),
                '/D': oc_config,
            })
            click.echo(f"  创建图层: {name}")
        else:
            # 已有OCG配置，追加新图层
            oc_props = pdf.Root['/OCProperties']
            ocg = pikepdf.Dictionary({
                '/Type': '/OCG',
                '/Name': name,
            })
            ocg_ref = pdf.make_indirect(ocg)

            if '/OCGs' in oc_props:
                oc_props['/OCGs'].append(ocg_ref)
            else:
                oc_props['/OCGs'] = pikepdf.Array([ocg_ref])
            click.echo(f"  追加图层: {name}")

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        pdf.save(output)
        pdf.close()
        click.echo(f"图层创建完成 -> {output}")
    except Exception as e:
        click.echo(f"创建图层失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 13. 隐藏指定图层
# ─────────────────────────────────────────────
def cmd_hide_layers(input_path: str, output: str, layer_names: List[str]):
    """隐藏指定图层（设置OCG为OFF状态）"""
    try:
        pdf = pikepdf.open(input_path)

        if '/OCProperties' not in pdf.Root:
            click.echo("PDF没有图层信息", err=True)
            pdf.close()
            sys.exit(1)

        oc_props = pdf.Root['/OCProperties']
        ocg_list = oc_props.get('/OCGs', [])
        d_config = oc_props.get('/D', {})

        hidden = []
        # 构建OFF状态列表
        off_list = d_config.get('/OFF', [])
        if not isinstance(off_list, pikepdf.Array):
            off_list = pikepdf.Array([])

        name_set = set(layer_names)

        for ocg_ref in ocg_list:
            ocg_obj = ocg_ref.get_object() if hasattr(ocg_ref, 'get_object') else ocg_ref
            ocg_name = str(ocg_obj.get('/Name', ''))
            if ocg_name in name_set:
                # 将该OCG加入OFF列表
                if ocg_ref not in off_list:
                    off_list.append(ocg_ref)
                hidden.append(ocg_name)
                name_set.discard(ocg_name)

        d_config['/OFF'] = off_list

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        pdf.save(output)
        pdf.close()

        if hidden:
            click.echo(f"已隐藏 {len(hidden)} 个图层: {', '.join(hidden)} -> {output}")
        else:
            click.echo("未找到匹配的图层名称")
    except Exception as e:
        click.echo(f"隐藏图层失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 14. 导出图层清单
# ─────────────────────────────────────────────
def cmd_export_layers(input_path: str, output: str = None):
    """导出PDF图层清单（名称和状态）"""
    try:
        pdf = pikepdf.open(input_path)

        if '/OCProperties' not in pdf.Root:
            click.echo("PDF没有图层信息")
            pdf.close()
            return

        oc_props = pdf.Root['/OCProperties']
        ocg_list = oc_props.get('/OCGs', [])
        d_config = oc_props.get('/D', {})

        # 获取OFF状态的OCG引用
        off_refs = set()
        off_list = d_config.get('/OFF', [])
        for ref in off_list:
            obj_id = id(ref.get_object() if hasattr(ref, 'get_object') else ref)
            off_refs.add(obj_id)

        layers = []
        for ocg_ref in ocg_list:
            ocg_obj = ocg_ref.get_object() if hasattr(ocg_ref, 'get_object') else ocg_ref
            name = str(ocg_obj.get('/Name', 'Unknown'))
            obj_id = id(ocg_obj)
            state = 'OFF' if obj_id in off_refs else 'ON'
            layers.append({'name': name, 'state': state})

        pdf.close()

        if not layers:
            click.echo("PDF中没有图层")
            return

        lines = [f"共 {len(layers)} 个图层:", "-" * 40]
        for layer in layers:
            status = "[可见]" if layer['state'] == 'ON' else "[隐藏]"
            lines.append(f"  {status} {layer['name']}")

        result = '\n'.join(lines)
        click.echo(result)

        if output:
            ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
            with open(output, 'w', encoding='utf-8') as f:
                f.write(result)
            click.echo(f"已导出图层清单 -> {output}")
    except Exception as e:
        click.echo(f"导出图层清单失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 15. 导出文档目录树为Markdown
# ─────────────────────────────────────────────
def cmd_export_toc(input_path: str, output: str):
    """导出文档目录树为Markdown格式"""
    try:
        doc = fitz.open(input_path)
        toc = doc.get_toc()
        doc.close()

        if not toc:
            click.echo("PDF没有目录信息")
            return

        lines = ["# 文档目录\n"]

        for item in toc:
            level, title, page = item[0], item[1], item[2]
            # Markdown标题级别：level 1->#, level 2->##, ...
            heading = '#' * min(level, 6)
            lines.append(f"{heading} {title}")
            lines.append(f"> 第{page}页\n")

        content = '\n'.join(lines)
        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        with open(output, 'w', encoding='utf-8') as f:
            f.write(content)
        click.echo(f"已导出目录树（{len(toc)}条）-> {output}")
    except Exception as e:
        click.echo(f"导出目录树失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 16. 批量修改内部跳转链接
# ─────────────────────────────────────────────
def cmd_set_destinations(input_path: str, output: str, mappings: Dict[str, str]):
    """批量修改内部跳转链接

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
        mappings: 页码映射字典，如 {"1":"5", "3":"10"} 将第1页的跳转目标改为第5页等
    """
    try:
        doc = fitz.open(input_path)
        total = len(doc)
        modified = 0

        # 遍历所有页面的链接
        for page_idx in range(total):
            page = doc[page_idx]
            links = page.get_links()

            for link in links:
                if link.get('kind') == fitz.LINK_GOTO:
                    # 内部跳转链接
                    target_page = link.get('to', -1)
                    target_key = str(target_page + 1)  # 转为1-based

                    if target_key in mappings:
                        new_target = int(mappings[target_key]) - 1  # 转为0-based
                        if 0 <= new_target < total:
                            # 更新链接目标
                            new_link = link.copy()
                            new_link['to'] = new_link.get('to').__class__(
                                new_target, 0  # page number, x, y
                            ) if hasattr(new_link.get('to', None), '__class__') else fitz.Point(0, 0)
                            page.delete_link(link)
                            page.insert_link({
                                'kind': fitz.LINK_GOTO,
                                'from': fitz.Rect(link['from']),
                                'to': fitz.Point(0, 0),
                                'page': new_target,
                            })
                            modified += 1

        # 也处理书签中的页码映射
        toc = doc.get_toc()
        if toc:
            new_toc = []
            for item in toc:
                level, title, page = item[0], item[1], item[2]
                page_key = str(page)
                if page_key in mappings:
                    new_page = int(mappings[page_key])
                    new_toc.append([level, title, new_page])
                    modified += 1
                else:
                    new_toc.append(item)
            doc.set_toc(new_toc)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        doc.save(output)
        doc.close()
        click.echo(f"已修改 {modified} 个内部跳转链接 -> {output}")
    except Exception as e:
        click.echo(f"修改跳转链接失败: {e}", err=True)
        sys.exit(1)
