# PDFCLI - 全能PDF命令行工具

> 224项专业功能，对标Adobe Acrobat Pro

## 功能概览

| 模块 | 功能数 | 说明 |
|------|--------|------|
| 文档操作 | 32项 | 合并/拆分/页面管理 |
| 页面几何 | 41项 | 裁剪/旋转/缩放/边距 |
| 图片互转 | 28项 | PDF↔PNG/JPG/TIFF/WebP/SVG |
| 文字OCR | 26项 | 格式转换/OCR/文字操作 |
| 批注水印 | 24项 | 水印/页眉页脚/图章/批注 |
| 安全加密 | 21项 | 加密/权限/签名/隐私 |
| 压缩优化 | 18项 | 压缩/色彩/扁平化/修复 |
| 书签元数据 | 16项 | 书签/元数据/表单/图层 |
| 高级功能 | 20项 | 批处理/小册子/对比/印刷 |

## 安装

```bash
# 安装核心依赖
pip install -r requirements.txt

# 安装项目
pip install -e .

# 可选：安装OCR支持
pip install pytesseract
# 系统还需安装 Tesseract-OCR

# 可选：安装格式转换支持
pip install python-docx openpyxl python-pptx

# 可选：安装二维码支持
pip install qrcode

# 可选：安装数字签名支持
pip install pyhanko cryptography
```

## 使用示例

```bash
# 合并多个PDF
pdfcli doc merge -i a.pdf -i b.pdf -o merged.pdf

# 按页码拆分
pdfcli doc split-range -i input.pdf -o output_dir/ -r 1-5,6-10

# 裁剪底部1cm
pdfcli page crop-bottom -i input.pdf -o output.pdf --length 1cm

# 裁剪四边等量0.5cm
pdfcli page crop-equal -i input.pdf -o output.pdf --length 0.5cm

# 全部页面顺时针旋转90°
pdfcli page rotate-cw -i input.pdf -o output.pdf

# 任意角度旋转
pdfcli page rotate -i input.pdf -o output.pdf --deg 5

# 导出PNG (300DPI)
pdfcli image export-png -i input.pdf -o output_dir/ --dpi 300

# 图片合并PDF
pdfcli image to-pdf -i img1.png -i img2.jpg -o output.pdf --fit

# 添加文字水印
pdfcli annotate watermark-text -i input.pdf -o output.pdf --text "机密" --opacity 0.3

# PDF加密
pdfcli security encrypt -i input.pdf -o output.pdf --user-pwd 123 --owner-pwd 456

# PDF压缩
pdfcli optimize compress -i input.pdf -o output.pdf --quality medium

# 修改元数据
pdfcli meta set-metadata -i input.pdf -o output.pdf --title "文档标题" --author "作者"

# 批量处理
pdfcli batch process -d ./pdfs/ -s task.txt -o ./output/
```

## 命令格式

```bash
pdfcli <模块> <命令> [参数]
```

### 模块列表
- `doc` - 基础文档操作
- `page` - 页面几何操作
- `image` - PDF↔图片互转
- `text` - 文字/OCR/格式转换
- `annotate` - 批注/水印/图章
- `security` - 安全加密/签名
- `optimize` - 压缩优化
- `meta` - 书签/元数据/表单
- `batch` - 批量高级功能

### 通用参数
- `-i, --input` - 输入PDF文件
- `-o, --output` - 输出文件/目录
- `-p, --pages` - 页码范围 (如 `1-5`, `1,3,5-7`, `odd`, `even`, `all`)

### 单位支持
- `cm` - 厘米 (如 `1cm`)
- `mm` - 毫米 (如 `10mm`)
- `in` - 英寸 (如 `1in`)
- `pt` - PDF点 (如 `72pt`)

## 打包为EXE

```bash
pip install pyinstaller
pyinstaller --onefile --name pdfcli pdfcli/main.py
```

## 许可证

MIT License
