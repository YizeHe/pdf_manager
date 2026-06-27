@echo off
echo ====================================
echo PDFCLI 快速安装脚本
echo ====================================

echo.
echo [1/3] 安装核心依赖...
pip install -r requirements.txt
if errorlevel 1 (
    echo 依赖安装失败！
    pause
    exit /b 1
)

echo.
echo [2/3] 安装 PDFCLI...
pip install -e .
if errorlevel 1 (
    echo PDFCLI 安装失败！
    pause
    exit /b 1
)

echo.
echo [3/3] 运行基础测试...
python tests/test_basic.py

echo.
echo ====================================
echo 安装完成！
echo 使用方法: pdfcli --help
echo ====================================
pause
