"""核心统计计算模块"""

import math

# 默认每端去掉的极端值个数
DEFAULT_TRIM = 1


def compute_stats(data, trim=DEFAULT_TRIM):
    """
    计算所有统计量。

    参数:
        data: 数值列表
        trim: 截尾时每端去掉的个数（默认去掉 1 个最大值 + 1 个最小值）

    返回字典包含:
        n, mean, trimmed_mean, median,
        pop_var, samp_var, pop_std, samp_std, trim_count, data_min, data_max
    """
    n = len(data)
    if n == 0:
        raise ValueError("数据列表为空，无法计算。")

    mu = sum(data) / n

    # 中位数
    sorted_data = sorted(data)
    mid = n // 2
    if n % 2 == 1:
        med = sorted_data[mid]
    else:
        med = (sorted_data[mid - 1] + sorted_data[mid]) / 2

    # 截尾平均值
    if n > 2 * trim:
        tm = sum(sorted_data[trim:-trim]) / (n - 2 * trim)
    else:
        tm = mu

    # 方差 / 标准差
    pop_var = sum((x - mu) ** 2 for x in data) / n
    if n > 1:
        samp_var = sum((x - mu) ** 2 for x in data) / (n - 1)
    else:
        samp_var = float("nan")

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


def format_result(r):
    """将统计结果字典格式化为可读字符串。"""
    trim_desc = "去掉 %d 个最大值和 %d 个最小值" % (r["trim_count"], r["trim_count"])
    lines = []
    lines.append("=" * 54)
    lines.append("  统计结果")
    lines.append("=" * 54)
    lines.append("  有效数据数量 (n)         = %d" % r["n"])
    lines.append("  数据范围                  = [%.6f, %.6f]" % (r["data_min"], r["data_max"]))
    lines.append("  平均值 (Mean)            = %.6f" % r["mean"])
    lines.append("  截尾平均值 (Trimmed)     = %.6f  (%s)" % (r["trimmed_mean"], trim_desc))
    lines.append("  中位数 (Median)          = %.6f" % r["median"])
    lines.append("  总体方差 (sigma^2)            = %.6f" % r["pop_var"])
    lines.append("  样本方差 (s²)            = %.6f" % r["samp_var"])
    lines.append("  总体标准差 (sigma)           = %.6f" % r["pop_std"])
    lines.append("  样本标准差 (s)           = %.6f" % r["samp_std"])
    lines.append("-" * 54)
    lines.append("  共 %d 个有效数值" % r["n"])
    lines.append("=" * 54)
    return "\n".join(lines)


def parse_numbers(text):
    """从文本中提取数字，返回 (数值列表, 错误项列表)。"""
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