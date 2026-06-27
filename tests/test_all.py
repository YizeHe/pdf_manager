#!/usr/bin/env python3
"""PDFCLI 全量功能测试 - 测试全部129个CLI命令"""
import os
import sys
import subprocess
import shutil
import time

# 项目根目录
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

INPUT_PDF = os.path.join(ROOT, 'test.pdf')
TEST_OUT = os.path.join(ROOT, 'pdf-test-all')
PYTHON = sys.executable
MAIN = os.path.join(ROOT, 'pdfcli', 'main.py')

# 确保输出目录存在
os.makedirs(TEST_OUT, exist_ok=True)

# 统计
passed = 0
failed = 0
skipped = 0
errors = []


def run_cmd(args, desc, timeout=60):
    """执行CLI命令并记录结果"""
    global passed, failed, skipped
    env = os.environ.copy()
    env['PYTHONIOENCODING'] = 'utf-8'
    env['PYTHONUTF8'] = '1'
    cmd = [PYTHON, '-m', 'pdfcli.main'] + args
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=timeout, env=env, cwd=ROOT)
        if r.returncode == 0:
            print(f"  OK  {desc}")
            passed += 1
        else:
            stderr = r.stderr.decode('utf-8', errors='replace') if r.stderr else ''
            err_msg = stderr.strip().split('\n')[-1] if stderr else 'unknown'
            print(f"  FAIL {desc}: {err_msg[:120]}")
            failed += 1
            errors.append((desc, err_msg[:200]))
    except subprocess.TimeoutExpired:
        print(f"  TIMEOUT {desc}")
        failed += 1
        errors.append((desc, 'timeout'))
    except Exception as e:
        print(f"  ERROR {desc}: {e}")
        failed += 1
        errors.append((desc, str(e)))


def out(name):
    """生成输出路径"""
    return os.path.join(TEST_OUT, name)


# ================================================================
# 一、基础文档结构操作（32项）
# ================================================================
print("\n=== 一、基础文档结构操作 (32项) ===")

# 1. merge
run_cmd(['doc', 'merge', '-i', INPUT_PDF, '-i', INPUT_PDF, '-o', out('01_merge.pdf')],
        '01. 多文件合并')

# 2. split-range
run_cmd(['doc', 'split-range', '-i', INPUT_PDF, '-o', TEST_OUT, '-r', '1-5'],
        '02. 按页码区间拆分')

# 3. split-each
run_cmd(['doc', 'split-each', '-i', INPUT_PDF, '-o', TEST_OUT, '-p', '3'],
        '03. 单页独立导出')

# 4. split-every
run_cmd(['doc', 'split-every', '-i', INPUT_PDF, '-o', TEST_OUT, '-n', '5'],
        '04. 每N页自动拆分')

# 5. split-odd-even
run_cmd(['doc', 'split-odd-even', '-i', INPUT_PDF, '-o', TEST_OUT, '--part', 'both'],
        '05. 奇偶页分离')

# 6. extract-pages
run_cmd(['doc', 'extract-pages', '-i', INPUT_PDF, '-o', out('06_extract.pdf'), '-p', '1,3,5'],
        '06. 提取指定页面')

# 7. delete-pages
run_cmd(['doc', 'delete-pages', '-i', INPUT_PDF, '-o', out('07_delete.pdf'), '-p', '2,4'],
        '07. 删除指定页码')

# 8. copy-pages
run_cmd(['doc', 'copy-pages', '-i', INPUT_PDF, '-o', out('08_copy.pdf'), '-p', '1', '--insert-at', '5'],
        '08. 页面复制插入')

# 9. move-pages
run_cmd(['doc', 'move-pages', '-i', INPUT_PDF, '-o', out('09_move.pdf'), '--from-page', '1', '--to-page', '10'],
        '09. 页面移动')

# 10. swap-pages
run_cmd(['doc', 'swap-pages', '-i', INPUT_PDF, '-o', out('10_swap.pdf'), '--page-a', '1', '--page-b', '10'],
        '10. 页面交换')

# 11. insert-blank
run_cmd(['doc', 'insert-blank', '-i', INPUT_PDF, '-o', out('11_blank.pdf'), '--at', '5'],
        '11. 插入空白页')

# 12. insert-pdf
run_cmd(['doc', 'insert-pdf', '-i', INPUT_PDF, '--insert', INPUT_PDF, '-o', out('12_insert.pdf'), '--at', '5'],
        '12. 插入外部PDF')

# 13. append
run_cmd(['doc', 'append', '-i', INPUT_PDF, '--append', INPUT_PDF, '-o', out('13_append.pdf')],
        '13. 追加PDF到末尾')

# 14. prepend
run_cmd(['doc', 'prepend', '-i', INPUT_PDF, '--prepend', INPUT_PDF, '-o', out('14_prepend.pdf')],
        '14. 前置PDF到开头')

# 15. replicate-pages
run_cmd(['doc', 'replicate-pages', '-i', INPUT_PDF, '-o', out('15_replicate.pdf'), '-n', '2'],
        '15. 页面复制N份')

# 16. clear-pages
run_cmd(['doc', 'clear-pages', '-i', INPUT_PDF, '-o', out('16_clear.pdf')],
        '16. 清空页面保留元数据')

# 17. interleave
run_cmd(['doc', 'interleave', '-i', INPUT_PDF, '-i', INPUT_PDF, '-o', out('17_interleave.pdf')],
        '17. 交错合并')

# 18. split-volumes
run_cmd(['doc', 'split-volumes', '-i', INPUT_PDF, '-o', TEST_OUT, '-n', '5'],
        '18. 分割为分卷')

# 19. extract-attachments
run_cmd(['doc', 'extract-attachments', '-i', INPUT_PDF, '-o', TEST_OUT],
        '19. 提取附件')

# 20. remove-attachments
run_cmd(['doc', 'remove-attachments', '-i', INPUT_PDF, '-o', out('20_no_attach.pdf')],
        '20. 移除附件')

# 21. add-attachments (需要一个附件文件)
# 创建临时附件
attach_file = os.path.join(TEST_OUT, 'attach_test.txt')
with open(attach_file, 'w') as f:
    f.write('test attachment')
run_cmd(['doc', 'add-attachments', '-i', INPUT_PDF, '--files', attach_file, '-o', out('21_add_attach.pdf')],
        '21. 添加附件')

# 22. copy-to-new
run_cmd(['doc', 'copy-to-new', '-i', INPUT_PDF, '-o', out('22_copy_new.pdf'), '-p', '1-3'],
        '22. 复制页面到新PDF')

# 23. reverse
run_cmd(['doc', 'reverse', '-i', INPUT_PDF, '-o', out('23_reverse.pdf')],
        '23. 页面反向排序')

# 24. split-bookmark (需要有书签的PDF)
run_cmd(['doc', 'split-bookmark', '-i', INPUT_PDF, '-o', TEST_OUT],
        '24. 按书签拆分 (需有书签PDF)')

# 25. split-chapters
run_cmd(['doc', 'split-chapters', '-i', INPUT_PDF, '-o', TEST_OUT],
        '25. 按章节拆分')

# 26. merge-unify-size
run_cmd(['doc', 'merge-unify-size', '-i', INPUT_PDF, '-i', INPUT_PDF, '-o', out('26_merge_size.pdf'), '--size', 'A4'],
        '26. 合并统一尺寸')

# 27. merge-unify-rotation
run_cmd(['doc', 'merge-unify-rotation', '-i', INPUT_PDF, '-i', INPUT_PDF, '-o', out('27_merge_rot.pdf'), '--rotation', '90'],
        '27. 合并统一旋转')

# 28. merge-remove-blank
run_cmd(['doc', 'merge-remove-blank', '-i', INPUT_PDF, '-i', INPUT_PDF, '-o', out('28_merge_no_blank.pdf')],
        '28. 合并去除空白页')

# 29. split-rename
run_cmd(['doc', 'split-rename', '-i', INPUT_PDF, '-o', TEST_OUT, '--template', '{name}_part_{num}'],
        '29. 拆分后重命名')

# 30. cross-extract
run_cmd(['doc', 'cross-extract', '-i', INPUT_PDF, '-i', INPUT_PDF, '-o', out('30_cross.pdf'), '-p', '1-3'],
        '30. 跨PDF抽取合并')

# 31. insert-separator
run_cmd(['doc', 'insert-separator', '-i', INPUT_PDF, '-o', out('31_sep.pdf'), '--after', '5', '--after', '10'],
        '31. 插入分隔页')

# 32. clean-blank
run_cmd(['doc', 'clean-blank', '-i', INPUT_PDF, '-o', out('32_clean.pdf')],
        '32. 清理空页')


# ================================================================
# 二、页面几何操作（32项）
# ================================================================
print("\n=== 二、页面几何操作 (32项) ===")

# 33. crop-top
run_cmd(['page', 'crop-top', '-i', INPUT_PDF, '-o', out('33_crop_top.pdf'), '--length', '1cm'],
        '33. 裁剪顶部')

# 34. crop-bottom
run_cmd(['page', 'crop-bottom', '-i', INPUT_PDF, '-o', out('34_crop_bottom.pdf'), '--length', '1cm'],
        '34. 裁剪底部1cm')

# 35. crop-left
run_cmd(['page', 'crop-left', '-i', INPUT_PDF, '-o', out('35_crop_left.pdf'), '--length', '5mm'],
        '35. 裁剪左侧')

# 36. crop-right
run_cmd(['page', 'crop-right', '-i', INPUT_PDF, '-o', out('36_crop_right.pdf'), '--length', '5mm'],
        '36. 裁剪右侧')

# 37. crop-equal
run_cmd(['page', 'crop-equal', '-i', INPUT_PDF, '-o', out('37_crop_equal.pdf'), '--length', '5mm'],
        '37. 四边等量裁剪')

# 38. crop-custom
run_cmd(['page', 'crop-custom', '-i', INPUT_PDF, '-o', out('38_crop_custom.pdf'), '--top', '1cm', '--bottom', '1cm', '--left', '5mm', '--right', '5mm'],
        '38. 自定义四边裁剪')

# 39. crop-auto
run_cmd(['page', 'crop-auto', '-i', INPUT_PDF, '-o', out('39_crop_auto.pdf')],
        '39. 自动裁白边')

# 40. crop-bleed
run_cmd(['page', 'crop-bleed', '-i', INPUT_PDF, '-o', out('40_crop_bleed.pdf'), '--bleed', '3mm'],
        '40. 裁切出血位')

# 42. crop-inside-rect
run_cmd(['page', 'crop-inside-rect', '-i', INPUT_PDF, '-o', out('42_crop_rect.pdf'), '--x', '50', '--y', '50', '--w', '400', '--h', '600'],
        '42. 局部矩形裁切')

# 43. crop-center
run_cmd(['page', 'crop-center', '-i', INPUT_PDF, '-o', out('43_crop_center.pdf')],
        '43. 裁切后居中')

# 44. crop-inverse
run_cmd(['page', 'crop-inverse', '-i', INPUT_PDF, '-o', out('44_crop_inverse.pdf'), '--x', '100', '--y', '100', '--w', '200', '--h', '200'],
        '44. 反向裁切')

# 45. crop-scan-border
run_cmd(['page', 'crop-scan-border', '-i', INPUT_PDF, '-o', out('45_crop_scan.pdf')],
        '45. 移除扫描黑边')

# 48. rotate-cw
run_cmd(['page', 'rotate-cw', '-i', INPUT_PDF, '-o', out('48_rot_cw.pdf')],
        '48. 顺时针旋转90')

# 49. rotate-ccw
run_cmd(['page', 'rotate-ccw', '-i', INPUT_PDF, '-o', out('49_rot_ccw.pdf')],
        '49. 逆时针旋转90')

# 50. rotate
run_cmd(['page', 'rotate', '-i', INPUT_PDF, '-o', out('50_rot_5deg.pdf'), '--deg', '5'],
        '50. 任意角度旋转5度')

# 51. flip-horizontal
run_cmd(['page', 'flip-horizontal', '-i', INPUT_PDF, '-o', out('51_flip_h.pdf')],
        '51. 水平翻转')

# 52. flip-vertical
run_cmd(['page', 'flip-vertical', '-i', INPUT_PDF, '-o', out('52_flip_v.pdf')],
        '52. 垂直翻转')

# 53. rotate-odd-even
run_cmd(['page', 'rotate-odd-even', '-i', INPUT_PDF, '-o', out('53_rot_oe.pdf'), '--odd-deg', '180', '--even-deg', '0'],
        '53. 奇偶页分别旋转')

# 54. rotate-pages
run_cmd(['page', 'rotate-pages', '-i', INPUT_PDF, '-o', out('54_rot_pages.pdf'), '-p', '1-5', '--deg', '90'],
        '54. 指定页码旋转')

# 57. resize
run_cmd(['page', 'resize', '-i', INPUT_PDF, '-o', out('57_resize_a4.pdf'), '--size', 'A4'],
        '57. 修改为A4尺寸')

# 58. resize custom
run_cmd(['page', 'resize', '-i', INPUT_PDF, '-o', out('58_resize_custom.pdf'), '--width', '500', '--height', '700'],
        '58. 自定义尺寸')

# 59. scale
run_cmd(['page', 'scale', '-i', INPUT_PDF, '-o', out('59_scale_80.pdf'), '--percent', '80'],
        '59. 缩放80%')

# 60. scale-fit
run_cmd(['page', 'scale-fit', '-i', INPUT_PDF, '-o', out('60_scale_fit.pdf')],
        '60. 内容适配页面')

# 61. scale-fill
run_cmd(['page', 'scale-fill', '-i', INPUT_PDF, '-o', out('61_scale_fill.pdf')],
        '61. 铺满页面')

# 62. add-margin-top
run_cmd(['page', 'add-margin-top', '-i', INPUT_PDF, '-o', out('62_margin_top.pdf'), '--length', '1cm'],
        '62. 增加顶部留白')

# 63. add-margin-bottom
run_cmd(['page', 'add-margin-bottom', '-i', INPUT_PDF, '-o', out('63_margin_bot.pdf'), '--length', '1cm'],
        '63. 增加底部留白')

# 64. add-margin-sides
run_cmd(['page', 'add-margin-sides', '-i', INPUT_PDF, '-o', out('64_margin_sides.pdf'), '--length', '1cm'],
        '64. 左右边距扩充')

# 65. add-margin-all
run_cmd(['page', 'add-margin-all', '-i', INPUT_PDF, '-o', out('65_margin_all.pdf'), '--length', '5mm'],
        '65. 四边增加留白')

# 66. shrink-center
run_cmd(['page', 'shrink-center', '-i', INPUT_PDF, '-o', out('66_shrink.pdf'), '--percent', '80'],
        '66. 缩小居中')

# 68. force-orientation
run_cmd(['page', 'force-orientation', '-i', INPUT_PDF, '-o', out('68_force_portrait.pdf'), '--orientation', 'portrait'],
        '68. 强制纵向')

# 69. swap-orientation
run_cmd(['page', 'swap-orientation', '-i', INPUT_PDF, '-o', out('69_swap_orient.pdf')],
        '69. 横竖转换')

# 73. set-dpi
run_cmd(['page', 'set-dpi', '-i', INPUT_PDF, '-o', out('73_set_dpi.pdf'), '--dpi', '150'],
        '73. 设置DPI')

# 74. set-box
run_cmd(['page', 'set-box', '-i', INPUT_PDF, '-o', out('74_set_box.pdf'), '--box-type', 'crop', '--value', '10,10,10,10'],
        '74. 设置页面盒')


# ================================================================
# 三、PDF↔图片互转（8项）
# ================================================================
print("\n=== 三、PDF↔图片互转 (8项) ===")

# 75. export-png
run_cmd(['image', 'export-png', '-i', INPUT_PDF, '-o', TEST_OUT, '--dpi', '100', '--pages', '1-2'],
        '75. 导出PNG')

# 76. export-jpg
run_cmd(['image', 'export-jpg', '-i', INPUT_PDF, '-o', TEST_OUT, '--quality', '80', '--dpi', '100', '--pages', '1'],
        '76. 导出JPG')

# 77. export-tiff
run_cmd(['image', 'export-tiff', '-i', INPUT_PDF, '-o', TEST_OUT, '--dpi', '100'],
        '77. 导出TIFF')

# 78. export-webp
run_cmd(['image', 'export-webp', '-i', INPUT_PDF, '-o', TEST_OUT, '--quality', '80'],
        '78. 导出WebP')

# 79. export-svg
run_cmd(['image', 'export-svg', '-i', INPUT_PDF, '-o', TEST_OUT, '--page', '1'],
        '79. 导出SVG')

# 90. export-thumbnail
run_cmd(['image', 'export-thumbnail', '-i', INPUT_PDF, '-o', TEST_OUT, '--max-size', '200'],
        '90. 导出缩略图')

# 210. extract-images
run_cmd(['image', 'extract-images', '-i', INPUT_PDF, '-o', TEST_OUT],
        '210. 提取内嵌图片')

# 91-101. to-pdf
img1 = os.path.join(TEST_OUT, 'test_page_1.png')
if os.path.exists(img1):
    run_cmd(['image', 'to-pdf', '-i', img1, '-i', img1, '-o', out('91_img2pdf.pdf'), '--fit'],
            '91. 图片合并PDF')
else:
    print("  SKIP 91. 图片合并PDF (需要先生成图片)")
    skipped += 1


# ================================================================
# 四、文字OCR格式转换（14项）
# ================================================================
print("\n=== 四、文字OCR格式转换 (14项) ===")

# 103/112. to-txt
run_cmd(['text', 'to-txt', '-i', INPUT_PDF, '-o', out('103_to_txt.txt')],
        '103. PDF转TXT')

# 107. to-md
run_cmd(['text', 'to-md', '-i', INPUT_PDF, '-o', out('107_to_md.md')],
        '107. PDF转Markdown')

# 108. to-html
run_cmd(['text', 'to-html', '-i', INPUT_PDF, '-o', out('108_to_html.html')],
        '108. PDF转HTML')

# 109. to-csv
run_cmd(['text', 'to-csv', '-i', INPUT_PDF, '-o', out('109_to_csv.csv')],
        '109. PDF转CSV')

# 102. to-docx (需要LibreOffice)
run_cmd(['text', 'to-docx', '-i', INPUT_PDF, '-o', out('102_to_docx.docx')],
        '102. PDF转DOCX (需LibreOffice)')

# 105. to-xlsx
run_cmd(['text', 'to-xlsx', '-i', INPUT_PDF, '-o', out('105_to_xlsx.xlsx')],
        '105. PDF转XLSX')

# 106. to-pptx
run_cmd(['text', 'to-pptx', '-i', INPUT_PDF, '-o', out('106_to_pptx.pptx')],
        '106. PDF转PPTX')

# 104. to-rtf
run_cmd(['text', 'to-rtf', '-i', INPUT_PDF, '-o', out('104_to_rtf.rtf')],
        '104. PDF转RTF')

# 119. search-text
run_cmd(['text', 'search-text', '-i', INPUT_PDF, '--keyword', '扫描'],
        '119. 搜索文字')

# 120. replace-text
run_cmd(['text', 'replace-text', '-i', INPUT_PDF, '-o', out('120_replace.pdf'), '--find', 'test', '--replace', 'TEST'],
        '120. 替换文字')

# 121. extract-links
run_cmd(['text', 'extract-links', '-i', INPUT_PDF, '-o', out('121_links.txt')],
        '121. 提取超链接')

# 122. remove-links
run_cmd(['text', 'remove-links', '-i', INPUT_PDF, '-o', out('122_no_links.pdf')],
        '122. 删除超链接')

# 117. embed-fonts
run_cmd(['text', 'embed-fonts', '-i', INPUT_PDF, '-o', out('117_embed_fonts.pdf')],
        '117. 嵌入字体')

# OCR (需要tesseract，可能跳过)
run_cmd(['text', 'ocr', '-i', INPUT_PDF, '-o', out('110_ocr.pdf'), '--lang', 'chi_sim+eng', '--dpi', '150'],
        '110. OCR识别', timeout=120)


# ================================================================
# 五、批注水印图章（11项）
# ================================================================
print("\n=== 五、批注水印图章 (11项) ===")

# 127. watermark-text
run_cmd(['annotate', 'watermark-text', '-i', INPUT_PDF, '-o', out('127_wm_text.pdf'), '--text', '机密文件', '--opacity', '0.3', '--angle', '45'],
        '127. 文字水印')

# 128. watermark-image (需要水印图片)
if os.path.exists(img1):
    run_cmd(['annotate', 'watermark-image', '-i', INPUT_PDF, '-o', out('128_wm_img.pdf'), '--image', img1, '--opacity', '0.3'],
            '128. 图片水印')
else:
    print("  SKIP 128. 图片水印 (需要水印图片)")
    skipped += 1

# 130. header
run_cmd(['annotate', 'header', '-i', INPUT_PDF, '-o', out('130_header.pdf'), '--text', '{file} - 第{page}页'],
        '130. 页眉')

# 131. footer
run_cmd(['annotate', 'footer', '-i', INPUT_PDF, '-o', out('131_footer.pdf'), '--text', '机密文件 - {date}'],
        '131. 页脚')

# 132. pagenum
run_cmd(['annotate', 'pagenum', '-i', INPUT_PDF, '-o', out('132_pagenum.pdf'), '--start', '1', '--position', 'bottom-center'],
        '132. 自动页码')

# 135. remove-watermark
run_cmd(['annotate', 'remove-watermark', '-i', INPUT_PDF, '-o', out('135_no_wm.pdf')],
        '135. 删除水印')

# 136. remove-annotations
run_cmd(['annotate', 'remove-annotations', '-i', INPUT_PDF, '-o', out('136_no_annot.pdf')],
        '136. 删除批注')

# 137. extract-annotations
run_cmd(['annotate', 'extract-annotations', '-i', INPUT_PDF, '-o', out('137_annot.txt')],
        '137. 提取批注')

# 138. highlight-keywords
run_cmd(['annotate', 'highlight-keywords', '-i', INPUT_PDF, '-o', out('138_highlight.pdf'), '--keywords', '扫描,文档'],
        '138. 关键词高亮')

# 141. stamp-text
run_cmd(['annotate', 'stamp-text', '-i', INPUT_PDF, '-o', out('141_stamp.pdf'), '--text', '草稿', '--color', 'red'],
        '141. 文字图章')

# 134. stamp (需要图章图片)
if os.path.exists(img1):
    run_cmd(['annotate', 'stamp', '-i', INPUT_PDF, '-o', out('134_stamp_img.pdf'), '--image', img1, '--position', 'bottom-right'],
            '134. 图片图章')
else:
    print("  SKIP 134. 图片图章 (需要图章图片)")
    skipped += 1


# ================================================================
# 六、安全加密权限签名（9项）
# ================================================================
print("\n=== 六、安全加密权限签名 (9项) ===")

# 151. encrypt
run_cmd(['security', 'encrypt', '-i', INPUT_PDF, '-o', out('151_encrypt.pdf'), '--user-pwd', '1234', '--owner-pwd', '5678'],
        '151. PDF加密')

# 153. decrypt
enc_file = os.path.join(TEST_OUT, '151_encrypt.pdf')
if os.path.exists(enc_file):
    run_cmd(['security', 'decrypt', '-i', enc_file, '-o', out('153_decrypt.pdf'), '--password', '1234'],
            '153. PDF解密')
else:
    print("  SKIP 153. PDF解密 (加密文件不存在)")
    skipped += 1

# 154. set-permissions
run_cmd(['security', 'set-permissions', '-i', INPUT_PDF, '-o', out('154_perms.pdf'), '--owner-pwd', 'owner', '--no-print', '--no-copy'],
        '154. 设置权限')

# 156. remove-metadata
run_cmd(['security', 'remove-metadata', '-i', INPUT_PDF, '-o', out('156_no_meta.pdf')],
        '156. 移除元数据')

# 158. redact-text
run_cmd(['security', 'redact-text', '-i', INPUT_PDF, '-o', out('158_redact.pdf'), '--keywords', '扫描'],
        '158. 涂黑敏感文字')

# 171. read-only
run_cmd(['security', 'read-only', '-i', INPUT_PDF, '-o', out('171_readonly.pdf'), '--password', 'admin'],
        '171. 只读保护')

# 178. flatten
run_cmd(['security', 'flatten', '-i', INPUT_PDF, '-o', out('178_flatten.pdf')],
        '178. 扁平化PDF')

# 160. sign (需要证书，可能跳过)
# 跳过数字签名测试（需要证书文件）
print("  SKIP 160. 数字签名 (需要证书文件)")
skipped += 1

# 162. verify-sign
print("  SKIP 162. 验证签名 (需要签名PDF)")
skipped += 1


# ================================================================
# 七、压缩优化（5项）
# ================================================================
print("\n=== 七、压缩优化 (5项) ===")

# 172-175. compress
run_cmd(['optimize', 'compress', '-i', INPUT_PDF, '-o', out('172_compress.pdf'), '--quality', 'medium'],
        '172. PDF压缩')

# 176. reduce-images
run_cmd(['optimize', 'reduce-images', '-i', INPUT_PDF, '-o', out('176_reduce_img.pdf'), '--max-dpi', '150'],
        '176. 降低图片分辨率')

# 180. grayscale
run_cmd(['optimize', 'grayscale', '-i', INPUT_PDF, '-o', out('180_gray.pdf')],
        '180. 转灰度')

# 185. linearize
run_cmd(['optimize', 'linearize', '-i', INPUT_PDF, '-o', out('185_linear.pdf')],
        '185. 线性化优化')

# 186. repair
run_cmd(['optimize', 'repair', '-i', INPUT_PDF, '-o', out('186_repair.pdf')],
        '186. 修复PDF')


# ================================================================
# 八、书签元数据表单（10项）
# ================================================================
print("\n=== 八、书签元数据表单 (10项) ===")

# 191. remove-bookmarks
run_cmd(['meta', 'remove-bookmarks', '-i', INPUT_PDF, '-o', out('191_no_bm.pdf')],
        '191. 删除书签')

# 192. export-bookmarks
run_cmd(['meta', 'export-bookmarks', '-i', INPUT_PDF, '-o', out('192_bm.txt')],
        '192. 导出书签')

# 193. set-metadata
run_cmd(['meta', 'set-metadata', '-i', INPUT_PDF, '-o', out('193_meta.pdf'), '--title', '测试标题', '--author', 'PDFCLI'],
        '193. 修改元数据')

# 195. clear-metadata
run_cmd(['meta', 'clear-metadata', '-i', INPUT_PDF, '-o', out('195_no_meta.pdf')],
        '195. 清除元数据')

# 204. export-toc
run_cmd(['meta', 'export-toc', '-i', INPUT_PDF, '-o', out('204_toc.md')],
        '204. 导出目录树')

# 207. info
run_cmd(['meta', 'info', '-i', INPUT_PDF],
        '207. PDF统计报告')

# 208. detect
run_cmd(['meta', 'detect', '-i', INPUT_PDF],
        '208. 检测PDF类型')

# 190. add-bookmarks (创建书签文件)
bm_file = os.path.join(TEST_OUT, 'bookmarks.txt')
with open(bm_file, 'w', encoding='utf-8') as f:
    f.write("第一章\t1\n  1.1节\t2\n  1.2节\t5\n第二章\t10\n")
run_cmd(['meta', 'add-bookmarks', '-i', INPUT_PDF, '-o', out('190_bm.pdf'), '--file', bm_file],
        '190. 导入书签')

# 198. flatten-form
run_cmd(['meta', 'flatten-form', '-i', INPUT_PDF, '-o', out('198_flat_form.pdf')],
        '198. 扁平化表单')


# ================================================================
# 九、批量高级功能（8项）
# ================================================================
print("\n=== 九、批量高级功能 (8项) ===")

# 214. booklet
run_cmd(['batch', 'booklet', '-i', INPUT_PDF, '-o', out('214_booklet.pdf')],
        '214. 骑马钉小册子')

# 215. split-booklet
run_cmd(['batch', 'split-booklet', '-i', INPUT_PDF, '-o', out('215_split_book.pdf')],
        '215. 拆分小册子')

# 222. compare
run_cmd(['batch', 'compare', '-a', INPUT_PDF, '-b', INPUT_PDF],
        '222. 对比PDF差异')

# 218. convert-version
run_cmd(['batch', 'convert-version', '-i', INPUT_PDF, '-o', out('218_v14.pdf'), '--version', '1.4'],
        '218. 转换PDF版本')

# 216. qrcode
run_cmd(['batch', 'qrcode', '-i', INPUT_PDF, '-o', out('216_qr.pdf'), '--url', 'https://example.com'],
        '216. 添加二维码')

# 213. prepress-report
run_cmd(['batch', 'prepress-report', '-i', INPUT_PDF],
        '213. 印刷预飞报告')

# 217. page-info
run_cmd(['batch', 'page-info', '-i', INPUT_PDF, '-o', out('217_page_info.csv')],
        '217. 页面参数CSV')

# 206. batch process (创建批处理脚本)
batch_script = os.path.join(TEST_OUT, 'batch_task.txt')
with open(batch_script, 'w', encoding='utf-8') as f:
    f.write("page crop-bottom --length 5mm\n")
    f.write("page rotate-cw\n")
# 批处理需要目录，单独测试
print("  SKIP 206. 批处理 (需要独立目录测试)")
skipped += 1


# ================================================================
# 汇总
# ================================================================
print("\n" + "=" * 60)
print(f"测试完成!")
print(f"  通过: {passed}")
print(f"  失败: {failed}")
print(f"  跳过: {skipped}")
print(f"  总计: {passed + failed + skipped}")
print("=" * 60)

if errors:
    print("\n失败详情:")
    for desc, err in errors:
        print(f"  {desc}: {err}")

# 清理临时文件
print(f"\n测试输出目录: {TEST_OUT}")
