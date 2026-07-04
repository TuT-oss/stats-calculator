"""制程能力指标：Ca（准确度）、Cp（精密度）、Cpk（综合能力指数）"""

import math


def compute_cacp(mean, std, usl, lsl, use_population_std=True):
    """
    计算 Ca、Cp、Cpk。

    参数:
        mean: 数据平均值 (X-bar)
        std:  标准差（总体或样本均可，需明确标注）
        usl:  规格上限 (Upper Spec Limit)
        lsl:  规格下限 (Lower Spec Limit)
        use_population_std: 是否使用总体标准差

    返回字典:
        Ca:  制程准确度（单边规格返回 None）
        Cp:  制程精密度
        Cpk: 综合制程能力指数
        mean, usl, lsl, std: 传入的原始参数
        is_single_sided: 是否单边规格
    """
    if std <= 0:
        raise ValueError("标准差必须大于 0。")

    is_single = math.isinf(usl) or math.isinf(lsl) or usl is None or lsl is None

    # --- Ca: 制程准确度 ---
    ca = None
    if not is_single:
        m = (usl + lsl) / 2.0  # 规格中心
        half_tolerance = (usl - lsl) / 2.0
        if half_tolerance > 0:
            ca = (mean - m) / half_tolerance
        else:
            ca = 0.0

    # --- Cp: 制程精密度 ---
    cp = None
    if not is_single:
        if usl != lsl:
            cp = (usl - lsl) / (6.0 * std)
        else:
            cp = float("inf")

    # --- Cpk: 综合制程能力指数 ---
    cpk = None
    if not is_single:
        cpk_u = (usl - mean) / (3.0 * std)
        cpk_l = (mean - lsl) / (3.0 * std)
        cpk = min(cpk_u, cpk_l)
    else:
        # 单边规格：只有单边 Cpk
        if math.isfinite(usl):
            cpk = (usl - mean) / (3.0 * std)
        elif math.isfinite(lsl):
            cpk = (mean - lsl) / (3.0 * std)

    return {
        "Ca": ca,
        "Cp": cp,
        "Cpk": cpk,
        "mean": mean,
        "std": std,
        "usl": usl,
        "lsl": lsl,
        "is_single_sided": is_single,
        "std_type": "总体标准差" if use_population_std else "样本标准差",
    }


def format_cacp_result(r):
    """将 Ca/Cp/Cpk 结果格式化为可读字符串。"""
    lines = []
    lines.append("=" * 54)
    lines.append("  制程能力分析 (CACP)")
    lines.append("=" * 54)
    lines.append("  数据类型：%s" % r["std_type"])
    lines.append("  规格上限 (USL) = %s" % ("无" if not math.isfinite(r["usl"]) else "%.4f" % r["usl"]))
    lines.append("  规格下限 (LSL) = %s" % ("无" if not math.isfinite(r["lsl"]) else "%.4f" % r["lsl"]))
    lines.append("  数据均值 (X-bar)   = %.4f" % r["mean"])
    lines.append("  标准差 (sigma)     = %.4f" % r["std"])
    lines.append("-" * 54)

    if r["Ca"] is not None:
        ca_grade = _ca_grade(r["Ca"])
        lines.append("  Ca (准确度)     = %+.4f  评价：%s" % (r["Ca"], ca_grade))
    else:
        lines.append("  Ca (准确度)     = 不适用（单边规格）")

    if r["Cp"] is not None:
        cp_grade = _cp_cpk_grade(r["Cp"])
        lines.append("  Cp (精密度)     = %.4f  评价：%s" % (r["Cp"], cp_grade))
    else:
        lines.append("  Cp (精密度)     = 不适用（单边规格）")

    if r["Cpk"] is not None:
        cpk_grade = _cp_cpk_grade(r["Cpk"])
        lines.append("  Cpk (综合能力)  = %.4f  评价：%s" % (r["Cpk"], cpk_grade))
    else:
        lines.append("  Cpk (综合能力)  = 无法计算")

    lines.append("-" * 54)
    lines.append("  判定标准参考：")
    lines.append("    Cpk ≥ 1.67 → 优（高精密/客户严苛要求）")
    lines.append("    1.33 ≤ Cpk < 1.67 → 良（合格量产标准）")
    lines.append("    1.00 ≤ Cpk < 1.33 → 一般（需持续改进）")
    lines.append("    Cpk < 1.00 → 差（制程不稳定，需改善）")
    lines.append("=" * 54)
    return "\n".join(lines)


def _ca_grade(ca):
    """Ca 评价等级。"""
    abs_ca = abs(ca)
    if abs_ca < 0.125:
        return "★ 优（偏移极小）"
    elif abs_ca < 0.25:
        return "良（轻微偏移）"
    elif abs_ca < 0.5:
        return "一般（偏移需关注）"
    elif abs_ca < 0.75:
        return "差（偏移明显）"
    else:
        return "★★ 劣（严重偏移，必须调机）"


def _cp_cpk_grade(value):
    """Cp/Cpk 评价等级。"""
    if value >= 1.67:
        return "★ 优（高精密）"
    elif value >= 1.33:
        return "良（合格量产）"
    elif value >= 1.0:
        return "一般（需改进）"
    elif value >= 0.67:
        return "差（制程不稳定）"
    else:
        return "★★ 劣（严重不足）"