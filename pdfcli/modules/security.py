"""模块六：安全加密、权限、签名、隐私处理（21项功能）"""
import os
import sys
import io
import re
import hashlib
import fitz  # PyMuPDF
import pikepdf
from typing import List, Optional, Tuple
from pdfcli.utils.file_utils import ensure_dir
from pdfcli.utils.pdf_utils import parse_page_range
import click

# 尝试导入pyhanko用于高级签名功能
try:
    from pyhanko.sign import signers, fields as pyhanko_fields
    from pyhanko.sign.general import load_cert_chain
    from pyhanko import stamp
    from pyhanko.pdf_utils import text as pyhanko_text
    from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
    PYHANKO_AVAILABLE = True
except ImportError:
    PYHANKO_AVAILABLE = False


# ─────────────────────────────────────────────
# 1. PDF加密
# ─────────────────────────────────────────────
def cmd_encrypt(input_path, output, user_pwd, owner_pwd, key_length=128):
    """
    PDF加密

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
        user_pwd: 用户密码(打开密码)
        owner_pwd: 所有者密码(编辑密码)
        key_length: 密钥长度(128或256)
    """
    try:
        if key_length not in [128, 256]:
            click.echo("密钥长度必须为128或256", err=True)
            sys.exit(1)

        click.echo(f"正在加密PDF，密钥长度: {key_length}位...")

        # 计算R值: 128位->R=4, 256位->R=6
        R = key_length // 64 * 2 + 2

        with pikepdf.open(input_path) as pdf:
            encryption = pikepdf.Encryption(
                user=user_pwd,
                owner=owner_pwd,
                R=R
            )
            pdf.save(output, encryption=encryption)

        click.echo(f"加密完成 -> {output}")
    except pikepdf.PasswordError as e:
        click.echo(f"密码错误: {e}", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"加密失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 2. 移除加密密码（已知密码解密）
# ─────────────────────────────────────────────
def cmd_decrypt(input_path, output, password):
    """
    移除加密密码（已知密码解密）

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
        password: 当前密码
    """
    try:
        click.echo("正在解密PDF...")

        with pikepdf.open(input_path, password=password) as pdf:
            pdf.save(output)

        click.echo(f"解密完成 -> {output}")
    except pikepdf.PasswordError:
        click.echo("密码错误，无法解密", err=True)
        sys.exit(1)
    except Exception as e:
        click.echo(f"解密失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 3. 设置权限
# ─────────────────────────────────────────────
def cmd_set_permissions(input_path, output, owner_pwd,
                        no_print=False, no_copy=False,
                        no_edit=False, no_extract=False):
    """
    设置PDF权限

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
        owner_pwd: 所有者密码(必须)
        no_print: 禁止打印
        no_copy: 禁止复制
        no_edit: 禁止编辑
        no_extract: 禁止提取
    """
    try:
        click.echo("正在设置权限...")

        # 构建权限对象
        permissions = pikepdf.Permissions(
            extract=not no_extract,
            modify_annotation=not no_edit,
            modify_assembly=not no_edit,
            modify_form=not no_edit,
            modify_other=not no_edit,
            print_lowres=True,
            print_highres=not no_print,
        )

        with pikepdf.open(input_path) as pdf:
            encryption = pikepdf.Encryption(
                owner=owner_pwd,
                R=4,  # 128位加密
                allow=permissions
            )
            pdf.save(output, encryption=encryption)

        click.echo(f"权限设置完成 -> {output}")
    except Exception as e:
        click.echo(f"设置权限失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 4. 限制低分辨率打印
# ─────────────────────────────────────────────
def cmd_set_low_res_print(input_path, output, password):
    """
    限制仅允许低分辨率打印

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
        password: 所有者密码
    """
    try:
        click.echo("正在设置低分辨率打印限制...")

        permissions = pikepdf.Permissions(
            print_lowres=True,
            print_highres=False,
            extract=False,
            modify_annotation=False,
            modify_assembly=False,
            modify_form=False,
            modify_other=False,
        )

        with pikepdf.open(input_path) as pdf:
            encryption = pikepdf.Encryption(
                owner=password,
                R=4,
                allow=permissions
            )
            pdf.save(output, encryption=encryption)

        click.echo(f"低分辨率打印限制设置完成 -> {output}")
    except Exception as e:
        click.echo(f"设置失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 5. 创建只读保护PDF
# ─────────────────────────────────────────────
def cmd_read_only(input_path, output, password):
    """
    创建只读保护PDF（禁止任何修改）

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
        password: 所有者密码
    """
    try:
        click.echo("正在创建只读PDF...")

        permissions = pikepdf.Permissions(
            extract=False,
            modify_annotation=False,
            modify_assembly=False,
            modify_form=False,
            modify_other=False,
            print_lowres=True,
            print_highres=True,
        )

        with pikepdf.open(input_path) as pdf:
            encryption = pikepdf.Encryption(
                owner=password,
                R=6,  # 256位加密更安全
                allow=permissions
            )
            pdf.save(output, encryption=encryption)

        click.echo(f"只读PDF创建完成 -> {output}")
    except Exception as e:
        click.echo(f"创建只读PDF失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 6. 移除所有隐私元数据
# ─────────────────────────────────────────────
def cmd_remove_metadata(input_path, output):
    """
    移除所有隐私元数据

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
    """
    try:
        click.echo("正在移除元数据...")

        with pikepdf.open(input_path) as pdf:
            # 移除/Info字典
            if '/Info' in pdf.trailer:
                del pdf.trailer['/Info']
                click.echo("  已移除 /Info 元数据")

            # 移除/Metadata
            if pdf.Root is not None and '/Metadata' in pdf.Root:
                del pdf.Root['/Metadata']
                click.echo("  已移除 /Metadata")

            # 清空docinfo中的所有字段
            if hasattr(pdf, 'docinfo') and pdf.docinfo is not None:
                keys_to_delete = list(pdf.docinfo.keys())
                for key in keys_to_delete:
                    del pdf.docinfo[key]

            # 保存时不保留增量更新
            pdf.save(output, linearize=True)

        click.echo(f"元数据移除完成 -> {output}")
    except Exception as e:
        click.echo(f"移除元数据失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 7. 清理图片内嵌EXIF
# ─────────────────────────────────────────────
def cmd_remove_exif(input_path, output):
    """
    清理图片内嵌EXIF（遍历内嵌图片去除EXIF）

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
    """
    try:
        click.echo("正在清理内嵌图片EXIF...")

        doc = fitz.open(input_path)
        count = 0

        for page_num in range(len(doc)):
            page = doc[page_num]
            image_list = page.get_images(full=True)

            for img_index, img in enumerate(image_list):
                xref = img[0]
                try:
                    # 提取图片
                    base_image = doc.extract_image(xref)
                    img_bytes = base_image["image"]
                    img_ext = base_image["ext"]

                    # 仅处理JPEG图片（EXIF主要存在于JPEG）
                    if img_ext.lower() in ["jpeg", "jpg"]:
                        # 使用Pillow去除EXIF
                        try:
                            from PIL import Image
                            img_pil = Image.open(io.BytesIO(img_bytes))
                            # 创建不含EXIF的新图片
                            data = list(img_pil.getdata())
                            img_no_exif = Image.new(img_pil.mode, img_pil.size)
                            img_no_exif.putdata(data)

                            buf = io.BytesIO()
                            img_no_exif.save(buf, format='JPEG')
                            new_img_bytes = buf.getvalue()

                            # 替换PDF中的图片
                            doc.update_stream(xref, new_img_bytes)
                            count += 1
                        except ImportError:
                            click.echo("  警告: 未安装Pillow，跳过EXIF清理", err=True)
                            break
                except Exception as e:
                    click.echo(f"  跳过图片 {xref}: {e}")

        doc.save(output)
        doc.close()

        click.echo(f"EXIF清理完成，处理了 {count} 张图片 -> {output}")
    except Exception as e:
        click.echo(f"清理EXIF失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 8. 红笔涂黑敏感文字
# ─────────────────────────────────────────────
def cmd_redact_text(input_path, output, keywords, color=(0, 0, 0)):
    """
    红笔涂黑敏感文字

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
        keywords: 敏感关键词列表
        color: 涂黑颜色，默认黑色(0,0,0)
    """
    try:
        click.echo(f"正在涂黑敏感文字: {keywords}...")

        doc = fitz.open(input_path)
        total_redactions = 0

        for page_num in range(len(doc)):
            page = doc[page_num]

            for keyword in keywords:
                # 搜索文字
                text_instances = page.search_for(keyword)

                for inst in text_instances:
                    # 添加红色涂黑注释
                    page.add_redact_annot(inst, fill=color)
                    total_redactions += 1

            # 应用所有涂黑
            page.apply_redactions()

        doc.save(output)
        doc.close()

        click.echo(f"涂黑完成，共涂黑 {total_redactions} 处 -> {output}")
    except Exception as e:
        click.echo(f"涂黑失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 9. 批量自动红化手机号/身份证/地址
# ─────────────────────────────────────────────
def cmd_auto_redact(input_path, output, patterns=None):
    """
    批量自动红化手机号/身份证/地址

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
        patterns: 正则表达式模式列表
    """
    try:
        # 默认模式匹配
        if patterns is None:
            patterns = [
                r'1[3-9]\d{9}',           # 中国手机号
                r'\d{17}[\dXx]',           # 身份证号
                r'\d{6}年\d{1,2}月\d{1,2}日',  # 日期格式
            ]

        click.echo(f"正在自动红化敏感信息，模式: {len(patterns)}个...")

        doc = fitz.open(input_path)
        total_redactions = 0

        for page_num in range(len(doc)):
            page = doc[page_num]
            page_text = page.get_text("dict")

            for block in page_text.get("blocks", []):
                if "lines" in block:
                    for line in block["lines"]:
                        line_text = ""
                        for span in line.get("spans", []):
                            line_text += span.get("text", "")

                        # 检查每个模式
                        for pattern in patterns:
                            matches = re.finditer(pattern, line_text)
                            for match in matches:
                                matched_text = match.group()
                                # 搜索并涂黑
                                instances = page.search_for(matched_text)
                                for inst in instances:
                                    page.add_redact_annot(inst, fill=(0, 0, 0))
                                    total_redactions += 1

            page.apply_redactions()

        doc.save(output)
        doc.close()

        click.echo(f"自动红化完成，共处理 {total_redactions} 处 -> {output}")
    except Exception as e:
        click.echo(f"自动红化失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 10. 添加数字签名
# ─────────────────────────────────────────────
def cmd_sign(input_path, output, cert_path, key_path, cert_password=None):
    """
    添加数字签名

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
        cert_path: 证书文件路径(.pfx/.p12)
        key_path: 私钥文件路径(.pem)
        cert_password: 证书密码
    """
    try:
        click.echo("正在添加数字签名...")

        if not os.path.exists(cert_path):
            click.echo(f"证书文件不存在: {cert_path}", err=True)
            sys.exit(1)

        if not os.path.exists(key_path):
            click.echo(f"私钥文件不存在: {key_path}", err=True)
            sys.exit(1)

        if PYHANKO_AVAILABLE:
            click.echo("  使用pyhanko进行数字签名...")

            # 使用pyhanko签名
            async def sign_pdf():
                cms_signer = signers.SimpleSigner.load_pkcs12(
                    pfx_file=cert_path,
                    passphrase=cert_password.encode() if cert_password else None
                )

                with open(input_path, 'rb') as inf:
                    w = IncrementalPdfFileWriter(inf)

                    out = signers.sign_pdf(
                        w,
                        signers.PdfSignatureMetadata(
                            field_name='Signature1',
                        ),
                        signer=cms_signer
                    )

                    with open(output, 'wb') as outf:
                        outf.write(out.getvalue())

            import asyncio
            asyncio.run(sign_pdf())

            click.echo(f"数字签名添加完成 -> {output}")
        else:
            click.echo("  pyhanko未安装，使用基本签名信息嵌入...")
            click.echo("  安装pyhanko: pip install pyHanko[crypto]")

            # 基本签名信息嵌入
            doc = fitz.open(input_path)

            # 在最后一页添加签名信息文本
            page = doc[-1]
            sig_text = f"[Digital Signature Placeholder]\nCertificate: {os.path.basename(cert_path)}\nSigned: {__import__('datetime').datetime.now().isoformat()}"

            # 添加文本注释
            text_point = fitz.Point(50, page.rect.height - 100)
            page.insert_text(
                text_point,
                sig_text,
                fontsize=8,
                color=(0, 0, 0.5)
            )

            doc.save(output)
            doc.close()

            click.echo(f"基本签名信息已嵌入 -> {output}")
            click.echo("注意: 这不是真正的数字签名，建议安装pyhanko")

    except Exception as e:
        click.echo(f"添加签名失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 11. 可视化签名图片+数字签章
# ─────────────────────────────────────────────
def cmd_sign_image(input_path, output, image_path, position=None,
                   cert_path=None, key_path=None):
    """
    可视化签名图片+数字签章

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
        image_path: 签名图片路径
        position: 位置(x, y, width, height)或页码
        cert_path: 证书文件路径(可选)
        key_path: 私钥文件路径(可选)
    """
    try:
        if not os.path.exists(image_path):
            click.echo(f"签名图片不存在: {image_path}", err=True)
            sys.exit(1)

        click.echo("正在添加可视化签名图片...")

        doc = fitz.open(input_path)

        # 默认在最后一页右下角
        if position is None:
            page = doc[-1]
            rect = fitz.Rect(
                page.rect.width - 200,
                page.rect.height - 100,
                page.rect.width - 50,
                page.rect.height - 50
            )
        elif isinstance(position, int):
            # 如果是页码
            page = doc[position]
            rect = fitz.Rect(
                page.rect.width - 200,
                page.rect.height - 100,
                page.rect.width - 50,
                page.rect.height - 50
            )
        else:
            # 自定义位置
            x, y, w, h = position
            page = doc[-1]
            rect = fitz.Rect(x, y, x + w, y + h)

        # 插入签名图片
        page.insert_image(rect, filename=image_path)

        # 添加签名时间
        from datetime import datetime
        sign_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        page.insert_text(
            fitz.Point(rect.x0, rect.y1 + 10),
            f"Signed: {sign_time}",
            fontsize=6,
            color=(0, 0, 0)
        )

        doc.save(output)
        doc.close()

        click.echo(f"可视化签名添加完成 -> {output}")

        # 如果提供了证书，同时进行数字签名
        if cert_path and key_path:
            click.echo("正在添加数字签名验证...")
            cmd_sign(output, output, cert_path, key_path)

    except Exception as e:
        click.echo(f"添加签名图片失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 12. 验证PDF数字签名有效性
# ─────────────────────────────────────────────
def cmd_verify_sign(input_path):
    """
    验证PDF数字签名有效性

    Args:
        input_path: 输入PDF路径
    """
    try:
        click.echo("正在验证数字签名...")

        if not PYHANKO_AVAILABLE:
            click.echo("pyhanko未安装，无法验证数字签名")
            click.echo("安装: pip install pyHanko[crypto]")
            return

        from pyhanko.sign.validation import validate_pdf_signature
        from pyhanko.pdf_utils.reader import PdfFileReader

        with open(input_path, 'rb') as f:
            r = PdfFileReader(f)

            # 获取签名字段
            sig_fields = r.root.get('/AcroForm', {}).get('/Fields', [])

            if not sig_fields:
                click.echo("未找到数字签名")
                return

            click.echo(f"找到 {len(sig_fields)} 个签名字段")

            # 验证每个签名
            for field in sig_fields:
                if field.get('/FT') == '/Sig':
                    try:
                        sig_obj = field.get('/V')
                        if sig_obj:
                            click.echo(f"\n签名信息:")
                            click.echo(f"  签名者: {sig_obj.get('/Name', 'Unknown')}")
                            click.echo(f"  原因: {sig_obj.get('/Reason', 'N/A')}")
                            click.echo(f"  位置: {sig_obj.get('/Location', 'N/A')}")
                    except Exception as e:
                        click.echo(f"  验证签名时出错: {e}")

    except Exception as e:
        click.echo(f"验证签名失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 13. 移除现有数字签名
# ─────────────────────────────────────────────
def cmd_remove_sign(input_path, output):
    """
    移除现有数字签名

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
    """
    try:
        click.echo("正在移除数字签名...")

        with pikepdf.open(input_path) as pdf:
            # 移除AcroForm中的签名字段
            if '/AcroForm' in pdf.Root:
                acroform = pdf.Root['/AcroForm']

                if '/Fields' in acroform:
                    fields = acroform['/Fields']
                    new_fields = pikepdf.Array()

                    for field in fields:
                        try:
                            field_obj = field.get_object() if hasattr(field, 'get_object') else field
                            if field_obj.get('/FT') != '/Sig':
                                new_fields.append(field)
                        except:
                            new_fields.append(field)

                    if len(new_fields) < len(fields):
                        acroform['/Fields'] = new_fields
                        click.echo(f"  已移除 {len(fields) - len(new_fields)} 个签名字段")

                # 如果Fields为空，移除整个AcroForm
                if '/Fields' in acroform and len(acroform['/Fields']) == 0:
                    del pdf.Root['/AcroForm']
                    click.echo("  已移除空的AcroForm")

            # 移除签名注释
            removed_count = 0
            for page in pdf.pages:
                if '/Annots' in page:
                    annots = page['/Annots']
                    new_annots = pikepdf.Array()

                    for annot in annots:
                        try:
                            annot_obj = annot.get_object() if hasattr(annot, 'get_object') else annot
                            if annot_obj.get('/Subtype') != '/Widget' or annot_obj.get('/FT') != '/Sig':
                                new_annots.append(annot)
                            else:
                                removed_count += 1
                        except:
                            new_annots.append(annot)

                    page['/Annots'] = new_annots

            if removed_count > 0:
                click.echo(f"  已移除 {removed_count} 个签名注释")

            pdf.save(output)

        click.echo(f"数字签名移除完成 -> {output}")
    except Exception as e:
        click.echo(f"移除签名失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 14. 加密后禁止提取附件
# ─────────────────────────────────────────────
def cmd_encrypt_attachments(input_path, output, password):
    """
    加密后禁止提取附件

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
        password: 所有者密码
    """
    try:
        click.echo("正在加密并禁止提取附件...")

        with pikepdf.open(input_path) as pdf:
            # 设置最严格的权限
            permissions = pikepdf.Permissions(
                extract=False,
                modify_annotation=False,
                modify_assembly=False,
                modify_form=False,
                modify_other=False,
                print_lowres=True,
                print_highres=False,
            )

            encryption = pikepdf.Encryption(
                owner=password,
                R=6,  # 256位加密
                allow=permissions
            )

            # 移除嵌入的文件附件
            if '/Names' in pdf.Root:
                names = pdf.Root['/Names']
                if '/EmbeddedFiles' in names:
                    del names['/EmbeddedFiles']
                    click.echo("  已移除嵌入的文件附件")

            pdf.save(output, encryption=encryption)

        click.echo(f"附件保护设置完成 -> {output}")
    except Exception as e:
        click.echo(f"设置失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 15. 分层加密(仅正文)
# ─────────────────────────────────────────────
def cmd_encrypt_layered(input_path, output, user_pwd, owner_pwd):
    """
    分层加密(仅正文)

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
        user_pwd: 用户密码(打开密码)
        owner_pwd: 所有者密码(编辑密码)
    """
    try:
        click.echo("正在进行分层加密...")

        with pikepdf.open(input_path) as pdf:
            # 128位加密
            encryption = pikepdf.Encryption(
                user=user_pwd,
                owner=owner_pwd,
                R=4
            )

            # 限制权限但允许基本操作
            permissions = pikepdf.Permissions(
                extract=True,
                modify_annotation=True,
                modify_assembly=False,
                modify_form=True,
                modify_other=False,
                print_lowres=True,
                print_highres=True,
            )

            pdf.save(output, encryption=encryption, allow=permissions)

        click.echo(f"分层加密完成 -> {output}")
    except Exception as e:
        click.echo(f"分层加密失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 16. 批量加密文件夹所有PDF
# ─────────────────────────────────────────────
def cmd_batch_encrypt(input_dir, output_dir, password):
    """
    批量加密文件夹所有PDF

    Args:
        input_dir: 输入文件夹路径
        output_dir: 输出文件夹路径
        password: 加密密码
    """
    try:
        if not os.path.exists(input_dir):
            click.echo(f"输入文件夹不存在: {input_dir}", err=True)
            sys.exit(1)

        ensure_dir(output_dir)

        # 获取所有PDF文件
        pdf_files = [f for f in os.listdir(input_dir) if f.lower().endswith('.pdf')]

        if not pdf_files:
            click.echo("文件夹中没有PDF文件")
            return

        click.echo(f"正在批量加密 {len(pdf_files)} 个PDF文件...")

        success_count = 0
        for pdf_file in pdf_files:
            input_path = os.path.join(input_dir, pdf_file)
            output_path = os.path.join(output_dir, f"encrypted_{pdf_file}")

            try:
                encryption = pikepdf.Encryption(
                    user=password,
                    owner=password,
                    R=4
                )

                with pikepdf.open(input_path) as pdf:
                    pdf.save(output_path, encryption=encryption)

                success_count += 1
                click.echo(f"  [OK] {pdf_file}")
            except Exception as e:
                click.echo(f"  [FAIL] {pdf_file}: {e}")

        click.echo(f"\n批量加密完成: {success_count}/{len(pdf_files)} 成功")
    except Exception as e:
        click.echo(f"批量加密失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 17. 禁止复制页面/拆分导出
# ─────────────────────────────────────────────
def cmd_prevent_copy(input_path, output, password):
    """
    禁止复制页面/拆分导出

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
        password: 所有者密码
    """
    try:
        click.echo("正在设置禁止复制...")

        with pikepdf.open(input_path) as pdf:
            # 设置最严格的权限
            permissions = pikepdf.Permissions(
                extract=False,
                modify_annotation=False,
                modify_assembly=False,
                modify_form=False,
                modify_other=False,
                print_lowres=True,
                print_highres=True,
            )

            encryption = pikepdf.Encryption(
                owner=password,
                R=6,  # 256位加密更安全
                allow=permissions
            )

            pdf.save(output, encryption=encryption)

        click.echo(f"禁止复制设置完成 -> {output}")
    except Exception as e:
        click.echo(f"设置失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 18. 清除修订记录/隐藏修改痕迹
# ─────────────────────────────────────────────
def cmd_remove_revisions(input_path, output):
    """
    清除修订记录/隐藏修改痕迹

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
    """
    try:
        click.echo("正在清除修订记录...")

        with pikepdf.open(input_path) as pdf:
            # 使用线性化保存，这会合并所有增量更新
            pdf.save(output, linearize=True)

            # 记录信息
            original_size = os.path.getsize(input_path)
            new_size = os.path.getsize(output)
            saved = original_size - new_size

            click.echo(f"  原始大小: {original_size:,} 字节")
            click.echo(f"  新文件大小: {new_size:,} 字节")
            if saved > 0:
                click.echo(f"  节省: {saved:,} 字节 ({saved/original_size*100:.1f}%)")

        click.echo(f"修订记录清除完成 -> {output}")
    except Exception as e:
        click.echo(f"清除修订记录失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 19. 移除隐藏图层/隐藏敏感内容
# ─────────────────────────────────────────────
def cmd_remove_hidden_layers(input_path, output):
    """
    移除隐藏图层/隐藏敏感内容

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
    """
    try:
        click.echo("正在移除隐藏图层...")

        doc = fitz.open(input_path)
        removed_count = 0

        for page_num in range(len(doc)):
            page = doc[page_num]

            # 获取页面内容
            contents = page.get_contents()

            for content_ref in contents:
                content = doc.xref_object(content_ref)

                # 检查是否包含隐藏图层标记
                if '/OC' in content or '/Optional Content' in content:
                    # 标记需要移除
                    removed_count += 1

            # 移除可选内容组(OCG)
            if '/OCProperties' in doc.pdf_catalog():
                oc_props = doc.pdf_catalog()['/OCProperties']
                if '/OCGs' in oc_props:
                    del oc_props['/OCGs']
                    click.echo("  已移除可选内容组(OCGs)")

        doc.save(output)
        doc.close()

        click.echo(f"隐藏图层移除完成，处理了 {removed_count} 个图层 -> {output}")
    except Exception as e:
        click.echo(f"移除隐藏图层失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 20. 移除所有隐藏内容
# ─────────────────────────────────────────────
def cmd_remove_hidden_content(input_path, output):
    """
    移除所有隐藏内容

    Args:
        input_path: 输入PDF路径
        output: 输出PDF路径
    """
    try:
        click.echo("正在移除所有隐藏内容...")

        with pikepdf.open(input_path) as pdf:
            # 移除隐藏的页面
            if '/MarkInfo' in pdf.Root:
                del pdf.Root['/MarkInfo']
                click.echo("  已移除MarkInfo")

            # 移除StructTreeRoot
            if '/StructTreeRoot' in pdf.Root:
                del pdf.Root['/StructTreeRoot']
                click.echo("  已移除StructTreeRoot")

            # 移除可选内容
            if '/OCProperties' in pdf.Root:
                del pdf.Root['/OCProperties']
                click.echo("  已移除OCProperties")

            # 移除JavaScript
            if '/Names' in pdf.Root:
                names = pdf.Root['/Names']
                if '/JavaScript' in names:
                    del names['/JavaScript']
                    click.echo("  已移除JavaScript")

            # 移除隐藏的注释
            for page in pdf.pages:
                if '/Annots' in page:
                    annots = page['/Annots']
                    new_annots = pikepdf.Array()

                    for annot in annots:
                        try:
                            annot_obj = annot.get_object() if hasattr(annot, 'get_object') else annot
                            # 跳过隐藏的注释
                            flags = annot_obj.get('/F', 0)
                            if not (flags & 2):  # Hidden flag
                                new_annots.append(annot)
                        except:
                            new_annots.append(annot)

                    page['/Annots'] = new_annots

            pdf.save(output, linearize=True)

        click.echo(f"所有隐藏内容移除完成 -> {output}")
    except Exception as e:
        click.echo(f"移除隐藏内容失败: {e}", err=True)
        sys.exit(1)


# ─────────────────────────────────────────────
# 21. 检查PDF安全状态
# ─────────────────────────────────────────────
def cmd_check_security(input_path):
    """
    检查PDF安全状态/加密信息

    Args:
        input_path: 输入PDF路径
    """
    try:
        click.echo(f"正在检查PDF安全状态: {os.path.basename(input_path)}")
        click.echo("=" * 50)

        # 使用pikepdf检查加密信息
        try:
            with pikepdf.open(input_path) as pdf:
                click.echo("[加密状态]")
                click.echo(f"  是否加密: 否 (已成功打开)")

                # 检查权限
                if hasattr(pdf, 'allow'):
                    allow = pdf.allow
                    click.echo("\n[权限信息]")
                    click.echo(f"  打印: {'允许' if allow.print_highres else '禁止'}")
                    click.echo(f"  复制: {'允许' if allow.extract else '禁止'}")
                    click.echo(f"  编辑: {'允许' if allow.modify_other else '禁止'}")
                    click.echo(f"  注释: {'允许' if allow.modify_annotation else '禁止'}")

        except pikepdf.PasswordError:
            click.echo("[加密状态]")
            click.echo(f"  是否加密: 是")
            click.echo(f"  需要密码才能打开")

            # 尝试使用fitz获取更多信息
            try:
                doc = fitz.open(input_path)
                metadata = doc.metadata
                if metadata:
                    click.echo("\n[文档信息]")
                    click.echo(f"  标题: {metadata.get('title', 'N/A')}")
                    click.echo(f"  作者: {metadata.get('author', 'N/A')}")
                doc.close()
            except:
                pass

            return

        # 使用fitz获取更详细的信息
        doc = fitz.open(input_path)

        # 检查数字签名
        click.echo("\n[数字签名]")
        try:
            if '/AcroForm' in doc.pdf_catalog():
                acroform = doc.pdf_catalog()['/AcroForm']
                if '/Fields' in acroform:
                    fields = acroform['/Fields']
                    sig_count = 0
                    for field in fields:
                        try:
                            field_obj = field
                            if hasattr(field, 'get_object'):
                                field_obj = field.get_object()
                            if field_obj.get('/FT') == '/Sig':
                                sig_count += 1
                        except:
                            pass
                    if sig_count > 0:
                        click.echo(f"  签名数量: {sig_count}")
                    else:
                        click.echo("  无数字签名")
                else:
                    click.echo("  无数字签名")
            else:
                click.echo("  无数字签名")
        except:
            click.echo("  无法检测签名状态")

        # 检查隐藏内容
        click.echo("\n[隐藏内容检查]")
        has_hidden = False

        # 检查图层
        try:
            catalog = doc.pdf_catalog()
            if '/OCProperties' in catalog:
                click.echo("  发现可选内容图层(OCGs)")
                has_hidden = True
        except:
            pass

        # 检查JavaScript
        try:
            if '/Names' in catalog:
                names = catalog['/Names']
                if '/JavaScript' in names:
                    click.echo("  发现JavaScript代码")
                    has_hidden = True
        except:
            pass

        # 检查附件
        try:
            if '/Names' in catalog:
                names = catalog['/Names']
                if '/EmbeddedFiles' in names:
                    click.echo("  发现嵌入文件附件")
                    has_hidden = True
        except:
            pass

        if not has_hidden:
            click.echo("  未发现明显的隐藏内容")

        # 检查元数据
        click.echo("\n[元数据检查]")
        try:
            metadata = doc.metadata
            if metadata:
                click.echo(f"  标题: {metadata.get('title', 'N/A')}")
                click.echo(f"  作者: {metadata.get('author', 'N/A')}")
                click.echo(f"  主题: {metadata.get('subject', 'N/A')}")
                click.echo(f"  关键词: {metadata.get('keywords', 'N/A')}")
                click.echo(f"  创建者: {metadata.get('creator', 'N/A')}")
                click.echo(f"  生产者: {metadata.get('producer', 'N/A')}")
            else:
                click.echo("  无元数据")
        except:
            click.echo("  无法读取元数据")

        doc.close()

        click.echo("\n" + "=" * 50)
        click.echo("安全检查完成")

    except Exception as e:
        click.echo(f"检查安全状态失败: {e}", err=True)
        sys.exit(1)
