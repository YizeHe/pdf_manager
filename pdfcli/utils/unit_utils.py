"""单位转换工具 - 厘米/毫米/英寸/像素互转"""
# 1 inch = 2.54 cm = 25.4 mm = 72 PDF points
# 默认DPI=72（PDF标准）

CM_TO_PT = 72.0 / 2.54  # 1cm ≈ 28.3465 pt
MM_TO_PT = 72.0 / 25.4   # 1mm ≈ 2.8346 pt
IN_TO_PT = 72.0           # 1in = 72 pt
PT_TO_CM = 2.54 / 72.0
PT_TO_MM = 25.4 / 72.0


def cm_to_pt(cm: float) -> float:
    return cm * CM_TO_PT


def mm_to_pt(mm: float) -> float:
    return mm * MM_TO_PT


def in_to_pt(inch: float) -> float:
    return inch * IN_TO_PT


def pt_to_cm(pt: float) -> float:
    return pt * PT_TO_CM


def pt_to_mm(pt: float) -> float:
    return pt * PT_TO_MM


def px_to_pt(px: float, dpi: float = 72.0) -> float:
    return px * 72.0 / dpi


def pt_to_px(pt: float, dpi: float = 72.0) -> float:
    return pt * dpi / 72.0


def parse_length(value: str) -> float:
    """解析带单位的长度字符串，返回PDF点数
    支持: '1cm', '10mm', '1in', '72pt', '100px@300', '50%'
    """
    value = value.strip().lower()
    if value.endswith('cm'):
        return cm_to_pt(float(value[:-2]))
    elif value.endswith('mm'):
        return mm_to_pt(float(value[:-2]))
    elif value.endswith('in'):
        return in_to_pt(float(value[:-2]))
    elif value.endswith('pt'):
        return float(value[:-2])
    elif '@' in value and value.endswith('px'):
        # 像素值需指定DPI: 100px@300
        parts = value.replace('px', '').split('@')
        return px_to_pt(float(parts[0]), float(parts[1]))
    else:
        # 默认当作pt
        return float(value)


def parse_angle(value: str) -> float:
    """解析角度值，支持度数符号"""
    value = value.strip().replace('°', '').replace('deg', '')
    return float(value)


def parse_dpi(value: str) -> int:
    """解析DPI值"""
    value = value.strip().lower().replace('dpi', '')
    return int(float(value))
