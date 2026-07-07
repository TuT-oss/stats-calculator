"""
集中配置模块 — 所有常量、阈值、显示参数集中管理。

本模块遵循以下原则：
1. 禁止魔法数字：所有数值常量必须在此定义并有注释。
2. 统一代码风格：所有格式化参数、颜色、尺寸集中管理。
3. 引用来源：关键统计阈值标注参考标准（AIAG SPC、ISO、JIS 等）。
"""

# =============================================================================
# 版本信息
# =============================================================================
# 版本号定义在 __init__.py 中，此处引用以确保一致性
from . import __version__, __app_name__

# =============================================================================
# 基本统计配置 (calculator.py)
# =============================================================================
# 默认每端去掉的极端值个数（截尾平均值用）
# AIAG SPC Manual 2nd Ed., Section II.C: 建议去掉 1~2 个极端值
DEFAULT_TRIM: int = 1

# 结果显示宽度（字符数）
RESULT_LINE_WIDTH: int = 54

# 数值格式化精度
FORMAT_SIGMA_DIGITS: int = 6  # 标准差/方差精度
FORMAT_CACP_DIGITS: int = 4   # CACP 结果精度

# =============================================================================
# CACP 制程能力配置 (cacp.py)
# =============================================================================
# 来源：AIAG SPC Manual 2nd Ed., Section II.D — Process Capability

# Cp/Cpk 计算公式中的分母常数
# Cp = (USL - LSL) / (6 * sigma)  —— 双侧规格
# Cpk = min((USL - mean)/(3*sigma), (mean - LSL)/(3*sigma))
CP_SIGMA_MULTIPLIER: float = 6.0   # Cp 分母倍数
CPK_SIGMA_MULTIPLIER: float = 3.0  # Cpk 分母倍数

# --- Ca 评价阈值 ---
# Ca = (X-bar - T) / (USL - LSL)/2
# 评价标准参考：QS-9000 / AIAG SPC 行业惯例
CA_GRADE_EXCELLENT: float = 0.125  # |Ca| < 12.5% → 优
CA_GRADE_GOOD: float = 0.25        # |Ca| < 25% → 良
CA_GRADE_FAIR: float = 0.5         # |Ca| < 50% → 一般
CA_GRADE_POOR: float = 0.75        # |Ca| < 75% → 差
                                    # |Ca| >= 75% → 劣

# --- Cp/Cpk 评价阈值 ---
# 来源：AIAG SPC Manual 2nd Ed., Table II.D.1
# 行业通用判异准则
CPK_GRADE_EXCELLENT: float = 1.67  # Cpk >= 1.67 → 优（高精密/6σ 水准）
CPK_GRADE_GOOD: float = 1.33       # Cpk >= 1.33 → 良（合格量产标准）
CPK_GRADE_FAIR: float = 1.00       # Cpk >= 1.00 → 一般（需持续改进）
CPK_GRADE_POOR: float = 0.67       # Cpk >= 0.67 → 差（制程不稳定）
                                    # Cpk < 0.67 → 劣

# 评价等级文字描述
CA_GRADE_LABELS: dict = {
    "excellent": "★ 优（偏移极小）",
    "good": "良（轻微偏移）",
    "fair": "一般（偏移需关注）",
    "poor": "差（偏移明显）",
    "bad": "★★ 劣（严重偏移，必须调机）",
}

CPK_GRADE_LABELS: dict = {
    "excellent": "★ 优（高精密）",
    "good": "良（合格量产）",
    "fair": "一般（需改进）",
    "poor": "差（制程不稳定）",
    "bad": "★★ 劣（严重不足）",
}

# =============================================================================
# GUI 界面配置 (gui.py)
# =============================================================================
# 主窗口尺寸
MAIN_WINDOW_WIDTH: int = 860
MAIN_WINDOW_HEIGHT: int = 680

# 颜色方案
COLOR_PRIMARY: str = "#1a73e8"       # 主色调（计算按钮）
COLOR_PRIMARY_HOVER: str = "#1557b0"
COLOR_ACCENT: str = "#e8710a"        # 强调色（CACP 按钮）
COLOR_ACCENT_HOVER: str = "#c45d00"
COLOR_BG_LIGHT: str = "#f8f9fa"      # 结果区背景
COLOR_BORDER: str = "#ccc"           # 分割线
COLOR_TEXT_SECONDARY: str = "#888"   # 辅助文字
COLOR_TEXT_DARK: str = "#333"        # 深色文字
COLOR_STATUS_BG: str = "#f0f0f0"     # 状态项背景色
COLOR_VERSION: str = "#999"          # 版本号颜色

# 字体配置
FONT_MONO: str = "Consolas"
FONT_DEFAULT: str = "TkDefaultFont"
FONT_MONO_SIZE_SMALL: int = 9
FONT_MONO_SIZE_MEDIUM: int = 10
FONT_MONO_SIZE_TINY: int = 8
FONT_DEFAULT_SIZE_SMALL: int = 9
FONT_DEFAULT_SIZE_MEDIUM: int = 10
FONT_DEFAULT_SIZE_LARGE: int = 11

# 间距配置
PAD_SMALL: int = 4
PAD_MEDIUM: int = 8
PAD_LARGE: int = 14
PAD_XLARGE: int = 18

# 对话框配置
ABOUT_DIALOG_SIZE: str = "420x280"
CACP_DIALOG_SIZE: str = "480x340"
CACP_ENTRY_WIDTH: int = 18

# 结果显示区域高度（行数）
RESULT_TEXT_HEIGHT: int = 13

# =============================================================================
# 标准引用说明
# =============================================================================
# 本软件使用的统计标准和参考来源：
# - AIAG SPC Manual 2nd Ed. (Automotive Industry Action Group)
# - ISO 3534-1:2006 统计学 — 术语与符号
# - ISO 8258:1991 休哈特控制图
# - QS-9000 质量体系要求
# - 六西格玛管理 DMAIC 方法论
#
# 公式说明：
# - 总体方差：σ² = Σ(xi - μ)² / N
# - 样本方差：s² = Σ(xi - x̄)² / (n-1)  （贝塞尔校正）
# - Ca = (x̄ - T) / (USL - LSL)/2
# - Cp = (USL - LSL) / 6σ
# - Cpk = min((USL - x̄)/3σ, (x̄ - LSL)/3σ)
