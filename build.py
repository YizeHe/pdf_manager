#!/usr/bin/env python3
"""PDFCLI 打包脚本 - 生成独立exe"""
import os
import sys
import shutil
import subprocess


def check_dependencies():
    """检查打包依赖"""
    print("=== 检查依赖 ===")
    try:
        import PyInstaller
        print(f"✓ PyInstaller {PyInstaller.__version__}")
    except ImportError:
        print("✗ PyInstaller 未安装，正在安装...")
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'pyinstaller'], check=True)

    # 检查核心依赖
    deps = ['fitz', 'pikepdf', 'PIL', 'click', 'reportlab']
    for dep in deps:
        try:
            __import__(dep)
            print(f"✓ {dep}")
        except ImportError:
            print(f"✗ {dep} 未安装")


def clean_build():
    """清理构建目录"""
    print("\n=== 清理旧构建 ===")
    for d in ['build', 'dist', '__pycache__']:
        if os.path.exists(d):
            shutil.rmtree(d)
            print(f"已删除 {d}/")
    for f in ['*.spec.bak']:
        import glob
        for spec in glob.glob(f):
            os.remove(spec)


def build_exe():
    """执行打包"""
    print("\n=== 开始打包 ===")
    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--onefile',
        '--name', 'pdfcli',
        '--console',
        # 添加数据文件
        '--add-data', f'pdfcli{os.pathsep}pdfcli',
        # 隐藏导入
        '--hidden-import', 'fitz',
        '--hidden-import', 'pikepdf',
        '--hidden-import', 'PIL',
        '--hidden-import', 'click',
        '--hidden-import', 'reportlab',
        '--hidden-import', 'pdfcli.utils',
        '--hidden-import', 'pdfcli.modules',
        # 排除不需要的模块
        '--exclude-module', 'tkinter',
        '--exclude-module', 'matplotlib',
        '--exclude-module', 'numpy',
        # 入口
        'pdfcli/main.py',
    ]

    print(f"执行命令: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=False)

    if result.returncode == 0:
        print("\n=== 打包成功 ===")
        exe_path = os.path.join('dist', 'pdfcli.exe')
        if os.path.exists(exe_path):
            size_mb = os.path.getsize(exe_path) / 1024 / 1024
            print(f"输出: {exe_path} ({size_mb:.1f}MB)")
        else:
            exe_path = os.path.join('dist', 'pdfcli')
            if os.path.exists(exe_path):
                size_mb = os.path.getsize(exe_path) / 1024 / 1024
                print(f"输出: {exe_path} ({size_mb:.1f}MB)")
    else:
        print(f"\n=== 打包失败 (返回码: {result.returncode}) ===")
        sys.exit(1)


def main():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    check_dependencies()
    clean_build()
    build_exe()


if __name__ == '__main__':
    main()
