"""模块一：基础文档结构操作（32项功能）"""
import os
import io
import sys
import re
import datetime
import fitz  # PyMuPDF
import pikepdf
import click
from typing import List, Tuple, Optional

from pdfcli.utils.unit_utils import parse_length
from pdfcli.utils.file_utils import ensure_dir, generate_output_path
from pdfcli.utils.pdf_utils import parse_page_range, merge_pdfs, open_pdf_mupdf


# ─────────────────────────────────────────────
# 1. 多文件批量合并
# ─────────────────────────────────────────────
def cmd_merge(inputs, output, sort=None, custom_order=None):
    """多文件批量合并，支持按文件名/日期/大小/自定义排序"""
    try:
        if custom_order:
            order = [int(x) - 1 for x in custom_order.split(',')]
            inputs = [inputs[i] for i in order if i < len(inputs)]
        elif sort:
            if sort == 'name':
                inputs = sorted(inputs, key=lambda x: os.path.basename(x).lower())
            elif sort == 'date':
                inputs = sorted(inputs, key=lambda x: os.path.getmtime(x))
            elif sort == 'size':
                inputs = sorted(inputs, key=lambda x: os.path.getsize(x))

        result = fitz.open()
        for path in inputs:
            src = fitz.open(path)
            result.insert_pdf(src)
            click.echo(f"  已合并: {os.path.basename(path)} ({len(src)}页)")
            src.close()
        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        result.save(output)
        result.close()
        click.echo(f"合并完成，共 {len(fitz.open(output))} 页 -> {output}")
    except Exception as e:
        click.echo(f"合并失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 2. 按页码区间拆分
# ─────────────────────────────────────────────
def cmd_split_range(input_path, output_dir, page_range):
    """按页码区间拆分（如1-5,6-10）"""
    try:
        ensure_dir(output_dir)
        doc = fitz.open(input_path)
        total = len(doc)
        base_name = os.path.splitext(os.path.basename(input_path))[0]

        ranges = []
        for part in page_range.split(','):
            part = part.strip()
            if '-' in part:
                start, end = part.split('-', 1)
                # 1-based to 0-based
                s = int(start) - 1
                e = int(end)
                ranges.append((s, e))
            else:
                idx = int(part) - 1
                ranges.append((idx, idx + 1))

        for i, (start, end) in enumerate(ranges, 1):
            new_doc = fitz.open()
            new_doc.insert_pdf(doc, from_page=start, to_page=end - 1)
            out_path = os.path.join(output_dir, f"{base_name}_part{i}_p{start+1}-{end}.pdf")
            new_doc.save(out_path)
            new_doc.close()
            click.echo(f"  拆分: 第{start+1}-{end}页 -> {out_path}")

        doc.close()
        click.echo(f"区间拆分完成，共 {len(ranges)} 个文件")
    except Exception as e:
        click.echo(f"区间拆分失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 3. 单页独立导出
# ─────────────────────────────────────────────
def cmd_split_each(input_path, output_dir, page=None):
    """单页独立导出，可指定单页或导出全部"""
    try:
        ensure_dir(output_dir)
        doc = fitz.open(input_path)
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        total = len(doc)

        if page is not None:
            # 导出指定页（1-based）
            idx = page - 1
            if idx < 0 or idx >= total:
                click.echo(f"页码 {page} 超出范围(1-{total})", err=True)
                sys.exit(1)
            new_doc = fitz.open()
            new_doc.insert_pdf(doc, from_page=idx, to_page=idx)
            out_path = os.path.join(output_dir, f"{base_name}_p{page:04d}.pdf")
            new_doc.save(out_path)
            new_doc.close()
            click.echo(f"  导出: 第{page}页 -> {out_path}")
        else:
            # 导出全部
            for i in range(total):
                new_doc = fitz.open()
                new_doc.insert_pdf(doc, from_page=i, to_page=i)
                out_path = os.path.join(output_dir, f"{base_name}_p{i+1:04d}.pdf")
                new_doc.save(out_path)
                new_doc.close()
            click.echo(f"  已导出 {total} 个单页文件")

        doc.close()
        click.echo("单页导出完成")
    except Exception as e:
        click.echo(f"单页导出失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 4. 每N页自动拆分
# ─────────────────────────────────────────────
def cmd_split_every(input_path, output_dir, every):
    """每N页自动拆分"""
    try:
        ensure_dir(output_dir)
        doc = fitz.open(input_path)
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        total = len(doc)

        part_num = 1
        for start in range(0, total, every):
            end = min(start + every - 1, total - 1)
            new_doc = fitz.open()
            new_doc.insert_pdf(doc, from_page=start, to_page=end)
            out_path = os.path.join(
                output_dir,
                f"{base_name}_part{part_num:03d}_p{start+1}-{end+1}.pdf"
            )
            new_doc.save(out_path)
            new_doc.close()
            click.echo(f"  拆分: 第{start+1}-{end+1}页 -> {os.path.basename(out_path)}")
            part_num += 1

        doc.close()
        click.echo(f"每{every}页拆分完成，共 {part_num - 1} 个文件")
    except Exception as e:
        click.echo(f"拆分失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 5. 奇数页/偶数页分离导出
# ─────────────────────────────────────────────
def cmd_split_odd_even(input_path, output_dir, part='odd'):
    """奇数页/偶数页分离导出"""
    try:
        ensure_dir(output_dir)
        doc = fitz.open(input_path)
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        total = len(doc)

        if part == 'odd':
            indices = list(range(0, total, 2))  # 0,2,4... → 第1,3,5页
            label = 'odd'
        else:
            indices = list(range(1, total, 2))  # 1,3,5... → 第2,4,6页
            label = 'even'

        new_doc = fitz.open()
        for idx in indices:
            new_doc.insert_pdf(doc, from_page=idx, to_page=idx)

        out_path = os.path.join(output_dir, f"{base_name}_{label}.pdf")
        new_doc.save(out_path)
        new_doc.close()
        doc.close()
        click.echo(f"已导出 {len(indices)} 个{label}页 -> {out_path}")
    except Exception as e:
        click.echo(f"奇偶页分离失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 6. 提取指定页面集合
# ─────────────────────────────────────────────
def cmd_extract_pages(input_path, output, pages):
    """提取指定页面集合，pages为页码字符串如 '1,3,5-8'"""
    try:
        doc = fitz.open(input_path)
        total = len(doc)
        indices = parse_page_range(pages, total)

        new_doc = fitz.open()
        for idx in indices:
            new_doc.insert_pdf(doc, from_page=idx, to_page=idx)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo(f"已提取 {len(indices)} 页 -> {output}")
    except Exception as e:
        click.echo(f"提取页面失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 7. 删除指定页码
# ─────────────────────────────────────────────
def cmd_delete_pages(input_path, output, pages):
    """删除指定页码，pages为页码字符串如 '2,4,6-10'"""
    try:
        doc = fitz.open(input_path)
        total = len(doc)
        del_indices = set(parse_page_range(pages, total))
        keep_indices = [i for i in range(total) if i not in del_indices]

        new_doc = fitz.open()
        for idx in keep_indices:
            new_doc.insert_pdf(doc, from_page=idx, to_page=idx)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo(f"已删除 {len(del_indices)} 页，保留 {len(keep_indices)} 页 -> {output}")
    except Exception as e:
        click.echo(f"删除页面失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 8. 页面复制插入
# ─────────────────────────────────────────────
def cmd_copy_pages(input_path, output, pages, insert_at):
    """将指定页面复制并插入到指定位置"""
    try:
        doc = fitz.open(input_path)
        total = len(doc)
        copy_indices = parse_page_range(pages, total)
        # insert_at为1-based，转0-based插入位置
        insert_pos = insert_at - 1

        new_doc = fitz.open()
        # 插入位置之前的内容
        for i in range(insert_pos):
            if i < total:
                new_doc.insert_pdf(doc, from_page=i, to_page=i)
        # 插入复制的页面
        for idx in copy_indices:
            new_doc.insert_pdf(doc, from_page=idx, to_page=idx)
        # 插入位置之后的内容
        for i in range(insert_pos, total):
            new_doc.insert_pdf(doc, from_page=i, to_page=i)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo(f"已复制 {len(copy_indices)} 页到位置 {insert_at} -> {output}")
    except Exception as e:
        click.echo(f"页面复制插入失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 9. 页面移动
# ─────────────────────────────────────────────
def cmd_move_pages(input_path, output, from_page, to_page):
    """将页面从from_page位置移动到to_page位置"""
    try:
        doc = fitz.open(input_path)
        total = len(doc)
        # 1-based to 0-based
        src = from_page - 1
        dst = to_page - 1

        if src < 0 or src >= total:
            click.echo(f"源页码 {from_page} 超出范围(1-{total})", err=True)
            sys.exit(1)

        page_order = list(range(total))
        page_order.pop(src)
        page_order.insert(dst, src)

        new_doc = fitz.open()
        for idx in page_order:
            new_doc.insert_pdf(doc, from_page=idx, to_page=idx)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo(f"已将第{from_page}页移动到第{to_page}页位置 -> {output}")
    except Exception as e:
        click.echo(f"页面移动失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 10. 页面交换
# ─────────────────────────────────────────────
def cmd_swap_pages(input_path, output, page_a, page_b):
    """交换两个页面的位置"""
    try:
        doc = fitz.open(input_path)
        total = len(doc)
        # 1-based to 0-based
        a = page_a - 1
        b = page_b - 1

        if a < 0 or a >= total or b < 0 or b >= total:
            click.echo(f"页码超出范围(1-{total})", err=True)
            sys.exit(1)

        page_order = list(range(total))
        page_order[a], page_order[b] = page_order[b], page_order[a]

        new_doc = fitz.open()
        for idx in page_order:
            new_doc.insert_pdf(doc, from_page=idx, to_page=idx)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo(f"已交换第{page_a}页和第{page_b}页 -> {output}")
    except Exception as e:
        click.echo(f"页面交换失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 11. 插入空白页
# ─────────────────────────────────────────────
def cmd_insert_blank(input_path, output, position, width=None, height=None, orientation=None):
    """在指定位置插入空白页"""
    try:
        doc = fitz.open(input_path)
        total = len(doc)
        # 1-based position, 0-based index
        insert_idx = position - 1

        # 确定尺寸：默认使用第一页尺寸
        if width and height:
            w = parse_length(str(width))
            h = parse_length(str(height))
        elif total > 0:
            # 使用插入位置前一页的尺寸，若在开头则用第一页
            ref_idx = max(0, insert_idx - 1) if insert_idx > 0 else 0
            rect = doc[ref_idx].rect
            w, h = rect.width, rect.height
        else:
            w, h = 595.276, 841.89  # A4

        if orientation == 'landscape' or orientation == 'l':
            w, h = max(w, h), min(w, h)
        elif orientation == 'portrait' or orientation == 'p':
            w, h = min(w, h), max(w, h)

        new_doc = fitz.open()
        for i in range(total):
            if i == insert_idx:
                new_doc.new_page(width=w, height=h)
                click.echo(f"  在位置 {position} 插入空白页({w:.0f}x{h:.0f})")
            new_doc.insert_pdf(doc, from_page=i, to_page=i)
        # 如果插入位置在末尾
        if insert_idx >= total:
            new_doc.new_page(width=w, height=h)
            click.echo(f"  在末尾插入空白页({w:.0f}x{h:.0f})")

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo(f"插入空白页完成 -> {output}")
    except Exception as e:
        click.echo(f"插入空白页失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 12. 插入外部PDF
# ─────────────────────────────────────────────
def cmd_insert_pdf(input_path, insert_path, output, position, pages=None):
    """在指定位置插入外部PDF的页面"""
    try:
        doc = fitz.open(input_path)
        insert_doc = fitz.open(insert_path)
        total = len(doc)
        insert_idx = position - 1

        insert_indices = list(range(len(insert_doc)))
        if pages:
            insert_indices = parse_page_range(pages, len(insert_doc))

        new_doc = fitz.open()
        for i in range(total):
            if i == insert_idx:
                for idx in insert_indices:
                    new_doc.insert_pdf(insert_doc, from_page=idx, to_page=idx)
                click.echo(f"  在位置 {position} 插入 {len(insert_indices)} 页")
            new_doc.insert_pdf(doc, from_page=i, to_page=i)
        if insert_idx >= total:
            for idx in insert_indices:
                new_doc.insert_pdf(insert_doc, from_page=idx, to_page=idx)
            click.echo(f"  在末尾插入 {len(insert_indices)} 页")

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        insert_doc.close()
        click.echo(f"插入外部PDF完成 -> {output}")
    except Exception as e:
        click.echo(f"插入外部PDF失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 13. 追加PDF到末尾
# ─────────────────────────────────────────────
def cmd_append(input_path, append_path, output):
    """将PDF追加到末尾"""
    try:
        doc = fitz.open(input_path)
        append_doc = fitz.open(append_path)
        doc.insert_pdf(append_doc)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        doc.save(output)
        click.echo(f"已追加 {len(append_doc)} 页到末尾 -> {output}")
        doc.close()
        append_doc.close()
    except Exception as e:
        click.echo(f"追加失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 14. 前置PDF到开头
# ─────────────────────────────────────────────
def cmd_prepend(input_path, prepend_path, output):
    """将PDF前置到开头"""
    try:
        doc = fitz.open(input_path)
        prepend_doc = fitz.open(prepend_path)

        new_doc = fitz.open()
        new_doc.insert_pdf(prepend_doc)
        new_doc.insert_pdf(doc)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        click.echo(f"已前置 {len(prepend_doc)} 页到开头 -> {output}")
        new_doc.close()
        doc.close()
        prepend_doc.close()
    except Exception as e:
        click.echo(f"前置失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 15. 页面批量复制N份
# ─────────────────────────────────────────────
def cmd_replicate_pages(input_path, output, times):
    """将每页重复N次（如第1页出现times次，再第2页出现times次...）"""
    try:
        doc = fitz.open(input_path)
        total = len(doc)

        new_doc = fitz.open()
        for i in range(total):
            for _ in range(times):
                new_doc.insert_pdf(doc, from_page=i, to_page=i)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo(f"已将 {total} 页各复制 {times} 次，共 {total * times} 页 -> {output}")
    except Exception as e:
        click.echo(f"页面复制失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 16. 清空页面保留元数据
# ─────────────────────────────────────────────
def cmd_clear_pages(input_path, output):
    """清空所有页面内容，保留元数据"""
    try:
        pdf = pikepdf.open(input_path)
        meta = pdf.docinfo.copy()

        # 删除所有页面
        del pdf.pages[:]

        # 添加一页空白A4
        blank_page = pikepdf.Page(pdf.make_indirect(
            pikepdf.Dictionary({
                '/Type': '/Page',
                '/MediaBox': [0, 0, 595.276, 841.89],
                '/Contents': pikepdf.Stream(pdf, b''),
                '/Resources': pikepdf.Dictionary(),
            })
        ))
        pdf.pages.append(blank_page)

        # 恢复元数据
        for key, val in meta.items():
            pdf.docinfo[key] = val

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        pdf.save(output)
        pdf.close()
        click.echo(f"已清空页面，保留元数据 -> {output}")
    except Exception as e:
        click.echo(f"清空页面失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 17. 交错合并
# ─────────────────────────────────────────────
def cmd_interleave(inputs, output):
    """交错合并多个PDF（A1,B1,A2,B2,...）"""
    try:
        docs = [fitz.open(p) for p in inputs]
        max_pages = max(len(d) for d in docs)

        new_doc = fitz.open()
        for page_idx in range(max_pages):
            for doc in docs:
                if page_idx < len(doc):
                    new_doc.insert_pdf(doc, from_page=page_idx, to_page=page_idx)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        for d in docs:
            d.close()
        click.echo(f"交错合并完成，共 {sum(len(d) for d in [fitz.open(p) for p in inputs])} 页 -> {output}")
    except Exception as e:
        click.echo(f"交错合并失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 18. 分割为分卷
# ─────────────────────────────────────────────
def cmd_split_volumes(input_path, output_dir, pages_per_vol, prefix=None):
    """将PDF按每卷固定页数分割"""
    try:
        ensure_dir(output_dir)
        doc = fitz.open(input_path)
        total = len(doc)
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        if not prefix:
            prefix = base_name

        vol = 1
        for start in range(0, total, pages_per_vol):
            end = min(start + pages_per_vol - 1, total - 1)
            new_doc = fitz.open()
            new_doc.insert_pdf(doc, from_page=start, to_page=end)
            out_path = os.path.join(output_dir, f"{prefix}_vol{vol:02d}.pdf")
            new_doc.save(out_path)
            new_doc.close()
            click.echo(f"  分卷{vol}: 第{start+1}-{end+1}页 -> {os.path.basename(out_path)}")
            vol += 1

        doc.close()
        click.echo(f"分卷完成，共 {vol - 1} 卷")
    except Exception as e:
        click.echo(f"分卷失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 19. 提取附件
# ─────────────────────────────────────────────
def cmd_extract_attachments(input_path, output_dir):
    """提取PDF中的所有附件"""
    try:
        ensure_dir(output_dir)
        pdf = pikepdf.open(input_path)
        count = 0

        # 检查嵌入文件（Names -> EmbeddedFiles）
        names_dict = pdf.Root.get('/Names', {})
        if isinstance(names_dict, pikepdf.Dictionary):
            ef_dict = names_dict.get('/EmbeddedFiles', {})
            if isinstance(ef_dict, pikepdf.Dictionary):
                name_list = ef_dict.get('/Names', [])
                i = 0
                while i < len(name_list) - 1:
                    fname = str(name_list[i])
                    file_spec = name_list[i + 1]
                    if isinstance(file_spec, pikepdf.Dictionary):
                        ef = file_spec.get('/EF', {})
                        if '/F' in ef:
                            stream = ef['/F']
                            data = bytes(stream.read_raw_bytes())
                            out_path = os.path.join(output_dir, fname)
                            with open(out_path, 'wb') as f:
                                f.write(data)
                            click.echo(f"  提取附件: {fname} ({len(data)} bytes)")
                            count += 1
                    i += 2

        pdf.close()
        if count == 0:
            click.echo("未找到附件")
        else:
            click.echo(f"共提取 {count} 个附件到 {output_dir}")
    except Exception as e:
        click.echo(f"提取附件失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 20. 移除所有附件
# ─────────────────────────────────────────────
def cmd_remove_attachments(input_path, output):
    """移除PDF中的所有附件"""
    try:
        pdf = pikepdf.open(input_path)

        names_dict = pdf.Root.get('/Names', {})
        if isinstance(names_dict, pikepdf.Dictionary) and '/EmbeddedFiles' in names_dict:
            del names_dict['/EmbeddedFiles']
            click.echo("  已移除嵌入文件列表")

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        pdf.save(output)
        pdf.close()
        click.echo(f"已移除所有附件 -> {output}")
    except Exception as e:
        click.echo(f"移除附件失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 21. 批量导入附件
# ─────────────────────────────────────────────
def cmd_add_attachments(input_path, attach_files, output):
    """批量导入文件作为PDF附件"""
    try:
        pdf = pikepdf.open(input_path)

        if '/Names' not in pdf.Root:
            pdf.Root['/Names'] = pikepdf.Dictionary()
        names = pdf.Root['/Names']

        if '/EmbeddedFiles' not in names:
            names['/EmbeddedFiles'] = pikepdf.Dictionary({
                '/Names': pikepdf.Array([])
            })
        ef_root = names['/EmbeddedFiles']
        name_list = ef_root['/Names']

        for fpath in attach_files:
            fname = os.path.basename(fpath)
            with open(fpath, 'rb') as f:
                data = f.read()

            ef_stream = pikepdf.Stream(pdf, data)
            file_spec = pikepdf.Dictionary({
                '/Type': '/Filespec',
                '/F': fname,
                '/EF': pikepdf.Dictionary({'/F': pdf.make_indirect(ef_stream)}),
            })
            name_list.append(fname)
            name_list.append(pdf.make_indirect(file_spec))
            click.echo(f"  已添加附件: {fname} ({len(data)} bytes)")

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        pdf.save(output)
        pdf.close()
        click.echo(f"已添加 {len(attach_files)} 个附件 -> {output}")
    except Exception as e:
        click.echo(f"添加附件失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 22. 复制页面到新PDF
# ─────────────────────────────────────────────
def cmd_copy_to_new(input_path, output, pages):
    """复制指定页面到一个新的PDF文件"""
    try:
        doc = fitz.open(input_path)
        total = len(doc)
        indices = parse_page_range(pages, total)

        new_doc = fitz.open()
        for idx in indices:
            new_doc.insert_pdf(doc, from_page=idx, to_page=idx)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo(f"已复制 {len(indices)} 页到新文件 -> {output}")
    except Exception as e:
        click.echo(f"复制到新文件失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 23. 页面反向排序
# ─────────────────────────────────────────────
def cmd_reverse(input_path, output):
    """将PDF页面反向排序"""
    try:
        doc = fitz.open(input_path)
        total = len(doc)

        new_doc = fitz.open()
        for i in range(total - 1, -1, -1):
            new_doc.insert_pdf(doc, from_page=i, to_page=i)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo(f"已反向排序 {total} 页 -> {output}")
    except Exception as e:
        click.echo(f"反向排序失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 24. 按书签拆分
# ─────────────────────────────────────────────
def cmd_split_by_bookmark(input_path, output_dir):
    """按书签（大纲/目录）拆分PDF"""
    try:
        ensure_dir(output_dir)
        doc = fitz.open(input_path)
        total = len(doc)
        base_name = os.path.splitext(os.path.basename(input_path))[0]

        toc = doc.get_toc()
        if not toc:
            click.echo("PDF没有书签信息", err=True)
            doc.close()
            sys.exit(1)

        # toc格式: [[level, title, page], ...]
        splits = []
        for i, item in enumerate(toc):
            level, title, page = item[0], item[1], item[2]
            if level == 1:  # 只按一级书签拆分
                # 清理文件名中的非法字符
                safe_title = re.sub(r'[<>:"/\\|?*]', '_', title).strip()
                splits.append((page - 1, safe_title))  # 转0-based

        # 确定每个书签的结束页
        for i in range(len(splits)):
            start = splits[i][0]
            end = splits[i + 1][0] if i + 1 < len(splits) else total
            title = splits[i][1]

            new_doc = fitz.open()
            new_doc.insert_pdf(doc, from_page=start, to_page=end - 1)
            out_path = os.path.join(output_dir, f"{base_name}_{i+1:03d}_{title}.pdf")
            new_doc.save(out_path)
            new_doc.close()
            click.echo(f"  书签[{title}]: 第{start+1}-{end}页 -> {os.path.basename(out_path)}")

        doc.close()
        click.echo(f"按书签拆分完成，共 {len(splits)} 个文件")
    except Exception as e:
        click.echo(f"按书签拆分失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 25. 按章节拆分
# ─────────────────────────────────────────────
def cmd_split_chapters(input_path, output_dir):
    """按章节拆分（基于目录层级自动识别）"""
    try:
        ensure_dir(output_dir)
        doc = fitz.open(input_path)
        total = len(doc)
        base_name = os.path.splitext(os.path.basename(input_path))[0]

        toc = doc.get_toc()
        if not toc:
            click.echo("PDF没有目录信息，尝试按页面均分拆分", err=True)
            # 无目录时按每10页拆分
            part = 1
            for start in range(0, total, 10):
                end = min(start + 10, total)
                new_doc = fitz.open()
                new_doc.insert_pdf(doc, from_page=start, to_page=end - 1)
                out_path = os.path.join(output_dir, f"{base_name}_chapter{part:02d}.pdf")
                new_doc.save(out_path)
                new_doc.close()
                part += 1
            doc.close()
            return

        # 提取所有一级标题作为章节
        chapters = []
        for item in toc:
            level, title, page = item[0], item[1], item[2]
            if level == 1:
                safe_title = re.sub(r'[<>:"/\\|?*]', '_', title).strip()
                chapters.append((page - 1, safe_title))

        for i in range(len(chapters)):
            start = chapters[i][0]
            end = chapters[i + 1][0] if i + 1 < len(chapters) else total
            title = chapters[i][1]

            new_doc = fitz.open()
            new_doc.insert_pdf(doc, from_page=start, to_page=end - 1)
            out_path = os.path.join(output_dir, f"{base_name}_ch{i+1:02d}_{title}.pdf")
            new_doc.save(out_path)
            new_doc.close()
            click.echo(f"  章节{i+1}[{title}]: 第{start+1}-{end}页")

        doc.close()
        click.echo(f"按章节拆分完成，共 {len(chapters)} 个文件")
    except Exception as e:
        click.echo(f"按章节拆分失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 26. 合并统一尺寸
# ─────────────────────────────────────────────
def cmd_merge_unify_size(inputs, output, size='A4'):
    """合并多个PDF并统一页面尺寸"""
    try:
        # 预定义尺寸（宽,高 单位pt）
        sizes = {
            'A4': (595.276, 841.89),
            'A3': (841.89, 1190.55),
            'A5': (419.528, 595.276),
            'Letter': (612, 792),
            'Legal': (612, 1008),
            'B5': (498.898, 708.661),
        }
        target_w, target_h = sizes.get(size.upper(), sizes['A4'])

        result = fitz.open()
        for path in inputs:
            src = fitz.open(path)
            for page in src:
                # 创建目标尺寸的新页面
                new_page = result.new_page(width=target_w, height=target_h)
                # 缩放并居中放置原页面内容
                src_rect = page.rect
                # 计算缩放比例
                scale = min(target_w / src_rect.width, target_h / src_rect.height)
                new_w = src_rect.width * scale
                new_h = src_rect.height * scale
                x_off = (target_w - new_w) / 2
                y_off = (target_h - new_h) / 2
                new_page.show_pdf_page(
                    fitz.Rect(x_off, y_off, x_off + new_w, y_off + new_h),
                    src,
                    page.number,
                )
            click.echo(f"  已处理: {os.path.basename(path)} ({len(src)}页)")
            src.close()

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        result.save(output)
        result.close()
        click.echo(f"合并统一尺寸({size})完成 -> {output}")
    except Exception as e:
        click.echo(f"合并统一尺寸失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 27. 合并统一旋转
# ─────────────────────────────────────────────
def cmd_merge_unify_rotation(inputs, output, rotation=0):
    """合并多个PDF并统一页面旋转角度"""
    try:
        rotation = int(rotation)
        result = fitz.open()
        for path in inputs:
            src = fitz.open(path)
            for page in src:
                new_page = result.new_page(width=page.rect.width, height=page.rect.height)
                new_page.show_pdf_page(new_page.rect, src, page.number)
                new_page.set_rotation(rotation)
            click.echo(f"  已处理: {os.path.basename(path)} ({len(src)}页)")
            src.close()

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        result.save(output)
        result.close()
        click.echo(f"合并统一旋转({rotation}度)完成 -> {output}")
    except Exception as e:
        click.echo(f"合并统一旋转失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 28. 合并去除空白页
# ─────────────────────────────────────────────
def cmd_merge_remove_blank(inputs, output):
    """合并多个PDF并自动去除空白页"""
    try:
        result = fitz.open()
        total_blank = 0

        for path in inputs:
            src = fitz.open(path)
            for page in src:
                # 判断是否为空白页：检查文本内容和图像
                text = page.get_text().strip()
                images = page.get_images()
                # 如果没有文本也没有图像，视为空白页
                if not text and not images:
                    total_blank += 1
                    click.echo(f"  跳过空白页: {os.path.basename(path)} 第{page.number+1}页")
                    continue
                new_page = result.new_page(width=page.rect.width, height=page.rect.height)
                new_page.show_pdf_page(new_page.rect, src, page.number)
            click.echo(f"  已处理: {os.path.basename(path)} ({len(src)}页)")
            src.close()

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        result.save(output)
        result.close()
        click.echo(f"合并完成，去除 {total_blank} 个空白页 -> {output}")
    except Exception as e:
        click.echo(f"合并去除空白页失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 29. 拆分后自动重命名
# ─────────────────────────────────────────────
def cmd_split_rename(input_path, output_dir, template='{name}_p{page:04d}'):
    """拆分为单页并按模板自动重命名"""
    try:
        ensure_dir(output_dir)
        doc = fitz.open(input_path)
        total = len(doc)
        base_name = os.path.splitext(os.path.basename(input_path))[0]

        for i in range(total):
            new_doc = fitz.open()
            new_doc.insert_pdf(doc, from_page=i, to_page=i)
            # 解析模板
            fname = template.replace('{name}', base_name)
            fname = fname.replace('{page}', str(i + 1))
            fname = fname.replace('{page:04d}', f"{i+1:04d}")
            fname = fname.replace('{page:03d}', f"{i+1:03d}")
            fname = fname.replace('{page:02d}', f"{i+1:02d}")
            fname = fname.replace('{total}', str(total))
            fname = fname.replace('{date}', datetime.date.today().strftime('%Y%m%d'))
            fname = fname.replace('{time}', datetime.datetime.now().strftime('%H%M%S'))
            # 确保有.pdf扩展名
            if not fname.endswith('.pdf'):
                fname += '.pdf'
            out_path = os.path.join(output_dir, fname)
            new_doc.save(out_path)
            new_doc.close()

        doc.close()
        click.echo(f"拆分重命名完成，共 {total} 个文件 -> {output_dir}")
    except Exception as e:
        click.echo(f"拆分重命名失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 30. 跨PDF批量抽取
# ─────────────────────────────────────────────
def cmd_cross_extract(inputs, output, pages):
    """从多个PDF中按指定页码批量抽取页面合并到一个文件"""
    try:
        # pages格式: "1,3,5-8" 对每个输入PDF都应用相同的页码
        new_doc = fitz.open()

        for path in inputs:
            src = fitz.open(path)
            total = len(src)
            indices = parse_page_range(pages, total)
            for idx in indices:
                new_doc.insert_pdf(src, from_page=idx, to_page=idx)
            click.echo(f"  从 {os.path.basename(path)} 抽取 {len(indices)} 页")
            src.close()

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        click.echo(f"跨PDF抽取完成 -> {output}")
    except Exception as e:
        click.echo(f"跨PDF抽取失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 31. 插入分页分隔页
# ─────────────────────────────────────────────
def cmd_insert_separator(input_path, output, after):
    """在指定页码之后插入空白分隔页"""
    try:
        doc = fitz.open(input_path)
        total = len(doc)
        # after为页码列表（1-based），转为0-based索引集合
        if isinstance(after, str):
            after_indices = set(parse_page_range(after, total))
        else:
            after_indices = set(int(p) - 1 for p in after if 1 <= int(p) <= total)

        new_doc = fitz.open()
        for i in range(total):
            new_doc.insert_pdf(doc, from_page=i, to_page=i)
            if i in after_indices:
                # 插入空白分隔页，使用当前页尺寸
                w = doc[i].rect.width
                h = doc[i].rect.height
                sep = new_doc.new_page(width=w, height=h)
                # 添加一条居中虚线作为分隔标识
                mid_y = h / 2
                shape = sep.new_shape()
                shape.draw_line(fitz.Point(50, mid_y), fitz.Point(w - 50, mid_y))
                shape.finish(color=(0.7, 0.7, 0.7), width=0.5, dashes="[3 3] re")
                shape.commit()

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo(f"已在指定位置插入分隔页 -> {output}")
    except Exception as e:
        click.echo(f"插入分隔页失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 32. 批量清理空页
# ─────────────────────────────────────────────
def cmd_clean_blank(input_path, output):
    """批量清理PDF中的空白页（无文本且无图像的页面）"""
    try:
        doc = fitz.open(input_path)
        total = len(doc)
        keep_indices = []
        blank_count = 0

        for i in range(total):
            page = doc[i]
            text = page.get_text().strip()
            images = page.get_images()
            annots = list(page.annots()) if page.annots() else []
            links = page.get_links()

            # 空白判断：无文本、无图像、无注释、无链接
            if not text and not images and not annots and not links:
                blank_count += 1
                click.echo(f"  发现空白页: 第{i+1}页")
            else:
                keep_indices.append(i)

        if blank_count == 0:
            click.echo("未发现空白页")
            doc.close()
            return

        new_doc = fitz.open()
        for idx in keep_indices:
            new_doc.insert_pdf(doc, from_page=idx, to_page=idx)

        ensure_dir(os.path.dirname(os.path.abspath(output)) or '.')
        new_doc.save(output)
        new_doc.close()
        doc.close()
        click.echo(f"已清理 {blank_count} 个空白页，保留 {len(keep_indices)} 页 -> {output}")
    except Exception as e:
        click.echo(f"清理空白页失败: {e}", err=True)
        sys.exit(1)
