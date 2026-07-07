"""
Excel 数据读取与解析模块。

读取 .xlsx 文件，自动识别列类型（数值/文本/日期），
将原始数据转换为标准化的分析结构。

依赖: openpyxl (>=3.0)
"""

import datetime
from typing import List, Tuple, Dict, Any, Optional
from dataclasses import dataclass, field
from enum import Enum

# openpyxl 缓导入（以防未安装时友好报错）
try:
    import openpyxl
    from openpyxl import load_workbook
    from openpyxl.worksheet.worksheet import Worksheet
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False


class ColumnType(Enum):
    """列类型枚举。"""
    NUMERIC = "numeric"      # 数值列 → 参与统计分析
    TEXT = "text"            # 文本列 → 作为标签/分组依据
    DATE = "date"            # 日期列 → 时间序列分析
    MIXED = "mixed"          # 混合类型 → 仅作参考
    EMPTY = "empty"          # 空列 → 忽略


@dataclass
class ColumnInfo:
    """单列信息。"""
    name: str                # 列名（表头）
    index: int               # 列索引（0-based）
    col_type: ColumnType     # 识别出的类型
    raw_values: List[Any] = field(default_factory=list)    # 原始值列表
    numeric_values: List[float] = field(default_factory=list)  # 数值（仅 NUMERIC 类型时有效）
    null_count: int = 0      # 空值数量
    total_rows: int = 0      # 总行数


@dataclass
class SheetData:
    """单张工作表数据结构。"""
    sheet_name: str                       # 工作表名称
    row_count: int                        # 数据行数
    columns: List[ColumnInfo]             # 列信息列表
    numeric_columns: List[ColumnInfo] = field(default_factory=list)  # 数值列快捷访问
    text_columns: List[ColumnInfo] = field(default_factory=list)     # 文本列快捷访问
    date_columns: List[ColumnInfo] = field(default_factory=list)     # 日期列快捷访问


@dataclass
class ExcelData:
    """
    完整的 Excel 文件读取结果。
    包含所有工作表的解析数据。
    """
    file_path: str                        # 源文件路径
    sheet_names: List[str]                # 所有工作表名
    sheets: Dict[str, SheetData]          # 工作表名 → SheetData
    total_sheets: int = 0                 # 工作表数量
    errors: List[str] = field(default_factory=list)  # 读取过程中的警告/错误


def _infer_column_type(values: List[Any]) -> ColumnType:
    """
    根据列的值列表自动推断列类型。

    判断逻辑：
    1. 如果超过 80% 的值可转为 float → NUMERIC
    2. 如果超过 50% 的值是 datetime.date/time → DATE
    3. 如果全为空 → EMPTY
    4. 否则 → TEXT（包含混合类型视为 TEXT）
    """
    # 过滤空值
    non_null = [v for v in values if v is not None and v != "" and v != "-"]

    if len(non_null) == 0:
        return ColumnType.EMPTY

    # 统计各类别数量
    numeric_count = 0
    date_count = 0
    for v in non_null:
        if isinstance(v, (int, float)):
            numeric_count += 1
        elif isinstance(v, (datetime.datetime, datetime.date)):
            date_count += 1
        else:
            # 尝试将字符串转为数值
            if isinstance(v, str):
                try:
                    float(v.replace(",", "").replace(" ", ""))
                    numeric_count += 1
                    continue
                except ValueError:
                    pass
            # 非数值非日期 → 视为文本

    total = len(non_null)
    num_ratio = numeric_count / total
    date_ratio = date_count / total

    if num_ratio >= 0.8:
        return ColumnType.NUMERIC
    elif date_ratio >= 0.5:
        return ColumnType.DATE
    else:
        return ColumnType.TEXT


def _safe_float(value: Any) -> Optional[float]:
    """
    安全转换为 float。
    返回 None 表示无法转换。
    """
    if value is None or value == "" or value == "-":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value.replace(",", "").replace(" ", ""))
        except ValueError:
            return None
    return None


def read_excel(file_path: str, max_rows: int = 10000) -> ExcelData:
    """
    读取 Excel 文件，自动解析所有工作表。

    参数:
        file_path: .xlsx 文件路径
        max_rows: 最大读取行数（防止超大文件卡死）

    返回:
        ExcelData 对象，包含所有解析后的数据

    使用示例:
        data = read_excel("test_data.xlsx")
        for sheet in data.sheets.values():
            for col in sheet.numeric_columns:
                print(col.name, col.numeric_values[:5])
    """
    if not HAS_OPENPYXL:
        raise ImportError("需要安装 openpyxl：pip install openpyxl")

    result = ExcelData(
        file_path=file_path,
        sheet_names=[],
        sheets={},
    )

    try:
        wb = load_workbook(file_path, data_only=True, read_only=True)
    except Exception as e:
        raise ValueError(f"无法打开 Excel 文件：{e}")

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        sheet_data = _parse_sheet(ws, sheet_name, max_rows)
        result.sheets[sheet_name] = sheet_data
        result.sheet_names.append(sheet_name)

    result.total_sheets = len(result.sheet_names)
    wb.close()
    return result


def _parse_sheet(ws: Worksheet, sheet_name: str, max_rows: int) -> SheetData:
    """
    解析单个工作表。

    参数:
        ws: openpyxl Worksheet 对象
        sheet_name: 工作表名称
        max_rows: 最大行数

    返回:
        SheetData 对象
    """
    rows_iter = ws.iter_rows(values_only=True)
    columns: List[ColumnInfo] = []

    # 读取表头（第一行）
    try:
        headers = next(rows_iter)
    except StopIteration:
        # 空表
        return SheetData(sheet_name=sheet_name, row_count=0, columns=[])

    # 过滤空表头列（无表头的列跳过）
    valid_headers = []
    valid_indices = []
    for i, h in enumerate(headers):
        if h is not None and str(h).strip() != "":
            valid_headers.append(str(h).strip())
            valid_indices.append(i)
        # 无表头的列直接跳过

    if not valid_headers:
        return SheetData(sheet_name=sheet_name, row_count=0, columns=[])

    # 初始化列信息
    col_values: Dict[int, List[Any]] = {idx: [] for idx in valid_indices}
    for idx in valid_indices:
        columns.append(ColumnInfo(
            name=str(headers[idx]).strip(),
            index=idx,
            col_type=ColumnType.EMPTY,
        ))

    # 读取数据行
    row_count = 0
    for row in rows_iter:
        if row_count >= max_rows:
            break
        all_none = True
        for idx in valid_indices:
            val = row[idx] if idx < len(row) else None
            col_values[idx].append(val)
            if val is not None and val != "":
                all_none = False
        if all_none:
            # 跳过全空行
            continue
        row_count += 1

    # 推断列类型并整理数值
    for i, idx in enumerate(valid_indices):
        raw_vals = col_values[idx]
        col_type = _infer_column_type(raw_vals)
        columns[i].col_type = col_type
        columns[i].raw_values = raw_vals
        columns[i].total_rows = row_count
        columns[i].null_count = sum(
            1 for v in raw_vals if v is None or v == "" or v == "-"
        )

        if col_type == ColumnType.NUMERIC:
            numeric_vals = [_safe_float(v) for v in raw_vals]
            columns[i].numeric_values = [
                v for v in numeric_vals if v is not None
            ]

    # 构建 SheetData
    sheet_data = SheetData(
        sheet_name=sheet_name,
        row_count=row_count,
        columns=columns,
        numeric_columns=[c for c in columns if c.col_type == ColumnType.NUMERIC],
        text_columns=[c for c in columns if c.col_type == ColumnType.TEXT],
        date_columns=[c for c in columns if c.col_type == ColumnType.DATE],
    )

    return sheet_data


def format_excel_summary(data: ExcelData) -> str:
    """
    将 ExcelData 格式化为可读摘要。

    参数:
        data: ExcelData 对象
    返回:
        格式化文本摘要
    """
    from .config import RESULT_LINE_WIDTH as W

    lines = []
    lines.append("=" * W)
    lines.append("  Excel 数据导入报告")
    lines.append("=" * W)
    lines.append("  文件：%s" % data.file_path)
    lines.append("  工作表数：%d" % data.total_sheets)
    lines.append("-" * W)

    for name, sheet in data.sheets.items():
        lines.append("  [%s]  %d 行 × %d 列" % (
            name, sheet.row_count, len(sheet.columns)))
        if sheet.numeric_columns:
            num_names = ", ".join(c.name for c in sheet.numeric_columns[:5])
            if len(sheet.numeric_columns) > 5:
                num_names += "... 共%d列" % len(sheet.numeric_columns)
            lines.append("    数值列：%s" % num_names)
        if sheet.text_columns:
            txt_names = ", ".join(c.name for c in sheet.text_columns[:3])
            if len(sheet.text_columns) > 3:
                txt_names += "... 共%d列" % len(sheet.text_columns)
            lines.append("    文本列：%s" % txt_names)
        lines.append("")

    lines.append("=" * W)
    return "\n".join(lines)
