"""
核心统计计算模块。

提供基本统计量（n、均值、中位数、方差、标准差等）的计算功能。

公式来源：
    - AIAG SPC Manual 2nd Ed., Section II.C — Basic Statistics
    - ISO 3534-1:2006 — 统计学 术语与符号
    - 总体方差: σ² = Σ(xi - μ)² / N
    - 样本方差: s² = Σ(xi - x̄)² / (n-1) (Bessel"s correction)
"""

import math
from typing import List, Tuple, Dict, Any

# 从集中配置导入常量
from .config import (
    DEFAULT_TRIM,
    RESULT_LINE_WIDTH,
    FORMAT_SIGMA_DIGITS,
)


def compute_stats(data: List[float], trim: int = DEFAULT_TRIM) -> Dict[str, Any]:
    """
    计算所有基本统计量。

    参数:
        data: 数值列表
        trim: 截尾时每端去掉的个数（默认去掉 1 个最大值 + 1 个最小值）

    返回字典包含:
        n, mean, trimmed_mean, median,
        pop_var, samp_var, pop_std, samp_std, trim_count, data_min, data_max

    公式来源:
        - 均值: AIAG SPC Manual 2nd Ed., Section II.C.1
        - 中位数: ISO 3534-1:2006, 2.5.2
        - 总体方差: σ² = Σ(xi - μ)² / N, AIAG SPC II.C.2
        - 样本方差: s² = Σ(xi - x̄)² / (n-1), AIAG SPC II.C.3 (Bessel"s correction)
    """
    n = len(data)
    if n == 0:
        raise ValueError("数据列表为空，无法计算。")

    # --- 均值 (Mean) ---
    # X̄ = (1/n) * Σxi
    mu = sum(data) / n

    # --- 中位数 (Median) ---
    # 奇数个数据取中间值，偶数个取中间两值的平均数
    # ISO 3534-1:2006, 2.5.2
    sorted_data = sorted(data)
    mid = n // 2
    if n % 2 == 1:
        med = sorted_data[mid]
    else:
        # 偶数个时取中间两个数的均值
        med = (sorted_data[mid - 1] + sorted_data[mid]) / 2

    # --- 截尾平均值 (Trimmed Mean) ---
    # 去掉两端极端值后计算均值，减少异常值影响
    # AIAG SPC Manual 2nd Ed., Section II.C.4
    if n > 2 * trim:
        tm = sum(sorted_data[trim:-trim]) / (n - 2 * trim)
    else:
        # 数据太少无法截尾，退回普通均值
        tm = mu

    # --- 总体方差 (Population Variance) ---
    # σ² = Σ(xi - μ)² / N, AIAG SPC Manual 2nd Ed., Section II.C.2
    pop_var = sum((x - mu) ** 2 for x in data) / n

    # --- 样本方差 (Sample Variance) ---
    # s² = Σ(xi - x̄)² / (n-1), AIAG SPC Manual 2nd Ed., Section II.C.3
    # 贝塞尔校正 (Bessel"s correction): 用 n-1 代替 n，以消除有偏估计
    if n > 1:
        samp_var = sum((x - mu) ** 2 for x in data) / (n - 1)
    else:
        samp_var = float("nan")

    # --- 标准差 (Standard Deviation) ---
    # σ = √σ², s = √s²
    pop_std = math.sqrt(pop_var)
    samp_std = math.sqrt(samp_var) if not math.isnan(samp_var) else float("nan")

    return {
        "n": n,
        "mean": mu,
        "trimmed_mean": tm,
        "trim_count": trim,
        "median": med,
        "pop_var": pop_var,
        "samp_var": samp_var,
        "pop_std": pop_std,
        "samp_std": samp_std,
        "data_min": sorted_data[0],
        "data_max": sorted_data[-1],
    }


def format_result(r: Dict[str, Any]) -> str:
    """
    将统计结果字典格式化为可读字符串。

    参数:
        r: compute_stats 返回的结果字典
    返回:
        格式化后的文本字符串
    """
    W = RESULT_LINE_WIDTH  # 简写，便于对齐
    D = FORMAT_SIGMA_DIGITS  # 小数位数
    trim_count = r["trim_count"]
    trim_desc = "去掉 %d 个最大值和 %d 个最小值" % (trim_count, trim_count)
    lines = []
    lines.append("=" * W)
    lines.append("  统计结果")
    lines.append("=" * W)
    lines.append("  有效数据数量 (n)         = %d" % r["n"])
    lines.append("  数据范围                  = [%.*f, %.*f]" % (D, r["data_min"], D, r["data_max"]))
    lines.append("  平均值 (Mean)            = %.*f" % (D, r["mean"]))
    lines.append("  截尾平均值 (Trimmed)     = %.*f  (%s)" % (D, r["trimmed_mean"], trim_desc))
    lines.append("  中位数 (Median)          = %.*f" % (D, r["median"]))
    lines.append("  总体方差 (σ²)            = %.*f" % (D, r["pop_var"]))
    lines.append("  样本方差 (s²)            = %.*f" % (D, r["samp_var"]))
    lines.append("  总体标准差 (σ)           = %.*f" % (D, r["pop_std"]))
    lines.append("  样本标准差 (s)           = %.*f" % (D, r["samp_std"]))
    lines.append("-" * W)
    lines.append("  共 %d 个有效数值" % r["n"])
    lines.append("=" * W)
    return "\n".join(lines)


def parse_numbers(text: str) -> Tuple[List[float], List[str]]:
    """
    从文本中提取数字，自动过滤无效项。

    参数:
        text: 包含数字的原始文本（空格、逗号、中文逗号、Tab、换行分隔均可）
    返回:
        (数值列表, 无法解析的错误项列表)
    """
    # 统一分隔符：将全角逗号、Tab 替换为空格
    parts = text.replace(",", " ").replace("\uff0c", " ").replace("\t", " ").split()
    nums = []
    errors = []
    for p in parts:
        p = p.strip()
        if not p:
            continue
        try:
            nums.append(float(p))
        except ValueError:
            errors.append(p)
    return nums, errors
