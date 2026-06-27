# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller 打包配置"""
import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

a = Analysis(
    ['pdfcli/main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        'fitz',
        'pikepdf',
        'PIL',
        'click',
        'reportlab',
        'pdfcli',
        'pdfcli.utils',
        'pdfcli.utils.unit_utils',
        'pdfcli.utils.file_utils',
        'pdfcli.utils.pdf_utils',
        'pdfcli.modules',
        'pdfcli.modules.doc_operations',
        'pdfcli.modules.page_geometry',
        'pdfcli.modules.image_convert',
        'pdfcli.modules.text_ocr',
        'pdfcli.modules.annotate_watermark',
        'pdfcli.modules.security',
        'pdfcli.modules.optimize',
        'pdfcli.modules.meta_bookmark',
        'pdfcli.modules.batch_advanced',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='pdfcli',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
