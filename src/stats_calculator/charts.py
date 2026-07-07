"""
图表自动生成模块。

根据数据分析结果自动生成统计图表：
1. 直方图 + 正态分布拟合曲线
2. 箱线图（带异常值标注）
3. 描述性统计汇总

设计原则：无需用户配置，传入数据自动出图。
"""

import io
import os
import math
from typing import List, Optional

from .excel_reader import ColumnInfo, ColumnType
from .data_analyzer import ColumnAnalysis, SheetAnalysis

# matplotlib 使用 Agg 后端（无 GUI 依赖，支持保存到内存）
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

# 解决 matplotlib 中文显示问题
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# 图表默认尺寸
FIG_WIDTH = 8
FIG_HEIGHT = 5
DPI = 120


def _histogram_with_curve(
    values: List[float],
    column_name: str,
    mean: float,
    std: float,
) -> plt.Figure:
    """
    绘制直方图 + 正态分布拟合曲线。

    参数:
        values: 数值列表
        column_name: 列名（用于标题）
        mean: 均值
        std: 标准差
    返回:
        matplotlib Figure 对象
    """
    fig, ax = plt.subplots(figsize=(FIG_WIDTH, FIG_HEIGHT))

    # 确定合适的组数（Freedman-Diaconis 法则参考）
    n = len(values)
    if n <= 10:
        bins = 5
    else:
        iqr = max(
            sorted(values)[int(n * 0.75)] - sorted(values)[int(n * 0.25)],
            1e-9,
        )
        bin_width = 2 * iqr / (n ** (1 / 3))
        data_range = max(values) - min(values)
        bins = max(5, min(30, int(data_range / bin_width)))

    # 绘制直方图
    ax.hist(values, bins=bins, density=True, alpha=0.6,
            color="#1a73e8", edgecolor="white", linewidth=0.5,
            label="实际分布")

    # 绘制正态拟合曲线
    if std > 0:
        x_min = min(values) - 1 * std
        x_max = max(values) + 1 * std
        x = [x_min + (x_max - x_min) * i / 200 for i in range(201)]
        y = [
            (1 / (std * math.sqrt(2 * math.pi))) *
            math.exp(-0.5 * ((xi - mean) / std) ** 2)
            for xi in x
        ]
        ax.plot(x, y, "r-", linewidth=2, label="正态拟合曲线")

    ax.set_xlabel(column_name)
    ax.set_ylabel("概率密度")
    ax.set_title("直方图 — %s (n=%d)" % (column_name, n))
    ax.legend(loc="best")
    ax.grid(axis="y", alpha=0.3)

    fig.tight_layout()
    return fig


def _boxplot(values: List[float], column_name: str) -> plt.Figure:
    """
    绘制箱线图。

    参数:
        values: 数值列表
        column_name: 列名
    返回:
        matplotlib Figure 对象
    """
    fig, ax = plt.subplots(figsize=(FIG_WIDTH, FIG_HEIGHT))

    bp = ax.boxplot(values, vert=True, patch_artist=True,
                    widths=0.4,
                    boxprops=dict(facecolor="#1a73e8", alpha=0.5),
                    medianprops=dict(color="red", linewidth=2),
                    whiskerprops=dict(linewidth=1.5),
                    flierprops=dict(marker="o", markerfacecolor="red",
                                    markersize=6, alpha=0.6))

    ax.set_ylabel(column_name)
    ax.set_title("箱线图 — %s (n=%d)" % (column_name, len(values)))
    ax.grid(axis="y", alpha=0.3)
    ax.set_xticks([])

    # 添加统计标注
    stats_text = "n=%d" % len(values)
    ax.text(0.95, 0.95, stats_text, transform=ax.transAxes,
            fontsize=9, verticalalignment="top", horizontalalignment="right",
            bbox=dict(boxstyle="round", facecolor="white", alpha=0.8))

    fig.tight_layout()
    return fig


def generate_column_charts(
    values: List[float],
    column_name: str,
    mean: float,
    std: float,
) -> List[bytes]:
    """
    为单列数据生成所有图表，返回 PNG 字节流列表。

    参数:
        values: 数值列表
        column_name: 列名
        mean: 均值
        std: 标准差
    返回:
        PNG 图片字节流列表 [直方图, 箱线图]
    """
    charts = []

    # 直方图 + 正态拟合
    fig_hist = _histogram_with_curve(values, column_name, mean, std)
    buf_hist = io.BytesIO()
    fig_hist.savefig(buf_hist, format="png", dpi=DPI)
    buf_hist.seek(0)
    charts.append(buf_hist.getvalue())
    plt.close(fig_hist)

    # 箱线图
    fig_box = _boxplot(values, column_name)
    buf_box = io.BytesIO()
    fig_box.savefig(buf_box, format="png", dpi=DPI)
    buf_box.seek(0)
    charts.append(buf_box.getvalue())
    plt.close(fig_box)

    return charts


def save_charts_to_folder(
    values: List[float],
    column_name: str,
    mean: float,
    std: float,
    output_dir: str,
    prefix: str = "",
) -> List[str]:
    """
    生成图表并保存到指定文件夹。

    参数:
        values: 数值列表
        column_name: 列名（用于文件名）
        mean: 均值
        std: 标准差
        output_dir: 输出文件夹路径
        prefix: 文件名前缀（如工作表名）
    返回:
        保存的文件路径列表
    """
    os.makedirs(output_dir, exist_ok=True)
    safe_name = column_name.replace("/", "_").replace("\\", "_").replace(" ", "_")
    tag = "%s_%s" % (prefix, safe_name) if prefix else safe_name

    charts = generate_column_charts(values, column_name, mean, std)
    paths = []

    hist_path = os.path.join(output_dir, "%s_histogram.png" % tag)
    with open(hist_path, "wb") as f:
        f.write(charts[0])
    paths.append(hist_path)

    box_path = os.path.join(output_dir, "%s_boxplot.png" % tag)
    with open(box_path, "wb") as f:
        f.write(charts[1])
    paths.append(box_path)

    return paths
