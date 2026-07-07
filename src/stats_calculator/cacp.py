"""
制程能力指标模块：Ca（准确度）、Cp（精密度）、Cpk（综合能力指数）。

公式来源：
    - AIAG SPC Manual 2nd Ed., Section II.D — Process Capability
    - ISO 22514-1:2014 — 过程能力与性能统计方法
    - QS-9000 质量体系要求
"""

import math
from typing import Dict, Any, Optional

# 从集中配置导入常量
from .config import (
    RESULT_LINE_WIDTH,
    FORMAT_CACP_DIGITS,
    CP_SIGMA_MULTIPLIER,
    CPK_SIGMA_MULTIPLIER,
    CA_GRADE_EXCELLENT,
    CA_GRADE_GOOD,
    CA_GRADE_FAIR,
    CA_GRADE_POOR,
    CPK_GRADE_EXCELLENT,
    CPK_GRADE_GOOD,
    CPK_GRADE_FAIR,
    CPK_GRADE_POOR,
    CA_GRADE_LABELS,
    CPK_GRADE_LABELS,
)


def compute_cacp(
    mean: float,
    std: float,
    usl: float,
    lsl: float,
    use_population_std: bool = True,
) -> Dict[str, Any]:
    """
    计算 Ca、Cp、Cpk。

    参数:
        mean:  数据平均值 (X-bar)
        std:   标准差（总体或样本均可，需明确标注）
        usl:   规格上限 (Upper Spec Limit)
        lsl:   规格下限 (Lower Spec Limit)
        use_population_std: 是否使用总体标准差

    返回字典:
        Ca:  制程准确度（单边规格返回 None）
        Cp:  制程精密度
        Cpk: 综合制程能力指数
        mean, usl, lsl, std: 传入的原始参数
        is_single_sided: 是否单边规格

    公式来源:
        - Ca = (X̄ - T) / ((USL - LSL) / 2), AIAG SPC II.D.2
        - Cp = (USL - LSL) / (6σ), AIAG SPC II.D.1
        - Cpk = min((USL - X̄)/(3σ), (X̄ - LSL)/(3σ)), AIAG SPC II.D.3
    """
    if std <= 0:
        raise ValueError("标准差必须大于 0。")

    # 判断是否为单边规格
    is_single = (
        math.isinf(usl) or math.isinf(lsl) or usl is None or lsl is None
    )

    # --- Ca: 制程准确度 (Accuracy) ---
    # Ca = (X̄ - T) / ((USL - LSL) / 2)
    # 衡量数据平均值与规格中心的偏移程度
    # AIAG SPC Manual 2nd Ed., Section II.D.2
    ca: Optional[float] = None
    if not is_single:
        m = (usl + lsl) / 2.0  # 规格中心 (Target)
        half_tolerance = (usl - lsl) / 2.0
        if half_tolerance > 0:
            ca = (mean - m) / half_tolerance
        else:
            ca = 0.0

    # --- Cp: 制程精密度 (Precision) ---
    # Cp = (USL - LSL) / (6σ)
    # 衡量数据波动大小（潜在能力），不考虑偏移
    # AIAG SPC Manual 2nd Ed., Section II.D.1
    cp: Optional[float] = None
    if not is_single:
        if usl != lsl:
            cp = (usl - lsl) / (CP_SIGMA_MULTIPLIER * std)
        else:
            cp = float("inf")

    # --- Cpk: 综合制程能力指数 ---
    # Cpk = min((USL - X̄)/(3σ), (X̄ - LSL)/(3σ))
    # 结合偏移和波动，反映真实生产能力
    # AIAG SPC Manual 2nd Ed., Section II.D.3
    cpk: Optional[float] = None
    if not is_single:
        cpk_u = (usl - mean) / (CPK_SIGMA_MULTIPLIER * std)
        cpk_l = (mean - lsl) / (CPK_SIGMA_MULTIPLIER * std)
        cpk = min(cpk_u, cpk_l)
    else:
        # 单边规格：只有单边 Cpk
        if math.isfinite(usl):
            cpk = (usl - mean) / (CPK_SIGMA_MULTIPLIER * std)
        elif math.isfinite(lsl):
            cpk = (mean - lsl) / (CPK_SIGMA_MULTIPLIER * std)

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


def _ca_grade(ca: float) -> str:
    """
    Ca 评价等级。

    参考标准：
        |Ca| < 12.5% → 优；< 25% → 良；< 50% → 一般；< 75% → 差；≥ 75% → 劣
        行业惯例基于 QS-9000 / AIAG SPC 推荐准则
    """
    abs_ca = abs(ca)
    if abs_ca < CA_GRADE_EXCELLENT:
        return CA_GRADE_LABELS["excellent"]
    elif abs_ca < CA_GRADE_GOOD:
        return CA_GRADE_LABELS["good"]
    elif abs_ca < CA_GRADE_FAIR:
        return CA_GRADE_LABELS["fair"]
    elif abs_ca < CA_GRADE_POOR:
        return CA_GRADE_LABELS["poor"]
    else:
        return CA_GRADE_LABELS["bad"]


def _cp_cpk_grade(value: float) -> str:
    """
    Cp/Cpk 评价等级。

    参考标准（AIAG SPC Manual 2nd Ed., Table II.D.1）：
        ≥ 1.67 → 优（6σ 水准，高精密需求）
        ≥ 1.33 → 良（合格量产标准，4σ 水准）
        ≥ 1.00 → 一般（需持续改进，3σ 水准）
        ≥ 0.67 → 差（制程不稳定）
        < 0.67 → 劣（严重不足，需立即改善）
    """
    if value >= CPK_GRADE_EXCELLENT:
        return CPK_GRADE_LABELS["excellent"]
    elif value >= CPK_GRADE_GOOD:
        return CPK_GRADE_LABELS["good"]
    elif value >= CPK_GRADE_FAIR:
        return CPK_GRADE_LABELS["fair"]
    elif value >= CPK_GRADE_POOR:
        return CPK_GRADE_LABELS["poor"]
    else:
        return CPK_GRADE_LABELS["bad"]


def format_cacp_result(r: Dict[str, Any]) -> str:
    """
    将 Ca/Cp/Cpk 结果格式化为可读字符串。

    参数:
        r: compute_cacp 返回的结果字典
    返回:
        格式化后的文本字符串
    """
    W = RESULT_LINE_WIDTH
    D = FORMAT_CACP_DIGITS
    lines = []
    lines.append("=" * W)
    lines.append("  制程能力分析 (CACP)")
    lines.append("=" * W)
    lines.append("  数据类型：%s" % r["std_type"])
    lines.append("  规格上限 (USL) = %s" % (
        "无" if not math.isfinite(r["usl"]) else "%.*f" % (D, r["usl"])))
    lines.append("  规格下限 (LSL) = %s" % (
        "无" if not math.isfinite(r["lsl"]) else "%.*f" % (D, r["lsl"])))
    lines.append("  数据均值 (X-bar)   = %.*f" % (D, r["mean"]))
    lines.append("  标准差 (σ)         = %.*f" % (D, r["std"]))
    lines.append("-" * W)

    if r["Ca"] is not None:
        ca_grade = _ca_grade(r["Ca"])
        lines.append("  Ca (准确度)     = %+.*f  评价：%s" % (D, r["Ca"], ca_grade))
    else:
        lines.append("  Ca (准确度)     = 不适用（单边规格）")

    if r["Cp"] is not None:
        cp_grade = _cp_cpk_grade(r["Cp"])
        lines.append("  Cp (精密度)     = %.*f  评价：%s" % (D, r["Cp"], cp_grade))
    else:
        lines.append("  Cp (精密度)     = 不适用（单边规格）")

    if r["Cpk"] is not None:
        cpk_grade = _cp_cpk_grade(r["Cpk"])
        lines.append("  Cpk (综合能力)  = %.*f  评价：%s" % (D, r["Cpk"], cpk_grade))
    else:
        lines.append("  Cpk (综合能力)  = 无法计算")

    lines.append("-" * W)
    lines.append("  判定标准参考（AIAG SPC Manual 2nd Ed., Table II.D.1）：")
    lines.append("    Cpk ≥ 1.67 → 优（高精密/6σ 水准/客户严苛要求）")
    lines.append("    1.33 ≤ Cpk < 1.67 → 良（合格量产标准/4σ 水准）")
    lines.append("    1.00 ≤ Cpk < 1.33 → 一般（需持续改进/3σ 水准）")
    lines.append("    Cpk < 1.00 → 差（制程不稳定，需改善）")
    lines.append("=" * W)
    return "\n".join(lines)
