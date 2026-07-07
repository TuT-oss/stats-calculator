"""
数据自动识别与分析模块。

接收 ExcelData 后自动完成：
1. 对每个数值列执行描述性统计分析
2. 自动识别数据分布特征
3. 自动检测异常值和数据质量
4. 生成结构化分析报告

设计原则：无需用户手动选择公式，一键完成分析。
"""

import math
import statistics
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from .excel_reader import ExcelData, SheetData, ColumnInfo, ColumnType
from .calculator import compute_stats


@dataclass
class ColumnAnalysis:
    """单列分析结果。"""
    column_name: str                    # 列名
    sample_size: int                    # 有效样本数
    mean: Optional[float] = None        # 均值
    median: Optional[float] = None      # 中位数
    std_dev: Optional[float] = None     # 样本标准差
    variance: Optional[float] = None    # 样本方差
    min_val: Optional[float] = None     # 最小值
    max_val: Optional[float] = None     # 最大值
    range_val: Optional[float] = None   # 极差
    q1: Optional[float] = None          # 第一四分位数 (Q1)
    q3: Optional[float] = None          # 第三四分位数 (Q3)
    iqr: Optional[float] = None         # 四分位距 (IQR)
    skewness: Optional[float] = None    # 偏度
    outlier_count: int = 0              # 异常值个数（基于 IQR 法）
    normality_hint: str = ""            # 正态性提示
    missing_rate: float = 0.0           # 缺失率 (0~1)


@dataclass
class SheetAnalysis:
    """单张工作表的完整分析结果。"""
    sheet_name: str
    row_count: int
    numeric_analyses: List[ColumnAnalysis] = field(default_factory=list)
    text_columns: List[str] = field(default_factory=list)
    date_columns: List[str] = field(default_factory=list)


@dataclass
class DataAnalysisReport:
    """完整的数据分析报告。"""
    file_path: str
    sheet_count: int
    sheets: Dict[str, SheetAnalysis] = field(default_factory=dict)
    total_numeric_columns: int = 0
    total_text_columns: int = 0

    # 自动生成的关键发现
    key_findings: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


def _compute_quartiles(sorted_data: List[float]) -> tuple:
    """
    计算四分位数（Q1, Q3）。

    方法：使用插值法（与 numpy.percentile 的 linear 方法一致）
    参考：ISO 3534-1:2006, 2.5.4
    """
    n = len(sorted_data)
    if n == 0:
        return (None, None)
    if n == 1:
        return (sorted_data[0], sorted_data[0])

    def percentile(data, p):
        """线性插值计算百分位数。"""
        k = (p / 100.0) * (n - 1)
        f = math.floor(k)
        c = math.ceil(k)
        if f == c:
            return data[int(k)]
        d0 = data[int(f)] * (c - k)
        d1 = data[int(c)] * (k - f)
        return d0 + d1

    return (percentile(sorted_data, 25), percentile(sorted_data, 75))


def _compute_skewness(data: List[float], mean: float) -> float:
    """
    计算偏度 (Skewness)。

    使用样本偏度公式（Fisher-Pearson 标准化系数）：
    g1 = (n/(n-1)(n-2)) * Σ((xi - x̄)/s)³

    参考：
        - ISO 3534-1:2006, 2.5.7
        - AIAG SPC Manual 2nd Ed., Section II.C
    """
    n = len(data)
    if n < 3:
        return 0.0

    s = statistics.stdev(data)
    if s == 0:
        return 0.0

    # 计算标准化三阶矩
    m3 = sum(((x - mean) / s) ** 3 for x in data) / n
    # Fisher-Pearson 调整
    g1 = (n / ((n - 1) * (n - 2))) * sum(((x - mean) / s) ** 3 for x in data)
    return g1


def _detect_outliers_iqr(data: List[float], q1: float, q3: float) -> int:
    """
    基于 IQR 法检测异常值个数。

    规则：
        - 低于 Q1 - 1.5*IQR 或高于 Q3 + 1.5*IQR 视为异常值
    参考：
        - AIAG SPC Manual 2nd Ed., Section II.C.5
        - ISO 16269-4:2010 (异常值检测)

    返回异常值个数。
    """
    if q1 is None or q3 is None:
        return 0
    iqr = q3 - q1
    if iqr == 0:
        return 0

    lower_bound = q1 - 1.5 * iqr
    upper_bound = q3 + 1.5 * iqr
    return sum(1 for x in data if x < lower_bound or x > upper_bound)


def _normality_hint(data: List[float], mean: float, median: float) -> str:
    """
    基于偏度和均值-中位数关系，给出正态性提示。
    正式正态性检验需要更多数据，这里是快速诊断。
    """
    n = len(data)
    if n < 8:
        return "样本量过小，无法判断分布形态"

    sk = _compute_skewness(data, mean)
    abs_sk = abs(sk)

    # 均值与中位数差异的相对程度
    spread = max(abs(mean), abs(median), 1e-9)
    mean_med_diff = abs(mean - median) / spread

    if abs_sk < 0.3 and mean_med_diff < 0.05:
        return "近似正态分布"
    elif abs_sk < 0.7:
        hint = "轻微"
        hint += "右偏" if sk > 0 else "左偏"
        return hint + "，非严格正态"
    elif abs_sk < 1.5:
        hint = "中等"
        hint += "右偏" if sk > 0 else "左偏"
        return hint + "，明显偏离正态"
    else:
        hint = "严重"
        hint += "右偏" if sk > 0 else "左偏"
        return hint + "，非正态分布"


def analyze_sheet(sheet_data: SheetData) -> SheetAnalysis:
    """
    自动分析单张工作表。

    参数:
        sheet_data: SheetData 对象（来自 excel_reader）
    返回:
        SheetAnalysis 对象
    """
    analysis = SheetAnalysis(
        sheet_name=sheet_data.sheet_name,
        row_count=sheet_data.row_count,
        text_columns=[c.name for c in sheet_data.text_columns],
        date_columns=[c.name for c in sheet_data.date_columns],
    )

    for col in sheet_data.numeric_columns:
        vals = col.numeric_values
        if len(vals) < 2:
            analysis.numeric_analyses.append(ColumnAnalysis(
                column_name=col.name,
                sample_size=len(vals),
                normality_hint="样本量不足",
            ))
            continue

        # 使用 calculator 模块计算基本统计量
        stats = compute_stats(vals)
        sorted_vals = sorted(vals)
        q1, q3 = _compute_quartiles(sorted_vals)
        iqr = (q3 - q1) if (q1 is not None and q3 is not None) else None
        outlier_count = _detect_outliers_iqr(vals, q1, q3) if iqr else 0
        missing_rate = col.null_count / col.total_rows if col.total_rows > 0 else 0.0

        col_analysis = ColumnAnalysis(
            column_name=col.name,
            sample_size=stats["n"],
            mean=stats["mean"],
            median=stats["median"],
            std_dev=stats["samp_std"],
            variance=stats["samp_var"],
            min_val=stats["data_min"],
            max_val=stats["data_max"],
            range_val=stats["data_max"] - stats["data_min"],
            q1=q1,
            q3=q3,
            iqr=iqr,
            skewness=_compute_skewness(vals, stats["mean"]),
            outlier_count=outlier_count,
            normality_hint=_normality_hint(vals, stats["mean"], stats["median"]),
            missing_rate=missing_rate,
        )
        analysis.numeric_analyses.append(col_analysis)

    return analysis


def analyze_excel_data(data: ExcelData) -> DataAnalysisReport:
    """
    对完整的 Excel 数据执行自动分析。

    参数:
        data: ExcelData 对象（来自 excel_reader.read_excel）
    返回:
        DataAnalysisReport 包含所有列的分析结果
    """
    report = DataAnalysisReport(
        file_path=data.file_path,
        sheet_count=data.total_sheets,
    )

    for name, sheet_data in data.sheets.items():
        sa = analyze_sheet(sheet_data)
        report.sheets[name] = sa
        report.total_numeric_columns += len(sa.numeric_analyses)
        report.total_text_columns += len(sa.text_columns)

        # 自动生成关键发现
        for ca in sa.numeric_analyses:
            if ca.outlier_count > 0:
                report.key_findings.append(
                    "[%s] '%s' 检测到 %d 个异常值" % (
                        sa.sheet_name, ca.column_name, ca.outlier_count))
            if ca.missing_rate > 0.1:
                report.warnings.append(
                    "[%s] '%s' 缺失率 %.1f%%，建议核查数据来源" % (
                        sa.sheet_name, ca.column_name, ca.missing_rate * 100))
            if ca.normality_hint and "严重" in ca.normality_hint:
                report.warnings.append(
                    "[%s] '%s' %s，建议使用非参数方法" % (
                        sa.sheet_name, ca.column_name, ca.normality_hint))
            if ca.iqr is not None and ca.iqr == 0:
                report.warnings.append(
                    "[%s] '%s' 数据无变异（IQR=0），请检查数据是否有误" % (
                        sa.sheet_name, ca.column_name))

    return report


def format_analysis_report(report: DataAnalysisReport) -> str:
    """
    将分析报告格式化为可读文本。

    参数:
        report: DataAnalysisReport 对象
    返回:
        格式化文本
    """
    from .config import RESULT_LINE_WIDTH as W

    lines = []
    lines.append("=" * W)
    lines.append("  数据分析报告")
    lines.append("=" * W)
    lines.append("  文件：%s" % report.file_path)
    lines.append("  工作表：%d  |  数值列：%d  |  文本列：%d" % (
        report.sheet_count, report.total_numeric_columns, report.total_text_columns))

    if report.key_findings:
        lines.append("-" * W)
        lines.append("  [关键发现]")
        for f in report.key_findings:
            lines.append("    - %s" % f)
    if report.warnings:
        lines.append("  [警告]")
        for w in report.warnings:
            lines.append("    - %s" % w)

    lines.append("-" * W)

    for sname, sa in report.sheets.items():
        lines.append("  [%s]  %d 行" % (sname, sa.row_count))
        if sa.text_columns:
            lines.append("    标识列：%s" % ", ".join(sa.text_columns))
        if sa.date_columns:
            lines.append("    时间列：%s" % ", ".join(sa.date_columns))
        if not sa.numeric_analyses:
            lines.append("    （无数值列，跳过统计）")
        else:
            lines.append("    数据分析：")
            for ca in sa.numeric_analyses:
                outlier_tag = " [%d异常值]" % ca.outlier_count if ca.outlier_count > 0 else ""
                lines.append("      %s (n=%d): 均值=%.3f, 中位数=%.3f, 标准差=%.4f%s" % (
                    ca.column_name, ca.sample_size,
                    ca.mean, ca.median, ca.std_dev,
                    outlier_tag))
                lines.append("        [范围: %.3f ~ %.3f] [Q1=%.3f, Q3=%.3f] [分布: %s]" % (
                    ca.min_val, ca.max_val, ca.q1, ca.q3, ca.normality_hint))

    lines.append("=" * W)
    return "\n".join(lines)
