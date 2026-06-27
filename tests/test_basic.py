#!/usr/bin/env python3
"""PDFCLI 基础测试"""
import os
import sys
import subprocess
import tempfile

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def test_import():
    """测试模块导入"""
    import pdfcli
    assert pdfcli.__version__ == '1.0.0'
    print("✓ 包导入成功")


def test_utils():
    """测试工具函数"""
    from pdfcli.utils.unit_utils import cm_to_pt, mm_to_pt, parse_length

    assert abs(cm_to_pt(1) - 28.3465) < 0.01
    assert abs(mm_to_pt(10) - 28.3465) < 0.01
    assert abs(parse_length('1cm') - cm_to_pt(1)) < 0.01
    assert abs(parse_length('10mm') - mm_to_pt(10)) < 0.01
    print("✓ 单位转换测试通过")


def test_cli_help():
    """测试CLI帮助信息"""
    result = subprocess.run(
        [sys.executable, '-m', 'pdfcli.main', '--help'],
        capture_output=True, text=True
    )
    assert result.returncode == 0
    assert 'PDFCLI' in result.stdout
    print("✓ CLI帮助信息正常")


def test_cli_groups():
    """测试CLI命令组"""
    groups = ['doc', 'page', 'image', 'text', 'annotate', 'security', 'optimize', 'meta', 'batch']
    for group in groups:
        result = subprocess.run(
            [sys.executable, '-m', 'pdfcli.main', group, '--help'],
            capture_output=True, text=True
        )
        assert result.returncode == 0, f"命令组 {group} 失败"
    print(f"✓ 全部 {len(groups)} 个命令组可访问")


def test_file_utils():
    """测试文件工具"""
    from pdfcli.utils.file_utils import ensure_dir, validate_pdf

    # 测试目录创建
    with tempfile.TemporaryDirectory() as tmpdir:
        test_dir = os.path.join(tmpdir, 'test', 'nested')
        ensure_dir(test_dir)
        assert os.path.exists(test_dir)
    print("✓ 文件工具测试通过")


def test_pdf_utils():
    """测试PDF工具函数"""
    from pdfcli.utils.pdf_utils import parse_page_range

    # 测试页码解析
    assert parse_page_range('all', 10) == list(range(10))
    assert parse_page_range('1-3', 10) == [0, 1, 2]
    assert parse_page_range('1,3,5', 10) == [0, 2, 4]
    assert parse_page_range('odd', 10) == [0, 2, 4, 6, 8]
    assert parse_page_range('even', 10) == [1, 3, 5, 7, 9]
    print("✓ PDF工具函数测试通过")


def run_all_tests():
    """运行所有测试"""
    print("=" * 40)
    print("PDFCLI 基础测试")
    print("=" * 40)

    tests = [
        test_import,
        test_utils,
        test_file_utils,
        test_pdf_utils,
        test_cli_help,
        test_cli_groups,
    ]

    passed = 0
    failed = 0
    for test in tests:
        try:
            test()
            passed += 1
        except Exception as e:
            print(f"✗ {test.__name__} 失败: {e}")
            failed += 1

    print("=" * 40)
    print(f"结果: {passed} 通过, {failed} 失败")
    print("=" * 40)

    return failed == 0


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
