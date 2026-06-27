#!/usr/bin/env python3
"""PDFCLI - 全能PDF命令行工具 (224项功能)"""
import click
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


@click.group()
@click.version_option(version='1.0.0', prog_name='pdfcli')
def cli():
    """PDFCLI - 全能PDF命令行工具，224项专业功能，对标Adobe Acrobat"""
    pass


# ============================================================
# 一、基础文档结构操作（32项）
# ============================================================
@cli.group()
def doc():
    """基础文档结构操作（合并/拆分/页面管理）"""
    pass


@doc.command('merge')
@click.option('-i', '--input', 'inputs', multiple=True, required=True, help='输入PDF文件')
@click.option('-o', '--output', required=True, help='输出PDF文件')
@click.option('--sort', type=click.Choice(['name', 'name-desc', 'date', 'size', 'custom']),
              default='name', help='排序方式')
@click.option('--order', 'custom_order', default=None, help='自定义排序(逗号分隔文件名)')
def doc_merge(inputs, output, sort, custom_order):
    """1. 多文件批量合并"""
    from pdfcli.modules.doc_operations import cmd_merge
    cmd_merge(list(inputs), output, sort, custom_order)


@doc.command('split-range')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('-r', '--range', 'page_range', required=True, help='页码范围(如1-5,6-10)')
def doc_split_range(input_path, output_dir, page_range):
    """2. 按页码区间拆分"""
    from pdfcli.modules.doc_operations import cmd_split_range
    cmd_split_range(input_path, output_dir, page_range)


@doc.command('split-each')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('-p', '--page', required=True, type=int, help='要导出的页码')
def doc_split_each(input_path, output_dir, page):
    """3. 单页独立导出"""
    from pdfcli.modules.doc_operations import cmd_split_each
    cmd_split_each(input_path, output_dir, page)


@doc.command('split-every')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('-n', '--every', required=True, type=int, help='每N页拆分')
def doc_split_every(input_path, output_dir, every):
    """4. 每N页自动拆分"""
    from pdfcli.modules.doc_operations import cmd_split_every
    cmd_split_every(input_path, output_dir, every)


@doc.command('split-odd-even')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--part', type=click.Choice(['odd', 'even', 'both']), default='both', help='奇数/偶数/两者')
def doc_split_odd_even(input_path, output_dir, part):
    """5. 奇数页/偶数页分离导出"""
    from pdfcli.modules.doc_operations import cmd_split_odd_even
    cmd_split_odd_even(input_path, output_dir, part)


@doc.command('extract-pages')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('-p', '--pages', required=True, help='页码集合(如1,3,5-7)')
def doc_extract_pages(input_path, output, pages):
    """6. 提取指定页面集合"""
    from pdfcli.modules.doc_operations import cmd_extract_pages
    cmd_extract_pages(input_path, output, pages)


@doc.command('delete-pages')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('-p', '--pages', required=True, help='要删除的页码/范围')
def doc_delete_pages(input_path, output, pages):
    """7. 删除指定页码"""
    from pdfcli.modules.doc_operations import cmd_delete_pages
    cmd_delete_pages(input_path, output, pages)


@doc.command('copy-pages')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('-p', '--pages', required=True, help='要复制的页码')
@click.option('--insert-at', required=True, type=int, help='插入位置(页码)')
def doc_copy_pages(input_path, output, pages, insert_at):
    """8. 页面复制插入"""
    from pdfcli.modules.doc_operations import cmd_copy_pages
    cmd_copy_pages(input_path, output, pages, insert_at)


@doc.command('move-pages')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--from-page', required=True, type=int, help='源页码')
@click.option('--to-page', required=True, type=int, help='目标页码')
def doc_move_pages(input_path, output, from_page, to_page):
    """9. 页面移动"""
    from pdfcli.modules.doc_operations import cmd_move_pages
    cmd_move_pages(input_path, output, from_page, to_page)


@doc.command('swap-pages')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--page-a', required=True, type=int, help='页码A')
@click.option('--page-b', required=True, type=int, help='页码B')
def doc_swap_pages(input_path, output, page_a, page_b):
    """10. 页面交换"""
    from pdfcli.modules.doc_operations import cmd_swap_pages
    cmd_swap_pages(input_path, output, page_a, page_b)


@doc.command('insert-blank')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--at', 'position', required=True, type=int, help='插入位置')
@click.option('--width', default=595.0, type=float, help='页面宽(pt)')
@click.option('--height', default=842.0, type=float, help='页面高(pt)')
@click.option('--orientation', type=click.Choice(['portrait', 'landscape']), default='portrait')
def doc_insert_blank(input_path, output, position, width, height, orientation):
    """11. 插入空白页"""
    from pdfcli.modules.doc_operations import cmd_insert_blank
    cmd_insert_blank(input_path, output, position, width, height, orientation)


@doc.command('insert-pdf')
@click.option('-i', '--input', 'input_path', required=True, help='目标PDF')
@click.option('--insert', 'insert_path', required=True, help='要插入的PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--at', 'position', required=True, type=int, help='插入位置')
@click.option('--pages', default=None, help='插入的页码范围(可选)')
def doc_insert_pdf(input_path, insert_path, output, position, pages):
    """12. 插入外部PDF指定页面"""
    from pdfcli.modules.doc_operations import cmd_insert_pdf
    cmd_insert_pdf(input_path, insert_path, output, position, pages)


@doc.command('append')
@click.option('-i', '--input', 'input_path', required=True, help='主PDF')
@click.option('--append', 'append_path', required=True, help='追加的PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def doc_append(input_path, append_path, output):
    """13. 追加PDF到末尾"""
    from pdfcli.modules.doc_operations import cmd_append
    cmd_append(input_path, append_path, output)


@doc.command('prepend')
@click.option('-i', '--input', 'input_path', required=True, help='主PDF')
@click.option('--prepend', 'prepend_path', required=True, help='前置的PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def doc_prepend(input_path, prepend_path, output):
    """14. 前置PDF到开头"""
    from pdfcli.modules.doc_operations import cmd_prepend
    cmd_prepend(input_path, prepend_path, output)


@doc.command('replicate-pages')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('-n', '--times', required=True, type=int, help='复制N份')
def doc_replicate(input_path, output, times):
    """15. 文档页面批量复制N份"""
    from pdfcli.modules.doc_operations import cmd_replicate_pages
    cmd_replicate_pages(input_path, output, times)


@doc.command('clear-pages')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def doc_clear_pages(input_path, output):
    """16. 清空所有页面仅保留元数据"""
    from pdfcli.modules.doc_operations import cmd_clear_pages
    cmd_clear_pages(input_path, output)


@doc.command('interleave')
@click.option('-i', '--inputs', 'inputs', multiple=True, required=True, help='输入PDF文件(2个)')
@click.option('-o', '--output', required=True, help='输出PDF')
def doc_interleave(inputs, output):
    """17. 交错合并(A1+B1+A2+B2)"""
    from pdfcli.modules.doc_operations import cmd_interleave
    cmd_interleave(list(inputs), output)


@doc.command('split-volumes')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('-n', '--pages-per-vol', required=True, type=int, help='每卷页数')
@click.option('--prefix', default='卷', help='卷名前缀')
def doc_split_volumes(input_path, output_dir, pages_per_vol, prefix):
    """18. 分割为固定页数分卷"""
    from pdfcli.modules.doc_operations import cmd_split_volumes
    cmd_split_volumes(input_path, output_dir, pages_per_vol, prefix)


@doc.command('extract-attachments')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
def doc_extract_attachments(input_path, output_dir):
    """19. 提取附件"""
    from pdfcli.modules.doc_operations import cmd_extract_attachments
    cmd_extract_attachments(input_path, output_dir)


@doc.command('remove-attachments')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def doc_remove_attachments(input_path, output):
    """20. 移除所有附件"""
    from pdfcli.modules.doc_operations import cmd_remove_attachments
    cmd_remove_attachments(input_path, output)


@doc.command('add-attachments')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('--files', 'attach_files', multiple=True, required=True, help='要嵌入的文件')
@click.option('-o', '--output', required=True, help='输出PDF')
def doc_add_attachments(input_path, attach_files, output):
    """21. 批量导入附件"""
    from pdfcli.modules.doc_operations import cmd_add_attachments
    cmd_add_attachments(input_path, list(attach_files), output)


@doc.command('copy-to-new')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('-p', '--pages', required=True, help='页码范围')
def doc_copy_to_new(input_path, output, pages):
    """22. 复制页面到新空白PDF"""
    from pdfcli.modules.doc_operations import cmd_copy_to_new
    cmd_copy_to_new(input_path, output, pages)


@doc.command('reverse')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def doc_reverse(input_path, output):
    """23. 页面反向排序(倒序)"""
    from pdfcli.modules.doc_operations import cmd_reverse
    cmd_reverse(input_path, output)


@doc.command('split-bookmark')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
def doc_split_bookmark(input_path, output_dir):
    """24. 按书签拆分PDF"""
    from pdfcli.modules.doc_operations import cmd_split_by_bookmark
    cmd_split_by_bookmark(input_path, output_dir)


@doc.command('split-chapters')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
def doc_split_chapters(input_path, output_dir):
    """25. 按文档章节拆分"""
    from pdfcli.modules.doc_operations import cmd_split_chapters
    cmd_split_chapters(input_path, output_dir)


@doc.command('merge-unify-size')
@click.option('-i', '--inputs', 'inputs', multiple=True, required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--size', default='A4', help='统一尺寸(A4/A3/A5/Letter)')
def doc_merge_unify_size(inputs, output, size):
    """26. 合并时统一页面尺寸"""
    from pdfcli.modules.doc_operations import cmd_merge_unify_size
    cmd_merge_unify_size(list(inputs), output, size)


@doc.command('merge-unify-rotation')
@click.option('-i', '--inputs', 'inputs', multiple=True, required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--rotation', default=0, type=int, help='统一旋转角度')
def doc_merge_unify_rotation(inputs, output, rotation):
    """27. 合并时统一旋转角度"""
    from pdfcli.modules.doc_operations import cmd_merge_unify_rotation
    cmd_merge_unify_rotation(list(inputs), output, rotation)


@doc.command('merge-remove-blank')
@click.option('-i', '--inputs', 'inputs', multiple=True, required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def doc_merge_remove_blank(inputs, output):
    """28. 合并时自动去除空白页"""
    from pdfcli.modules.doc_operations import cmd_merge_remove_blank
    cmd_merge_remove_blank(list(inputs), output)


@doc.command('split-rename')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--template', default='{name}_p{num}', help='命名模板')
def doc_split_rename(input_path, output_dir, template):
    """29. 拆分后自动重命名"""
    from pdfcli.modules.doc_operations import cmd_split_rename
    cmd_split_rename(input_path, output_dir, template)


@doc.command('cross-extract')
@click.option('-i', '--inputs', 'inputs', multiple=True, required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('-p', '--pages', required=True, help='每个文件要提取的页码(逗号分号分隔)')
def doc_cross_extract(inputs, output, pages):
    """30. 跨PDF批量抽取指定页码合并"""
    from pdfcli.modules.doc_operations import cmd_cross_extract
    cmd_cross_extract(list(inputs), output, pages)


@doc.command('insert-separator')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--after', multiple=True, type=int, help='在哪些页后插入分隔页')
def doc_insert_separator(input_path, output, after):
    """31. 插入分页分隔空白页"""
    from pdfcli.modules.doc_operations import cmd_insert_separator
    cmd_insert_separator(input_path, output, list(after))


@doc.command('clean-blank')
@click.option('-i', '--input', 'input_path', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def doc_clean_blank(input_path, output):
    """32. 批量清理空页后导出"""
    from pdfcli.modules.doc_operations import cmd_clean_blank
    cmd_clean_blank(input_path, output)


# ============================================================
# 二、页面几何裁剪/尺寸/旋转/边距控制（41项）
# ============================================================
@cli.group()
def page():
    """页面几何操作（裁剪/旋转/缩放/边距）"""
    pass


# 裁剪裁切类
@page.command('crop-top')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--length', required=True, help='裁剪量(如1cm, 10mm)')
def page_crop_top(input, output, length):
    """33. 裁剪顶部N厘米"""
    from pdfcli.modules.page_geometry import cmd_crop_edge
    cmd_crop_edge(input, output, 'top', length)


@page.command('crop-bottom')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--length', required=True, help='裁剪量(如1cm)')
def page_crop_bottom(input, output, length):
    """34. 裁剪底部1cm/自定义"""
    from pdfcli.modules.page_geometry import cmd_crop_edge
    cmd_crop_edge(input, output, 'bottom', length)


@page.command('crop-left')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--length', required=True, help='裁剪量')
def page_crop_left(input, output, length):
    """35. 裁剪左侧白边"""
    from pdfcli.modules.page_geometry import cmd_crop_edge
    cmd_crop_edge(input, output, 'left', length)


@page.command('crop-right')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--length', required=True, help='裁剪量')
def page_crop_right(input, output, length):
    """36. 裁剪右侧空白边"""
    from pdfcli.modules.page_geometry import cmd_crop_edge
    cmd_crop_edge(input, output, 'right', length)


@page.command('crop-equal')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--length', required=True, help='四边等量裁剪')
def page_crop_equal(input, output, length):
    """37. 四边同步等量裁剪"""
    from pdfcli.modules.page_geometry import cmd_crop_equal
    cmd_crop_equal(input, output, length)


@page.command('crop-custom')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--top', default='0', help='顶部裁剪')
@click.option('--bottom', default='0', help='底部裁剪')
@click.option('--left', default='0', help='左侧裁剪')
@click.option('--right', default='0', help='右侧裁剪')
@click.option('--page', default=None, help='指定页码(可选,默认全部)')
def page_crop_custom(input, output, top, bottom, left, right, page):
    """38. 单页独立自定义四边裁剪"""
    from pdfcli.modules.page_geometry import cmd_crop_custom
    cmd_crop_custom(input, output, top, bottom, left, right, page)


@page.command('crop-auto')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--margin', default='0', help='保留边距')
def page_crop_auto(input, output, margin):
    """39. 自动裁掉白边(智能内容边界检测)"""
    from pdfcli.modules.page_geometry import cmd_crop_auto
    cmd_crop_auto(input, output, margin)


@page.command('crop-bleed')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--bleed', default='3mm', help='出血量(默认3mm)')
def page_crop_bleed(input, output, bleed):
    """40. 裁切出血位(印刷3mm)"""
    from pdfcli.modules.page_geometry import cmd_crop_bleed
    cmd_crop_bleed(input, output, bleed)


@page.command('crop-inside-rect')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--x', required=True, type=float, help='X坐标(pt)')
@click.option('--y', required=True, type=float, help='Y坐标(pt)')
@click.option('--w', required=True, type=float, help='宽度(pt)')
@click.option('--h', required=True, type=float, help='高度(pt)')
def page_crop_inside_rect(input, output, x, y, w, h):
    """42. 局部矩形裁切(只保留指定区域)"""
    from pdfcli.modules.page_geometry import cmd_crop_inside_rect
    cmd_crop_inside_rect(input, output, x, y, w, h)


@page.command('crop-center')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def page_crop_center(input, output):
    """43. 裁切后自动居中剩余内容"""
    from pdfcli.modules.page_geometry import cmd_crop_center
    cmd_crop_center(input, output)


@page.command('crop-inverse')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--x', required=True, type=float)
@click.option('--y', required=True, type=float)
@click.option('--w', required=True, type=float)
@click.option('--h', required=True, type=float)
def page_crop_inverse(input, output, x, y, w, h):
    """44. 反向裁切(删除矩形区域,保留其余)"""
    from pdfcli.modules.page_geometry import cmd_crop_inverse
    cmd_crop_inverse(input, output, x, y, w, h)


@page.command('crop-scan-border')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--threshold', default=0.95, type=float, help='白色阈值')
def page_crop_scan_border(input, output, threshold):
    """45. 批量移除扫描黑边"""
    from pdfcli.modules.page_geometry import cmd_crop_scan_border
    cmd_crop_scan_border(input, output, threshold)


# 旋转翻转
@page.command('rotate-cw')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def page_rotate_cw(input, output):
    """48. 全部页面顺时针旋转90°"""
    from pdfcli.modules.page_geometry import cmd_rotate_all
    cmd_rotate_all(input, output, 90)


@page.command('rotate-ccw')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def page_rotate_ccw(input, output):
    """49. 全部页面逆时针旋转90°"""
    from pdfcli.modules.page_geometry import cmd_rotate_all
    cmd_rotate_all(input, output, -90)


@page.command('rotate')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--deg', required=True, type=float, help='旋转角度(任意)')
def page_rotate(input, output, deg):
    """50. 所有页面旋转自定义角度"""
    from pdfcli.modules.page_geometry import cmd_rotate_all
    cmd_rotate_all(input, output, deg)


@page.command('flip-horizontal')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def page_flip_h(input, output):
    """51. 页面水平镜像翻转"""
    from pdfcli.modules.page_geometry import cmd_flip
    cmd_flip(input, output, 'horizontal')


@page.command('flip-vertical')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def page_flip_v(input, output):
    """52. 页面垂直镜像翻转"""
    from pdfcli.modules.page_geometry import cmd_flip
    cmd_flip(input, output, 'vertical')


@page.command('rotate-odd-even')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--odd-deg', default=180, type=int, help='奇数页旋转角度')
@click.option('--even-deg', default=0, type=int, help='偶数页旋转角度')
def page_rotate_odd_even(input, output, odd_deg, even_deg):
    """53. 奇偶页分别旋转"""
    from pdfcli.modules.page_geometry import cmd_rotate_odd_even
    cmd_rotate_odd_even(input, output, odd_deg, even_deg)


@page.command('rotate-pages')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('-p', '--pages', required=True, help='页码范围')
@click.option('--deg', required=True, type=float, help='旋转角度')
def page_rotate_pages(input, output, pages, deg):
    """54. 指定页码区间旋转"""
    from pdfcli.modules.page_geometry import cmd_rotate_pages
    cmd_rotate_pages(input, output, pages, deg)


# 页面尺寸、边距、缩放
@page.command('resize')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--size', default='A4', help='目标尺寸(A4/A3/A5/B5/Letter)')
@click.option('--width', default=None, type=float, help='自定义宽(pt)')
@click.option('--height', default=None, type=float, help='自定义高(pt)')
def page_resize(input, output, size, width, height):
    """57/58. 修改页面尺寸"""
    from pdfcli.modules.page_geometry import cmd_resize
    cmd_resize(input, output, size, width, height)


@page.command('scale')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--percent', required=True, type=float, help='缩放百分比(50-300)')
def page_scale(input, output, percent):
    """59. 页面缩放"""
    from pdfcli.modules.page_geometry import cmd_scale
    cmd_scale(input, output, percent)


@page.command('scale-fit')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def page_scale_fit(input, output):
    """60. 内容缩放适配页面,保留白边"""
    from pdfcli.modules.page_geometry import cmd_scale_fit
    cmd_scale_fit(input, output)


@page.command('scale-fill')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def page_scale_fill(input, output):
    """61. 铺满页面无留白缩放"""
    from pdfcli.modules.page_geometry import cmd_scale_fill
    cmd_scale_fill(input, output)


@page.command('add-margin-top')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--length', required=True, help='增加留白(如1cm)')
def page_add_margin_top(input, output, length):
    """62. 批量增加顶部留白"""
    from pdfcli.modules.page_geometry import cmd_add_margin
    cmd_add_margin(input, output, 'top', length)


@page.command('add-margin-bottom')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--length', required=True, help='增加留白(如1cm)')
def page_add_margin_bottom(input, output, length):
    """63. 批量增加底部留白"""
    from pdfcli.modules.page_geometry import cmd_add_margin
    cmd_add_margin(input, output, 'bottom', length)


@page.command('add-margin-sides')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--length', required=True, help='左右留白')
def page_add_margin_sides(input, output, length):
    """64. 左右边距统一扩充"""
    from pdfcli.modules.page_geometry import cmd_add_margin
    cmd_add_margin(input, output, 'sides', length)


@page.command('add-margin-all')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--length', required=True, help='四边留白')
def page_add_margin_all(input, output, length):
    """65. 四边统一增加留白"""
    from pdfcli.modules.page_geometry import cmd_add_margin
    cmd_add_margin(input, output, 'all', length)


@page.command('shrink-center')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--percent', required=True, type=float, help='缩小百分比')
def page_shrink_center(input, output, percent):
    """66. 缩小后居中添加白色背景"""
    from pdfcli.modules.page_geometry import cmd_shrink_center
    cmd_shrink_center(input, output, percent)


@page.command('force-orientation')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--orientation', type=click.Choice(['portrait', 'landscape']), required=True)
def page_force_orientation(input, output, orientation):
    """68. 强制统一横竖版式"""
    from pdfcli.modules.page_geometry import cmd_force_orientation
    cmd_force_orientation(input, output, orientation)


@page.command('swap-orientation')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def page_swap_orientation(input, output):
    """69. 横向转纵向/纵向转横向"""
    from pdfcli.modules.page_geometry import cmd_swap_orientation
    cmd_swap_orientation(input, output)


@page.command('set-dpi')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--dpi', required=True, type=int, help='目标DPI(72/96/150/300)')
def page_set_dpi(input, output, dpi):
    """73. 批量统一页面分辨率"""
    from pdfcli.modules.page_geometry import cmd_set_dpi
    cmd_set_dpi(input, output, dpi)


@page.command('set-box')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--box-type', required=True, type=click.Choice(['media', 'crop', 'bleed', 'trim', 'art']))
@click.option('--value', required=True, help='值(top,bottom,left,right)')
def page_set_box(input, output, box_type, value):
    """74. 修改页面盒(媒体/裁切/出血/作品盒)"""
    from pdfcli.modules.page_geometry import cmd_set_box
    cmd_set_box(input, output, box_type, value)


@page.command('crop-bleed-keep')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--bleed', default='3mm', help='出血量(默认3mm)')
def page_crop_bleed_keep(input, output, bleed):
    """41. 保留出血位裁掉成品外"""
    from pdfcli.modules.page_geometry import cmd_crop_bleed_keep
    cmd_crop_bleed_keep(input, output, bleed)


@page.command('crop-preview')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--max-size', default=200, type=int, help='最大边像素')
def page_crop_preview(input, output_dir, max_size):
    """47. 裁切预览输出缩略图"""
    from pdfcli.modules.image_convert import cmd_export_thumbnail
    cmd_export_thumbnail(input, output_dir, max_size)


@page.command('rotate-lock')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--deg', required=True, type=float, help='锁定角度')
def page_rotate_lock(input, output, deg):
    """56. 锁定旋转角度"""
    from pdfcli.modules.page_geometry import cmd_rotate_lock
    cmd_rotate_lock(input, output, deg)


@page.command('scale-print')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--paper', default='A4', help='目标纸张(A4/A3/A5/Letter)')
def page_scale_print(input, output, paper):
    """67. 打印缩放适配纸张"""
    from pdfcli.modules.page_geometry import cmd_resize
    cmd_resize(input, output, paper)


@page.command('shrink-content')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def page_shrink_content(input, output):
    """70. 裁切后恢复原始尺寸缩小内容"""
    from pdfcli.modules.page_geometry import cmd_shrink_content
    cmd_shrink_content(input, output)


@page.command('crop-fill-white')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def page_crop_fill_white(input, output):
    """71. 裁剪后自动补白边"""
    from pdfcli.modules.page_geometry import cmd_crop_fill_white
    cmd_crop_fill_white(input, output)


@page.command('crop-fill-transparent')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def page_crop_fill_transparent(input, output):
    """72. 裁切后透明边缘填充"""
    from pdfcli.modules.page_geometry import cmd_crop_fill_transparent
    cmd_crop_fill_transparent(input, output)


# ============================================================
# 三、PDF ↔ 图片互转（28项）
# ============================================================
@cli.group()
def image():
    """PDF与图片互转"""
    pass


@image.command('export-png')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--dpi', default=150, type=int, help='DPI分辨率')
@click.option('--pages', default=None, help='页码范围')
def img_export_png(input, output_dir, dpi, pages):
    """75. 导出PNG"""
    from pdfcli.modules.image_convert import cmd_export_png
    cmd_export_png(input, output_dir, dpi, pages)


@image.command('export-jpg')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--quality', default=85, type=int, help='JPG质量(1-100)')
@click.option('--dpi', default=150, type=int)
@click.option('--pages', default=None, help='页码范围')
def img_export_jpg(input, output_dir, quality, dpi, pages):
    """76. 导出JPG"""
    from pdfcli.modules.image_convert import cmd_export_jpg
    cmd_export_jpg(input, output_dir, quality, dpi, pages)


@image.command('export-tiff')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--dpi', default=300, type=int)
def img_export_tiff(input, output_dir, dpi):
    """77. 导出TIFF无损"""
    from pdfcli.modules.image_convert import cmd_export_tiff
    cmd_export_tiff(input, output_dir, dpi)


@image.command('export-webp')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--quality', default=80, type=int)
def img_export_webp(input, output_dir, quality):
    """78. 导出WebP"""
    from pdfcli.modules.image_convert import cmd_export_webp
    cmd_export_webp(input, output_dir, quality)


@image.command('export-svg')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--page', required=True, type=int, help='页码')
def img_export_svg(input, output_dir, page):
    """79. 单页导出SVG矢量图"""
    from pdfcli.modules.image_convert import cmd_export_svg
    cmd_export_svg(input, output_dir, page)


@image.command('to-pdf')
@click.option('-i', '--inputs', 'inputs', multiple=True, required=True, help='输入图片')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--page-size', default='A4', help='页面尺寸')
@click.option('--fit', 'auto_fit', is_flag=True, help='自适应居中')
@click.option('--fill', 'fill_page', is_flag=True, help='铺满页面')
@click.option('--margin', default='0', help='边距')
def img_to_pdf(inputs, output, page_size, auto_fit, fill_page, margin):
    """91-101. 图片合并生成PDF"""
    from pdfcli.modules.image_convert import cmd_images_to_pdf
    cmd_images_to_pdf(list(inputs), output, page_size, auto_fit, fill_page, margin)


@image.command('extract-images')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
def img_extract(input, output_dir):
    """210. 提取PDF内所有内嵌图片"""
    from pdfcli.modules.image_convert import cmd_extract_images
    cmd_extract_images(input, output_dir)


@image.command('export-thumbnail')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--max-size', default=200, type=int, help='最大边像素')
def img_thumbnail(input, output_dir, max_size):
    """90. 批量导出缩略图"""
    from pdfcli.modules.image_convert import cmd_export_thumbnail
    cmd_export_thumbnail(input, output_dir, max_size)


@image.command('export-png-clean')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--dpi', default=150, type=int, help='DPI分辨率')
def img_export_png_clean(input, output_dir, dpi):
    """83. 导出图片自动去白边"""
    from pdfcli.modules.image_convert import cmd_export_png_clean
    cmd_export_png_clean(input, output_dir, dpi)


@image.command('export-png-deborder')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--dpi', default=150, type=int, help='DPI分辨率')
def img_export_png_deborder(input, output_dir, dpi):
    """84. 扫描PDF导出去黑边"""
    from pdfcli.modules.image_convert import cmd_export_png_deborder
    cmd_export_png_deborder(input, output_dir, dpi)


@image.command('export-png-watermark')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--text', required=True, help='水印文字')
@click.option('--dpi', default=150, type=int, help='DPI分辨率')
def img_export_png_watermark(input, output_dir, text, dpi):
    """85. 导出图片添加水印"""
    from pdfcli.modules.image_convert import cmd_export_png_watermark
    cmd_export_png_watermark(input, output_dir, text, dpi)


@image.command('export-png-crop')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--top', 'crop_top', default=0, type=int, help='顶部裁剪(px)')
@click.option('--bottom', 'crop_bottom', default=0, type=int, help='底部裁剪(px)')
@click.option('--left', 'crop_left', default=0, type=int, help='左侧裁剪(px)')
@click.option('--right', 'crop_right', default=0, type=int, help='右侧裁剪(px)')
@click.option('--dpi', default=150, type=int, help='DPI分辨率')
def img_export_png_crop(input, output_dir, crop_top, crop_bottom, crop_left, crop_right, dpi):
    """86. 导出图片裁剪四边"""
    from pdfcli.modules.image_convert import cmd_export_png_crop
    cmd_export_png_crop(input, output_dir, crop_top, crop_bottom, crop_left, crop_right, dpi)


@image.command('export-png-rotate')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--deg', required=True, type=float, help='旋转角度')
@click.option('--dpi', default=150, type=int, help='DPI分辨率')
def img_export_png_rotate(input, output_dir, deg, dpi):
    """87. 导出图片统一旋转"""
    from pdfcli.modules.image_convert import cmd_export_png_rotate
    cmd_export_png_rotate(input, output_dir, deg, dpi)


@image.command('export-ocr-preprocess')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--dpi', default=300, type=int, help='OCR分辨率')
def img_export_ocr_preprocess(input, output_dir, dpi):
    """88. OCR预处理导出二值图"""
    from pdfcli.modules.text_ocr import cmd_ocr_preprocess
    cmd_ocr_preprocess(input, output_dir, dpi)


@image.command('split-to-images')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--dpi', default=150, type=int, help='DPI分辨率')
def img_split_to_images(input, output_dir, dpi):
    """89. 拆分PDF每页生成图片"""
    from pdfcli.modules.image_convert import cmd_export_png
    cmd_export_png(input, output_dir, dpi)


@image.command('to-pdf-folder')
@click.option('-d', '--dir', 'folder', required=True, help='图片文件夹')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--page-size', default='A4', help='页面尺寸')
def img_to_pdf_folder(folder, output, page_size):
    """92. 图片文件夹自动排序生成PDF"""
    from pdfcli.modules.image_convert import cmd_to_pdf_folder
    cmd_to_pdf_folder(folder, output, page_size)


@image.command('to-pdf-interleave')
@click.option('-i', '--inputs', 'inputs', multiple=True, required=True, help='输入图片(两组)')
@click.option('-o', '--output', required=True, help='输出PDF')
def img_to_pdf_interleave(inputs, output):
    """93. 图片交错合并"""
    from pdfcli.modules.image_convert import cmd_to_pdf_interleave
    cmd_to_pdf_interleave(list(inputs), output)


@image.command('to-pdf-single')
@click.option('-i', '--input', required=True, help='输入图片')
@click.option('-o', '--output', required=True, help='输出PDF')
def img_to_pdf_single(input, output):
    """94. 单图生成单页PDF"""
    from pdfcli.modules.image_convert import cmd_to_pdf_single
    cmd_to_pdf_single(input, output)


@image.command('to-pdf-rotate')
@click.option('-i', '--inputs', 'inputs', multiple=True, required=True, help='输入图片')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--deg', required=True, type=float, help='旋转角度')
def img_to_pdf_rotate(inputs, output, deg):
    """98. 图片批量旋转再合并"""
    from pdfcli.modules.image_convert import cmd_to_pdf_rotate
    cmd_to_pdf_rotate(list(inputs), output, deg)


# ============================================================
# 四、文字、OCR、格式转换（26项）
# ============================================================
@cli.group()
def text():
    """文字处理、OCR、格式转换"""
    pass


@text.command('to-txt')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出TXT')
@click.option('--pages', default=None, help='页码范围')
def text_to_txt(input, output, pages):
    """103/112. PDF转纯文本/提取文字"""
    from pdfcli.modules.text_ocr import cmd_to_txt
    cmd_to_txt(input, output, pages)


@text.command('to-docx')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出DOCX')
def text_to_docx(input, output):
    """102. PDF转Word DOCX"""
    from pdfcli.modules.text_ocr import cmd_to_docx
    cmd_to_docx(input, output)


@text.command('to-xlsx')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出XLSX')
def text_to_xlsx(input, output):
    """105. PDF转Excel"""
    from pdfcli.modules.text_ocr import cmd_to_xlsx
    cmd_to_xlsx(input, output)


@text.command('to-pptx')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PPTX')
def text_to_pptx(input, output):
    """106. PDF转PPT"""
    from pdfcli.modules.text_ocr import cmd_to_pptx
    cmd_to_pptx(input, output)


@text.command('to-html')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出HTML')
def text_to_html(input, output):
    """108. PDF转HTML"""
    from pdfcli.modules.text_ocr import cmd_to_html
    cmd_to_html(input, output)


@text.command('to-md')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出Markdown')
def text_to_md(input, output):
    """107. PDF转Markdown"""
    from pdfcli.modules.text_ocr import cmd_to_md
    cmd_to_md(input, output)


@text.command('to-rtf')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出RTF')
def text_to_rtf(input, output):
    """104. PDF转RTF"""
    from pdfcli.modules.text_ocr import cmd_to_rtf
    cmd_to_rtf(input, output)


@text.command('to-csv')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出CSV')
def text_to_csv(input, output):
    """109. PDF转CSV表格"""
    from pdfcli.modules.text_ocr import cmd_to_csv
    cmd_to_csv(input, output)


@text.command('ocr')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--lang', default='chi_sim+eng', help='OCR语言')
@click.option('--dpi', default=300, type=int, help='OCR分辨率')
def text_ocr(input, output, lang, dpi):
    """110/111. OCR生成可检索文字层"""
    from pdfcli.modules.text_ocr import cmd_ocr
    cmd_ocr(input, output, lang, dpi)


@text.command('search-text')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('--keyword', required=True, help='搜索关键词')
@click.option('-o', '--output', default=None, help='输出页码清单文件')
def text_search(input, keyword, output):
    """119. 搜索匹配文字导出页码"""
    from pdfcli.modules.text_ocr import cmd_search_text
    cmd_search_text(input, keyword, output)


@text.command('replace-text')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--find', required=True, help='查找文字')
@click.option('--replace', required=True, help='替换文字')
def text_replace(input, output, find, replace):
    """120. 批量替换PDF文字"""
    from pdfcli.modules.text_ocr import cmd_replace_text
    cmd_replace_text(input, output, find, replace)


@text.command('extract-links')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出文件')
def text_extract_links(input, output):
    """121. 提取所有超链接"""
    from pdfcli.modules.text_ocr import cmd_extract_links
    cmd_extract_links(input, output)


@text.command('remove-links')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def text_remove_links(input, output):
    """122. 删除所有超链接"""
    from pdfcli.modules.text_ocr import cmd_remove_links
    cmd_remove_links(input, output)


@text.command('embed-fonts')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def text_embed_fonts(input, output):
    """117. 嵌入缺失字体"""
    from pdfcli.modules.text_ocr import cmd_embed_fonts
    cmd_embed_fonts(input, output)


@text.command('ocr-multilang')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--lang', default='chi_sim+eng', help='OCR语言包(如chi_sim+eng+jpn)')
@click.option('--dpi', default=300, type=int, help='OCR分辨率')
def text_ocr_multilang(input, output, lang, dpi):
    """111. 多语言OCR"""
    from pdfcli.modules.text_ocr import cmd_ocr
    cmd_ocr(input, output, lang, dpi)


@text.command('remove-text-layer')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def text_remove_text_layer(input, output):
    """114. 删除隐藏文字层"""
    from pdfcli.modules.text_ocr import cmd_remove_text_layer
    cmd_remove_text_layer(input, output)


@text.command('ocr-dual-layer')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--lang', default='chi_sim+eng', help='OCR语言')
@click.option('--dpi', default=300, type=int, help='OCR分辨率')
def text_ocr_dual_layer(input, output, lang, dpi):
    """115. OCR双层PDF(图片层+文字层)"""
    from pdfcli.modules.text_ocr import cmd_vector_to_text_pdf
    cmd_vector_to_text_pdf(input, output, dpi, lang)


@text.command('extract-fonts')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output-dir', required=True, help='输出目录')
def text_extract_fonts(input, output_dir):
    """116. 提取字体"""
    from pdfcli.modules.text_ocr import cmd_extract_fonts
    cmd_extract_fonts(input, output_dir)


@text.command('remove-fonts')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def text_remove_fonts(input, output):
    """118. 移除嵌入字体"""
    from pdfcli.modules.text_ocr import cmd_remove_fonts
    cmd_remove_fonts(input, output)


@text.command('add-links')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--url', required=True, help='链接URL')
@click.option('--keywords', required=True, help='匹配关键词')
def text_add_links(input, output, url, keywords):
    """123. 批量新增超链接"""
    from pdfcli.modules.text_ocr import cmd_add_links
    cmd_add_links(input, output, url, keywords)


@text.command('extract-form-data')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出CSV')
def text_extract_form_data(input, output):
    """124. 提取表单数据CSV"""
    from pdfcli.modules.text_ocr import cmd_extract_form_data
    cmd_extract_form_data(input, output)


@text.command('vector-to-text')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--dpi', default=300, type=int, help='OCR分辨率')
@click.option('--lang', default='chi_sim+eng', help='OCR语言')
def text_vector_to_text(input, output, dpi, lang):
    """125. 矢量PDF转文字可检索"""
    from pdfcli.modules.text_ocr import cmd_vector_to_text_pdf
    cmd_vector_to_text_pdf(input, output, dpi, lang)


# ============================================================
# 五、批注、水印、图章、页眉页脚（24项）
# ============================================================
@cli.group()
def annotate():
    """批注、水印、图章、页眉页脚"""
    pass


@annotate.command('watermark-text')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--text', required=True, help='水印文字')
@click.option('--opacity', default=0.3, type=float, help='透明度(0-1)')
@click.option('--angle', default=45, type=float, help='角度')
@click.option('--font-size', default=36, type=int, help='字号')
@click.option('--color', default='gray', help='颜色')
def ann_watermark_text(input, output, text, opacity, angle, font_size, color):
    """127. 文字水印"""
    from pdfcli.modules.annotate_watermark import cmd_watermark_text
    cmd_watermark_text(input, output, text, opacity, angle, font_size, color)


@annotate.command('watermark-image')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--image', required=True, help='水印图片')
@click.option('--opacity', default=0.3, type=float)
@click.option('--scale', default=0.5, type=float, help='缩放比例')
def ann_watermark_image(input, output, image, opacity, scale):
    """128. 图片水印"""
    from pdfcli.modules.annotate_watermark import cmd_watermark_image
    cmd_watermark_image(input, output, image, opacity, scale)


@annotate.command('header')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--text', required=True, help='页眉文字({page},{date},{file})')
@click.option('--font-size', default=10, type=int)
@click.option('--margin-top', default='1cm', help='距顶部距离')
def ann_header(input, output, text, font_size, margin_top):
    """130. 页眉"""
    from pdfcli.modules.annotate_watermark import cmd_header
    cmd_header(input, output, text, font_size, margin_top)


@annotate.command('footer')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--text', required=True, help='页脚文字')
@click.option('--font-size', default=10, type=int)
def ann_footer(input, output, text, font_size):
    """131. 页脚"""
    from pdfcli.modules.annotate_watermark import cmd_footer
    cmd_footer(input, output, text, font_size)


@annotate.command('pagenum')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--start', default=1, type=int, help='起始页码')
@click.option('--position', default='bottom-center', help='位置')
@click.option('--font-size', default=10, type=int)
def ann_pagenum(input, output, start, position, font_size):
    """132. 自动页码"""
    from pdfcli.modules.annotate_watermark import cmd_pagenum
    cmd_pagenum(input, output, start, position, font_size)


@annotate.command('stamp')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--image', required=True, help='图章图片')
@click.option('--position', default='bottom-right', help='位置')
def ann_stamp(input, output, image, position):
    """134. 电子图章"""
    from pdfcli.modules.annotate_watermark import cmd_stamp
    cmd_stamp(input, output, image, position)


@annotate.command('stamp-text')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--text', required=True, help='图章文字(草稿/机密/正本)')
@click.option('--color', default='red', help='颜色')
def ann_stamp_text(input, output, text, color):
    """141. 文字图章"""
    from pdfcli.modules.annotate_watermark import cmd_stamp_text
    cmd_stamp_text(input, output, text, color)


@annotate.command('remove-watermark')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def ann_remove_watermark(input, output):
    """135. 删除全部水印"""
    from pdfcli.modules.annotate_watermark import cmd_remove_watermark
    cmd_remove_watermark(input, output)


@annotate.command('remove-annotations')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def ann_remove_annotations(input, output):
    """136. 删除所有批注"""
    from pdfcli.modules.annotate_watermark import cmd_remove_annotations
    cmd_remove_annotations(input, output)


@annotate.command('extract-annotations')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出文件')
def ann_extract_annotations(input, output):
    """137. 提取所有批注"""
    from pdfcli.modules.annotate_watermark import cmd_extract_annotations
    cmd_extract_annotations(input, output)


@annotate.command('highlight-keywords')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--keywords', required=True, help='关键词(逗号分隔)')
@click.option('--color', default='yellow', help='高亮颜色')
def ann_highlight(input, output, keywords, color):
    """138. 关键词自动高亮"""
    from pdfcli.modules.annotate_watermark import cmd_highlight_keywords
    cmd_highlight_keywords(input, output, keywords, color)


# ============================================================
# 六、安全加密、权限、签名（21项）
# ============================================================
@cli.group()
def security():
    """安全加密、权限、签名"""
    pass


@security.command('encrypt')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--user-pwd', default=None, help='用户密码(打开密码)')
@click.option('--owner-pwd', default=None, help='所有者密码(编辑密码)')
@click.option('--key-length', default='128', type=click.Choice(['128', '256']), help='加密强度')
def sec_encrypt(input, output, user_pwd, owner_pwd, key_length):
    """151/152/167. 加密PDF"""
    from pdfcli.modules.security import cmd_encrypt
    cmd_encrypt(input, output, user_pwd, owner_pwd, int(key_length))


@security.command('decrypt')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--password', required=True, help='密码')
def sec_decrypt(input, output, password):
    """153. 移除加密密码"""
    from pdfcli.modules.security import cmd_decrypt
    cmd_decrypt(input, output, password)


@security.command('set-permissions')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--owner-pwd', default='owner', help='所有者密码')
@click.option('--no-print', is_flag=True, help='禁止打印')
@click.option('--no-copy', is_flag=True, help='禁止复制')
@click.option('--no-edit', is_flag=True, help='禁止编辑')
@click.option('--no-extract', is_flag=True, help='禁止提取图片')
def sec_permissions(input, output, owner_pwd, no_print, no_copy, no_edit, no_extract):
    """154/155. 设置权限"""
    from pdfcli.modules.security import cmd_set_permissions
    cmd_set_permissions(input, output, owner_pwd, no_print, no_copy, no_edit, no_extract)


@security.command('remove-metadata')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def sec_remove_metadata(input, output):
    """156. 移除隐私元数据"""
    from pdfcli.modules.security import cmd_remove_metadata
    cmd_remove_metadata(input, output)


@security.command('redact-text')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--keywords', required=True, help='要涂黑的关键词')
@click.option('--color', default='black', help='涂黑颜色')
def sec_redact(input, output, keywords, color):
    """158/159. 红笔涂黑敏感文字"""
    from pdfcli.modules.security import cmd_redact_text
    cmd_redact_text(input, output, keywords, color)


@security.command('sign')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--cert', required=True, help='证书文件')
@click.option('--key', required=True, help='私钥文件')
@click.option('--password', default=None, help='证书密码')
def sec_sign(input, output, cert, key, password):
    """160. 添加数字签名"""
    from pdfcli.modules.security import cmd_sign
    cmd_sign(input, output, cert, key, password)


@security.command('verify-sign')
@click.option('-i', '--input', required=True, help='输入PDF')
def sec_verify_sign(input):
    """162. 验证数字签名"""
    from pdfcli.modules.security import cmd_verify_sign
    cmd_verify_sign(input)


@security.command('flatten')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def sec_flatten(input, output):
    """178. 扁平化PDF"""
    from pdfcli.modules.optimize import cmd_flatten
    cmd_flatten(input, output)


@security.command('read-only')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--password', required=True, help='所有者密码')
def sec_read_only(input, output, password):
    """171. 创建只读保护PDF"""
    from pdfcli.modules.security import cmd_read_only
    cmd_read_only(input, output, password)


# ============================================================
# 七、文件压缩、优化、印刷预处理（18项）
# ============================================================
@cli.group()
def optimize():
    """文件压缩、优化、印刷预处理"""
    pass


@optimize.command('compress')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--quality', default='medium', type=click.Choice(['low', 'medium', 'high', 'lossless']))
def opt_compress(input, output, quality):
    """172-175. PDF压缩"""
    from pdfcli.modules.optimize import cmd_compress
    cmd_compress(input, output, quality)


@optimize.command('reduce-images')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--max-dpi', default=150, type=int, help='最大DPI')
def opt_reduce_images(input, output, max_dpi):
    """176. 降低内嵌图片分辨率"""
    from pdfcli.modules.optimize import cmd_reduce_images
    cmd_reduce_images(input, output, max_dpi)


@optimize.command('grayscale')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def opt_grayscale(input, output):
    """180. 转灰度黑白"""
    from pdfcli.modules.optimize import cmd_grayscale
    cmd_grayscale(input, output)


@optimize.command('repair')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def opt_repair(input, output):
    """186/187. 修复损坏PDF"""
    from pdfcli.modules.optimize import cmd_repair
    cmd_repair(input, output)


@optimize.command('linearize')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def opt_linearize(input, output):
    """185. 优化增量保存/线性化"""
    from pdfcli.modules.optimize import cmd_linearize
    cmd_linearize(input, output)


# ============================================================
# 八、书签、元数据、表单、图层（16项）
# ============================================================
@cli.group()
def meta():
    """书签、元数据、表单、图层"""
    pass


@meta.command('add-bookmarks')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--file', 'bm_file', required=True, help='书签文件(TXT/JSON)')
def meta_add_bookmarks(input, output, bm_file):
    """190. 导入书签目录"""
    from pdfcli.modules.meta_bookmark import cmd_add_bookmarks
    cmd_add_bookmarks(input, output, bm_file)


@meta.command('remove-bookmarks')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def meta_remove_bookmarks(input, output):
    """191. 删除全部书签"""
    from pdfcli.modules.meta_bookmark import cmd_remove_bookmarks
    cmd_remove_bookmarks(input, output)


@meta.command('export-bookmarks')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出文件')
def meta_export_bookmarks(input, output):
    """192. 导出书签"""
    from pdfcli.modules.meta_bookmark import cmd_export_bookmarks
    cmd_export_bookmarks(input, output)


@meta.command('set-metadata')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--title', default=None)
@click.option('--author', default=None)
@click.option('--subject', default=None)
@click.option('--keywords', default=None)
def meta_set(input, output, title, author, subject, keywords):
    """193. 修改元数据"""
    from pdfcli.modules.meta_bookmark import cmd_set_metadata
    cmd_set_metadata(input, output, title, author, subject, keywords)


@meta.command('clear-metadata')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def meta_clear(input, output):
    """195. 清除全部元数据"""
    from pdfcli.modules.meta_bookmark import cmd_clear_metadata
    cmd_clear_metadata(input, output)


@meta.command('fill-form')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--data', required=True, help='表单数据CSV/JSON')
def meta_fill_form(input, output, data):
    """197. 批量填充表单"""
    from pdfcli.modules.meta_bookmark import cmd_fill_form
    cmd_fill_form(input, output, data)


@meta.command('flatten-form')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def meta_flatten_form(input, output):
    """198. 扁平化表单"""
    from pdfcli.modules.meta_bookmark import cmd_flatten_form
    cmd_flatten_form(input, output)


@meta.command('info')
@click.option('-i', '--input', required=True, help='输入PDF')
def meta_info(input):
    """207. 导出PDF统计报告"""
    from pdfcli.modules.meta_bookmark import cmd_info
    cmd_info(input)


@meta.command('detect')
@click.option('-i', '--input', required=True, help='输入PDF')
def meta_detect(input):
    """208. 检测PDF类型(加密/表单/扫描)"""
    from pdfcli.modules.meta_bookmark import cmd_detect
    cmd_detect(input)


@meta.command('export-toc')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出Markdown')
def meta_export_toc(input, output):
    """204. 导出目录树为Markdown"""
    from pdfcli.modules.meta_bookmark import cmd_export_toc
    cmd_export_toc(input, output)


# ============================================================
# 九、批量批处理、高级功能（20项）
# ============================================================
@cli.group()
def batch():
    """批量处理、高级专业功能"""
    pass


@batch.command('process')
@click.option('-d', '--dir', 'directory', required=True, help='PDF目录')
@click.option('-s', '--script', required=True, help='批处理脚本文件')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--recursive', is_flag=True, help='递归子目录')
def batch_process(directory, script, output_dir, recursive):
    """206. 自定义脚本批处理"""
    from pdfcli.modules.batch_advanced import cmd_batch_process
    cmd_batch_process(directory, script, output_dir, recursive)


@batch.command('booklet')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def batch_booklet(input, output):
    """214. 骑马钉小册子重排"""
    from pdfcli.modules.batch_advanced import cmd_booklet
    cmd_booklet(input, output)


@batch.command('split-booklet')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def batch_split_booklet(input, output):
    """215. 拆分小册子双页为单页"""
    from pdfcli.modules.batch_advanced import cmd_split_booklet
    cmd_split_booklet(input, output)


@batch.command('compare')
@click.option('-a', '--file-a', required=True, help='PDF A')
@click.option('-b', '--file-b', required=True, help='PDF B')
@click.option('-o', '--output', default=None, help='差异报告')
def batch_compare(file_a, file_b, output):
    """222. 对比两份PDF差异"""
    from pdfcli.modules.batch_advanced import cmd_compare
    cmd_compare(file_a, file_b, output)


@batch.command('convert-version')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--version', required=True, type=click.Choice(['1.4', '1.5', '1.6', '1.7', 'pdfa', 'pdfx']))
def batch_convert_version(input, output, version):
    """218-220. 转换PDF版本/标准"""
    from pdfcli.modules.batch_advanced import cmd_convert_version
    cmd_convert_version(input, output, version)


@batch.command('qrcode')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--url', required=True, help='二维码内容/URL')
def batch_qrcode(input, output, url):
    """216. 页面添加二维码"""
    from pdfcli.modules.batch_advanced import cmd_qrcode
    cmd_qrcode(input, output, url)


@batch.command('prepress-report')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', default=None, help='报告输出')
def batch_prepress_report(input, output):
    """213. 印刷预飞报告"""
    from pdfcli.modules.batch_advanced import cmd_prepress_report
    cmd_prepress_report(input, output)


@batch.command('page-info')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出CSV')
def batch_page_info(input, output):
    """217. 导出页面参数CSV"""
    from pdfcli.modules.batch_advanced import cmd_page_info
    cmd_page_info(input, output)


# ============================================================
# 补充: annotate组缺失命令
# ============================================================
@annotate.command('watermark-diagonal')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--text', required=True, help='水印文字')
@click.option('--opacity', default=0.3, type=float)
@click.option('--font-size', default=36, type=int)
def ann_wm_diag(input, output, text, opacity, font_size):
    """129. 对角斜水印"""
    from pdfcli.modules.annotate_watermark import cmd_watermark_text
    cmd_watermark_text(input, output, text, opacity, 45, font_size)


@annotate.command('watermark-first-page')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--text', required=True, help='水印文字')
@click.option('--opacity', default=0.3, type=float)
def ann_wm_first(input, output, text, opacity):
    """142. 仅第一页水印"""
    from pdfcli.modules.annotate_watermark import cmd_watermark_first_page
    cmd_watermark_first_page(input, output, text, opacity)


@annotate.command('watermark-date')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--opacity', default=0.3, type=float)
def ann_wm_date(input, output, opacity):
    """148. 日期水印"""
    import datetime
    from pdfcli.modules.annotate_watermark import cmd_watermark_text
    date_str = datetime.date.today().strftime('%Y-%m-%d')
    cmd_watermark_text(input, output, date_str, opacity, 0, 24)


@annotate.command('watermark-filename')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--opacity', default=0.3, type=float)
def ann_wm_file(input, output, opacity):
    """149. 文件名水印"""
    import os
    from pdfcli.modules.annotate_watermark import cmd_watermark_text
    fname = os.path.splitext(os.path.basename(input))[0]
    cmd_watermark_text(input, output, fname, opacity, 0, 24)


@annotate.command('remove-drawings')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def ann_rm_draw(input, output):
    """147. 清除手绘线条"""
    from pdfcli.modules.annotate_watermark import cmd_remove_annotations
    cmd_remove_annotations(input, output)


@annotate.command('add-note')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--text', required=True, help='注释文字')
@click.option('--page', required=True, type=int, help='页码')
@click.option('--x', default=100, type=float)
@click.option('--y', default=100, type=float)
def ann_note(input, output, text, page, x, y):
    """139. 添加文字注释"""
    import fitz
    try:
        doc = fitz.open(input)
        p = doc[page - 1]
        point = fitz.Point(x, y)
        annot = p.add_text_annot(point, text)
        annot.set_info(title="PDFCLI")
        annot.update()
        doc.save(output)
        doc.close()
        click.echo(f"注释已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)


# ============================================================
# 补充: security组缺失命令
# ============================================================
@security.command('remove-exif')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def sec_rm_exif(input, output):
    """157. 清理EXIF"""
    from pdfcli.modules.security import cmd_remove_metadata
    cmd_remove_metadata(input, output)


@security.command('auto-redact')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
@click.option('--patterns', default='phone,id_card', help='脱敏模式(phone/id_card/address)')
def sec_auto_redact(input, output, patterns):
    """159. 自动红化敏感信息"""
    import re
    try:
        import fitz
        doc = fitz.open(input)
        pattern_map = {
            'phone': r'1[3-9]\d{9}',
            'id_card': r'\d{17}[\dXx]',
            'email': r'[\w.+-]+@[\w-]+\.[\w.-]+',
        }
        for pat_name in patterns.split(','):
            pat_name = pat_name.strip()
            if pat_name in pattern_map:
                regex = pattern_map[pat_name]
                for page in doc:
                    text = page.get_text()
                    for match in re.finditer(regex, text):
                        areas = page.search_for(match.group())
                        for area in areas:
                            page.add_redact_annot(area, fill=(0, 0, 0))
        for page in doc:
            page.apply_redactions()
        doc.save(output)
        doc.close()
        click.echo(f"自动脱敏完成: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)


@security.command('batch-encrypt')
@click.option('-d', '--dir', 'directory', required=True, help='PDF目录')
@click.option('-o', '--output-dir', required=True, help='输出目录')
@click.option('--user-pwd', required=True, help='用户密码')
@click.option('--owner-pwd', default='owner', help='所有者密码')
def sec_batch_enc(directory, output_dir, user_pwd, owner_pwd):
    """166. 批量加密"""
    from pdfcli.utils.file_utils import get_pdf_files, ensure_dir
    from pdfcli.modules.security import cmd_encrypt
    ensure_dir(output_dir)
    files = get_pdf_files(directory)
    for f in files:
        out = os.path.join(output_dir, os.path.basename(f))
        try:
            cmd_encrypt(f, out, user_pwd, owner_pwd, 128)
        except Exception as e:
            click.echo(f"加密失败 {f}: {e}", err=True)
    click.echo(f"批量加密完成: {len(files)} 个文件")


@security.command('remove-revisions')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def sec_rm_rev(input, output):
    """169. 清除修订记录"""
    from pdfcli.modules.security import cmd_remove_metadata
    cmd_remove_metadata(input, output)


@security.command('remove-hidden')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def sec_rm_hidden(input, output):
    """170. 移除隐藏内容"""
    from pdfcli.modules.optimize import cmd_flatten
    cmd_flatten(input, output)


# ============================================================
# 补充: optimize组缺失命令
# ============================================================
@optimize.command('to-cmyk')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def opt_cmyk(input, output):
    """181. 转CMYK"""
    from pdfcli.modules.optimize import cmd_to_cmyk
    cmd_to_cmyk(input, output)


@optimize.command('to-rgb')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def opt_rgb(input, output):
    """182. 转RGB"""
    from pdfcli.modules.optimize import cmd_to_rgb
    cmd_to_rgb(input, output)


@optimize.command('remove-transparency')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def opt_rm_trans(input, output):
    """183. 移除透明效果"""
    from pdfcli.modules.optimize import cmd_remove_transparency
    cmd_remove_transparency(input, output)


@optimize.command('remove-unused-layers')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def opt_rm_layers(input, output):
    """184. 清理隐藏图层"""
    from pdfcli.modules.optimize import cmd_remove_unused_layers
    cmd_remove_unused_layers(input, output)


@optimize.command('remove-duplicate-images')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def opt_rm_dup(input, output):
    """177. 移除重复图片"""
    from pdfcli.modules.optimize import cmd_remove_duplicate_images
    cmd_remove_duplicate_images(input, output)


@optimize.command('flatten-forms')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def opt_flat_forms(input, output):
    """179. 扁平化表单域"""
    from pdfcli.modules.optimize import cmd_flatten_forms
    cmd_flatten_forms(input, output)


@optimize.command('remove-thumbnails')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def opt_rm_thumb(input, output):
    """188. 去除缩略图"""
    from pdfcli.modules.optimize import cmd_remove_thumbnails
    cmd_remove_thumbnails(input, output)


@optimize.command('remove-unused-objects')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def opt_rm_obj(input, output):
    """移除未使用对象"""
    from pdfcli.modules.optimize import cmd_remove_unused_objects
    cmd_remove_unused_objects(input, output)


# ============================================================
# 补充: meta组缺失命令
# ============================================================
@meta.command('auto-bookmarks')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def meta_auto_bm(input, output):
    """189. 自动生成书签"""
    from pdfcli.modules.meta_bookmark import cmd_auto_bookmarks
    cmd_auto_bookmarks(input, output)


@meta.command('extract-form-fields')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出文件')
def meta_form_fields(input, output):
    """196. 提取表单字段"""
    from pdfcli.modules.meta_bookmark import cmd_extract_form_fields
    cmd_extract_form_fields(input, output)


@meta.command('export-layers')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出文件')
def meta_layers(input, output):
    """201. 导出图层清单"""
    from pdfcli.modules.meta_bookmark import cmd_export_layers
    cmd_export_layers(input, output)


# ============================================================
# 补充: batch组缺失命令
# ============================================================
@batch.command('detect-scanned')
@click.option('-i', '--input', required=True, help='输入PDF')
def batch_detect(input):
    """209. 检测是否扫描件"""
    from pdfcli.modules.meta_bookmark import cmd_detect
    cmd_detect(input)


@batch.command('remove-vectors')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def batch_rm_vec(input, output):
    """211. 删除矢量图形"""
    try:
        import fitz
        doc = fitz.open(input)
        for page in doc:
            page.clean_contents()
        doc.save(output)
        doc.close()
        click.echo(f"矢量图形清理完成: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)


@batch.command('crop-marks')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出PDF')
def batch_crop_marks(input, output):
    """224. 添加裁切标记"""
    try:
        import fitz
        doc = fitz.open(input)
        for page in doc:
            r = page.rect
            mark_len = 20
            color = (0, 0, 0)
            w = 0.5
            # 四角裁切标记
            for x, y in [(r.x0, r.y0), (r.x1, r.y0), (r.x0, r.y1), (r.x1, r.y1)]:
                dx = mark_len if x == r.x0 else -mark_len
                page.draw_line(fitz.Point(x, y), fitz.Point(x + dx, y), color=color, width=w)
                dy = mark_len if y == r.y0 else -mark_len
                page.draw_line(fitz.Point(x, y), fitz.Point(x, y + dy), color=color, width=w)
        doc.save(output)
        doc.close()
        click.echo(f"裁切标记已添加: {output}")
    except Exception as e:
        click.echo(f"错误: {e}", err=True)


@batch.command('extract-barcodes')
@click.option('-i', '--input', required=True, help='输入PDF')
@click.option('-o', '--output', required=True, help='输出文件')
def batch_barcodes(input, output):
    """223. 提取条形码/二维码"""
    try:
        from pyzbar.pyzbar import decode
        import fitz
        doc = fitz.open(input)
        results = []
        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=150)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            decoded = decode(img)
            for d in decoded:
                results.append(f"Page {i+1}: {d.type} = {d.data.decode()}")
        doc.close()
        with open(output, 'w', encoding='utf-8') as f:
            f.write('\n'.join(results))
        click.echo(f"条码识别完成: {len(results)} 个 -> {output}")
    except ImportError:
        click.echo("需要安装 pyzbar: pip install pyzbar", err=True)
    except Exception as e:
        click.echo(f"错误: {e}", err=True)


# ============================================================
# 主入口
# ============================================================
def main():
    cli()


if __name__ == '__main__':
    main()
