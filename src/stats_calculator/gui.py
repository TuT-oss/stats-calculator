"""
图形界面模块 (tkinter) — R&D Data Analyzer 主界面。

功能整合：
1. 基本统计量计算（保留 v2.x 功能）
2. CACP 制程能力分析（保留 v2.x 功能）
3. Excel 数据导入与自动分析（v3.0 新增）
4. 图表自动生成与预览（v3.0 新增）
"""

import math
import os
import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox, Menu, Toplevel, StringVar
from typing import Optional, Dict, Any, List

from . import __version__, __app_name__, __app_name_cn__
from .calculator import compute_stats, format_result, parse_numbers
from .cacp import compute_cacp, format_cacp_result
from .config import (
    MAIN_WINDOW_WIDTH,
    MAIN_WINDOW_HEIGHT,
    COLOR_PRIMARY,
    COLOR_PRIMARY_HOVER,
    COLOR_ACCENT,
    COLOR_ACCENT_HOVER,
    COLOR_BG_LIGHT,
    COLOR_BORDER,
    COLOR_TEXT_SECONDARY,
    COLOR_TEXT_DARK,
    COLOR_STATUS_BG,
    COLOR_VERSION,
    FONT_MONO,
    FONT_DEFAULT,
    FONT_MONO_SIZE_SMALL,
    FONT_MONO_SIZE_MEDIUM,
    FONT_MONO_SIZE_TINY,
    FONT_DEFAULT_SIZE_SMALL,
    FONT_DEFAULT_SIZE_MEDIUM,
    FONT_DEFAULT_SIZE_LARGE,
    PAD_SMALL,
    PAD_MEDIUM,
    PAD_LARGE,
    PAD_XLARGE,
    ABOUT_DIALOG_SIZE,
    CACP_DIALOG_SIZE,
    CACP_ENTRY_WIDTH,
    RESULT_TEXT_HEIGHT,
)


class AboutDialog:
    """关于对话框——显示软件版本、版权和新版特性。"""

    def __init__(self, parent: tk.Widget) -> None:
        dlg = Toplevel(parent)
        dlg.title("关于")
        dlg.geometry(ABOUT_DIALOG_SIZE)
        dlg.resizable(False, False)
        dlg.transient(parent)
        dlg.grab_set()

        info = (
            "%s  v%s (%s)\n\n"
            "面向材料研发与质量工程师的\n"
            "Excel 实验数据分析工具。\n\n"
            "核心能力：\n"
            "  1. 读取 Excel 数据\n"
            "  2. 自动识别数据类型\n"
            "  3. 自动统计分析\n"
            "  4. 自动生成图表\n\n"
            "版本管理：语义化版本号 (SemVer)\n"
        ) % (__app_name__, __version__, __app_name_cn__)

        lbl = tk.Label(dlg, text=info, justify="left", padx=20, pady=20)
        lbl.pack(fill="both", expand=True)
        tk.Button(dlg, text="确定", command=dlg.destroy, width=12).pack(pady=(0, 16))


class CacpInputDialog:
    """CACP 参数输入对话框——输入 USL/LSL 并选择标准差类型。"""

    def __init__(
        self,
        parent: tk.Widget,
        data_mean: float,
        data_std: float,
        data_n: int,
    ) -> None:
        self.result: Optional[Dict[str, Any]] = None
        dlg = Toplevel(parent)
        dlg.title("CACP 制程能力参数")
        dlg.geometry(CACP_DIALOG_SIZE)
        dlg.resizable(False, False)
        dlg.transient(parent)
        dlg.grab_set()

        frame = tk.Frame(dlg, padx=PAD_XLARGE, pady=PAD_LARGE)
        frame.pack(fill="both", expand=True)

        # 提示标题
        tk.Label(
            frame,
            text="请输入规格上下限，点击确认计算 Ca / Cp / Cpk",
            font=(FONT_DEFAULT, FONT_DEFAULT_SIZE_MEDIUM),
        ).grid(row=0, column=0, columnspan=3, pady=(0, 12))

        # --- USL (规格上限) ---
        tk.Label(frame, text="USL (规格上限):").grid(
            row=1, column=0, sticky="e", padx=(0, PAD_MEDIUM), pady=PAD_SMALL)
        self.usl_var = StringVar()
        tk.Entry(
            frame, textvariable=self.usl_var, width=CACP_ENTRY_WIDTH,
            font=(FONT_MONO, FONT_MONO_SIZE_MEDIUM),
        ).grid(row=1, column=1, pady=PAD_SMALL)
        tk.Label(
            frame, text="（可填∞表示无上限）",
            fg=COLOR_TEXT_SECONDARY, font=(FONT_DEFAULT, FONT_DEFAULT_SIZE_SMALL),
        ).grid(row=1, column=2, padx=(6, 0))

        # --- LSL (规格下限) ---
        tk.Label(frame, text="LSL (规格下限):").grid(
            row=2, column=0, sticky="e", padx=(0, PAD_MEDIUM), pady=PAD_SMALL)
        self.lsl_var = StringVar()
        tk.Entry(
            frame, textvariable=self.lsl_var, width=CACP_ENTRY_WIDTH,
            font=(FONT_MONO, FONT_MONO_SIZE_MEDIUM),
        ).grid(row=2, column=1, pady=PAD_SMALL)
        tk.Label(
            frame, text="（可填-∞表示无下限）",
            fg=COLOR_TEXT_SECONDARY, font=(FONT_DEFAULT, FONT_DEFAULT_SIZE_SMALL),
        ).grid(row=2, column=2, padx=(6, 0))

        # 分隔线
        sep = tk.Frame(frame, height=1, bg=COLOR_BORDER)
        sep.grid(row=3, column=0, columnspan=3, sticky="ew", pady=10)

        # 数据来源信息（只读展示）
        tk.Label(
            frame, text="数据来源：",
            font=(FONT_DEFAULT, FONT_DEFAULT_SIZE_MEDIUM, "bold"),
        ).grid(row=4, column=0, columnspan=3, sticky="w", pady=(0, PAD_SMALL))

        info_text = "均值 (X-bar) = %.4f    标准差 (sigma) = %.4f    数据量 (n) = %d" % (
            data_mean, data_std, data_n)
        tk.Label(
            frame, text=info_text,
            font=(FONT_MONO, FONT_MONO_SIZE_SMALL),
            fg=COLOR_TEXT_DARK, bg=COLOR_STATUS_BG,
            anchor="w", padx=6, pady=PAD_SMALL,
        ).grid(row=5, column=0, columnspan=3, sticky="ew", pady=2)

        # 标准差类型选择
        self.use_pop = StringVar(value="1")
        tk.Radiobutton(
            frame, text="使用总体标准差 (sigma)",
            variable=self.use_pop, value="1",
        ).grid(row=6, column=0, columnspan=3, sticky="w", pady=(6, 0))
        tk.Radiobutton(
            frame, text="使用样本标准差 (s)",
            variable=self.use_pop, value="0",
        ).grid(row=7, column=0, columnspan=3, sticky="w")

        # 按钮区域
        btn_frame = tk.Frame(frame)
        btn_frame.grid(row=8, column=0, columnspan=3, pady=(PAD_LARGE, 0))

        tk.Button(
            btn_frame, text="确认计算",
            command=lambda: self._confirm(dlg, data_mean, data_std, data_n),
            bg=COLOR_PRIMARY, fg="white",
            font=(FONT_DEFAULT, FONT_DEFAULT_SIZE_MEDIUM, "bold"),
            relief="flat", padx=16, pady=PAD_SMALL, cursor="hand2",
            activebackground=COLOR_PRIMARY_HOVER, activeforeground="white",
        ).pack(side="left", padx=(0, 12))

        tk.Button(
            btn_frame, text="取消", command=dlg.destroy,
            relief="flat", padx=16,
        ).pack(side="left")

        self.dlg = dlg

    def _confirm(
        self,
        dlg: Toplevel,
        data_mean: float,
        data_std: float,
        data_n: int,
    ) -> None:
        """用户点击确认，校验输入并计算 CACP。"""
        usl_str = self.usl_var.get().strip()
        lsl_str = self.lsl_var.get().strip()

        if not usl_str or not lsl_str:
            messagebox.showwarning("提示", "请填写 USL 和 LSL！")
            return

        # 解析 USL（支持 ∞, inf 等写法）
        if usl_str in ("∞", "inf", "Inf", "INF"):
            usl = float("inf")
        else:
            try:
                usl = float(usl_str)
            except ValueError:
                messagebox.showerror("错误", "USL 格式无效：%s" % usl_str)
                return

        # 解析 LSL（支持 -∞ 等写法）
        if lsl_str in ("-∞", "-inf", "-Inf", "-INF", "∞", "inf", "Inf", "INF"):
            lsl = float("-inf") if lsl_str.startswith("-") else float("inf")
        else:
            try:
                lsl = float(lsl_str)
            except ValueError:
                messagebox.showerror("错误", "LSL 格式无效：%s" % lsl_str)
                return

        # 校验规格边界
        if math.isfinite(usl) and math.isfinite(lsl) and usl <= lsl:
            messagebox.showerror("错误", "USL 必须大于 LSL！")
            return

        use_pop = self.use_pop.get() == "1"
        # 如果选择样本标准差，从总体标准差反算
        std = data_std if use_pop else (
            data_std * math.sqrt(data_n / (data_n - 1)) if data_n > 1 else data_std
        )

        try:
            self.result = compute_cacp(data_mean, std, usl, lsl, use_pop)
            dlg.destroy()
        except ValueError as e:
            messagebox.showerror("计算错误", str(e))


class ChartPreviewWindow:
    """图表预览窗口——以弹出窗口显示生成的图表图片。"""

    def __init__(self, parent: tk.Widget, title: str, png_data: bytes) -> None:
        """
        参数:
            parent: 父窗口
            title: 窗口标题
            png_data: PNG 图表的字节数据
        """
        win = Toplevel(parent)
        win.title(title)
        win.transient(parent)

        # 将 PNG 数据保存为临时文件并显示
        import tempfile
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".png")
        tmp.write(png_data)
        tmp.close()
        self._tmp_path = tmp.name

        # 使用 tkinter 的 PhotoImage 显示
        img = tk.PhotoImage(file=self._tmp_path)
        lbl = tk.Label(win, image=img)
        lbl.image = img  # 保持引用
        lbl.pack(padx=10, pady=10)

        tk.Button(win, text="关闭", command=lambda: self._close(win)).pack(pady=(0, 10))

    def _close(self, win: Toplevel) -> None:
        """关闭窗口并清理临时文件。"""
        try:
            os.unlink(self._tmp_path)
        except Exception:
            pass
        win.destroy()


class StatsApp:
    """主应用程序类——管理 GUI 界面和用户交互。"""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("%s v%s — %s" % (__app_name__, __version__, __app_name_cn__))
        root.geometry("%dx%d" % (MAIN_WINDOW_WIDTH, MAIN_WINDOW_HEIGHT))
        root.minsize(MAIN_WINDOW_WIDTH, MAIN_WINDOW_HEIGHT)

        # ---- 内部状态 ----
        # 手动输入计算的缓存（供 CACP 使用）
        self._last_mean: Optional[float] = None
        self._last_std: Optional[float] = None
        self._last_n: Optional[int] = None

        # Excel 分析结果的缓存
        self._current_excel_data: Any = None  # ExcelData
        self._current_report: Any = None      # DataAnalysisReport

        self._build_menu()
        self._build_widgets()
        self._bind_shortcuts()

    # =========================================================================
    # 菜单栏
    # =========================================================================

    def _build_menu(self) -> None:
        """构建菜单栏。"""
        menubar = Menu(self.root)
        self.root.config(menu=menubar)

        # 文件菜单
        file_menu = Menu(menubar, tearoff=False)
        file_menu.add_command(label="从 Excel 导入 (Ctrl+E)", command=self.load_excel)
        file_menu.add_command(label="从文本文件加载 (Ctrl+O)", command=self.load_file)
        file_menu.add_separator()
        file_menu.add_command(label="清空所有", command=self.clear_all)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=self.root.quit)
        menubar.add_cascade(label="文件", menu=file_menu)

        # 分析菜单
        analyze_menu = Menu(menubar, tearoff=False)
        analyze_menu.add_command(label="计算统计量 (Enter)", command=self.calculate)
        analyze_menu.add_command(label="CACP 制程能力分析 (Ctrl+C)", command=self.cacp_analysis)
        analyze_menu.add_command(label="自动分析 Excel 数据", command=self.auto_analyze_excel)
        menubar.add_cascade(label="分析", menu=analyze_menu)

        # 帮助菜单
        help_menu = Menu(menubar, tearoff=False)
        help_menu.add_command(label="关于", command=self.show_about)
        menubar.add_cascade(label="帮助", menu=help_menu)

    # =========================================================================
    # 界面组件
    # =========================================================================

    def _build_widgets(self) -> None:
        """构建界面组件。"""
        root = self.root

        # ===== 输入/操作按钮区 =====
        action_frame = tk.Frame(root)
        action_frame.pack(fill="x", padx=PAD_LARGE, pady=(PAD_LARGE, PAD_SMALL))

        # 主操作按钮组
        tk.Button(
            action_frame, text="导入 Excel 数据", command=self.load_excel,
            bg=COLOR_PRIMARY, fg="white",
            font=(FONT_DEFAULT, FONT_DEFAULT_SIZE_LARGE, "bold"),
            relief="flat", padx=14, pady=5, cursor="hand2",
            activebackground=COLOR_PRIMARY_HOVER, activeforeground="white",
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            action_frame, text="自动分析", command=self.auto_analyze_excel,
            bg="#34a853", fg="white",
            font=(FONT_DEFAULT, FONT_DEFAULT_SIZE_LARGE, "bold"),
            relief="flat", padx=14, pady=5, cursor="hand2",
            activebackground="#2d9249", activeforeground="white",
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            action_frame, text="计算统计量", command=self.calculate,
            font=(FONT_DEFAULT, FONT_DEFAULT_SIZE_MEDIUM),
            relief="flat", padx=12, pady=5,
        ).pack(side="left", padx=(0, 8))

        tk.Button(
            action_frame, text="CACP 分析", command=self.cacp_analysis,
            bg=COLOR_ACCENT, fg="white",
            font=(FONT_DEFAULT, FONT_DEFAULT_SIZE_MEDIUM, "bold"),
            relief="flat", padx=12, pady=5, cursor="hand2",
            activebackground=COLOR_ACCENT_HOVER, activeforeground="white",
        ).pack(side="left")

        # ===== 数据输入区域（保留，兼容手动输入）=====
        input_frame = tk.LabelFrame(root, text=" 数据输入（或导入 Excel）", padx=PAD_MEDIUM, pady=6)
        input_frame.pack(fill="both", padx=PAD_LARGE, pady=PAD_SMALL)

        self.text_input = scrolledtext.ScrolledText(
            input_frame, height=6, wrap="word",
            font=(FONT_MONO, FONT_MONO_SIZE_MEDIUM),
        )
        self.text_input.pack(fill="both")

        # ===== 结果显示区域 =====
        result_frame = tk.LabelFrame(root, text=" 结果输出 ", padx=PAD_MEDIUM, pady=6)
        result_frame.pack(fill="both", padx=PAD_LARGE, pady=PAD_SMALL, expand=True)

        self.result_text = scrolledtext.ScrolledText(
            result_frame, height=RESULT_TEXT_HEIGHT, wrap="word",
            font=(FONT_MONO, FONT_MONO_SIZE_MEDIUM),
            bg=COLOR_BG_LIGHT, state="normal",
        )
        self.result_text.pack(fill="both", expand=True)

        # ===== 底部状态栏 =====
        status_frame = tk.Frame(root)
        status_frame.pack(fill="x", padx=PAD_LARGE, pady=(PAD_SMALL, PAD_MEDIUM))

        tk.Label(
            status_frame, text="v%s" % __version__,
            fg=COLOR_VERSION, font=(FONT_MONO, FONT_MONO_SIZE_TINY),
        ).pack(side="right", padx=(0, PAD_SMALL))

        self.status_var = StringVar()
        self.status_var.set("就绪 - 请导入 Excel 或手动输入数据")
        tk.Label(
            status_frame, textvariable=self.status_var,
            bd=1, relief="sunken", anchor="w",
        ).pack(fill="x", expand=True)

    def _bind_shortcuts(self) -> None:
        """绑定快捷键。"""
        self.root.bind("<Control-o>", lambda e: self.load_file())
        self.root.bind("<Control-e>", lambda e: self.load_excel())
        self.root.bind("<Return>", lambda e: self.calculate())
        self.root.bind("<Control-c>", lambda e: self.cacp_analysis())

    # =========================================================================
    # 操作：文件与数据加载
    # =========================================================================

    def load_file(self, event: Optional[tk.Event] = None) -> None:
        """从文本文件加载数据（保留 v2.x 兼容）。"""
        path = filedialog.askopenfilename(
            title="选择数据文件",
            filetypes=[
                ("文本文件", "*.txt *.csv"),
                ("所有文件", "*.*"),
            ],
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8-sig") as f:
                content = f.read()
            self.text_input.delete("1.0", "end")
            self.text_input.insert("1.0", content)
            self.status_var.set("已加载：" + path)
        except Exception as e:
            messagebox.showerror("读取失败", str(e))

    def load_excel(self, event: Optional[tk.Event] = None) -> None:
        """导入 Excel 文件并显示数据摘要。"""
        path = filedialog.askopenfilename(
            title="选择 Excel 数据文件",
            filetypes=[
                ("Excel 文件", "*.xlsx"),
                ("所有文件", "*.*"),
            ],
        )
        if not path:
            return

        # 延迟导入（只在需要时加载 excel_reader）
        from .excel_reader import read_excel, format_excel_summary

        try:
            self._current_excel_data = read_excel(path, max_rows=50000)
        except Exception as e:
            messagebox.showerror("读取失败", "无法打开 Excel 文件：\n%s" % str(e))
            return

        # 显示摘要
        summary = format_excel_summary(self._current_excel_data)
        summary += "\n\n提示：点击「自动分析」查看详细统计结果。"
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", summary)

        # 清空旧的分析缓存
        self._current_report = None

        # 如果有数值列且有足够数据，自动预填文本区第一列数据
        for sheet_data in self._current_excel_data.sheets.values():
            if sheet_data.numeric_columns:
                first_col = sheet_data.numeric_columns[0]
                preview_vals = first_col.numeric_values[:20]
                if preview_vals:
                    preview_text = "\n".join(str(v) for v in preview_vals)
                    self.text_input.delete("1.0", "end")
                    self.text_input.insert("1.0", preview_text)
                break

        self.status_var.set(
            "已导入：%s （%d 个工作表）" % (
                os.path.basename(path), self._current_excel_data.total_sheets))

    def clear_all(self) -> None:
        """清空所有输入、结果和缓存。"""
        self.text_input.delete("1.0", "end")
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self._last_mean = self._last_std = self._last_n = None
        self._current_excel_data = None
        self._current_report = None
        self.status_var.set("已清空")

    def show_about(self) -> None:
        """显示关于对话框。"""
        AboutDialog(self.root)

    # =========================================================================
    # 操作：统计计算
    # =========================================================================

    def calculate(self) -> None:
        """执行基本统计量计算（保留 v2.x 功能）。"""
        raw = self.text_input.get("1.0", "end-1c").strip()
        if not raw:
            messagebox.showwarning("提示", "请先输入数据或导入 Excel！")
            return

        nums, errors = parse_numbers(raw)
        if not nums:
            messagebox.showerror("错误", "没有找到有效数字，请检查输入。")
            return

        result = compute_stats(nums)
        output = format_result(result)

        # 保存统计值供 CACP 使用（默认使用总体标准差）
        self._last_mean = result["mean"]
        self._last_std = result["pop_std"]
        self._last_n = result["n"]

        # 附加警告信息
        if errors:
            preview = ", ".join(repr(e) for e in errors[:5])
            if len(errors) > 5:
                preview += "... 共 %d 个无效项" % len(errors)
            output += "\n\n警告：以下内容无法解析为数字：" + preview

        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", output)
        self.status_var.set(
            "计算完成 — 共 %d 个有效数值 | Ctrl+C 启动 CACP" % result["n"])

    # =========================================================================
    # 操作：CACP 制程能力分析
    # =========================================================================

    def cacp_analysis(self) -> None:
        """打开 CACP 制程能力分析对话框（保留 v2.x 功能）。"""
        if self._last_mean is None:
            messagebox.showinfo(
                "提示",
                "请先点击「计算统计量」，再使用 CACP 分析。\n"
                "系统会自动使用已计算的均值和标准差。",
            )
            return

        dlg = CacpInputDialog(self.root, self._last_mean, self._last_std, self._last_n)
        self.root.wait_window(dlg.dlg)

        if dlg.result is None:
            return

        output = format_cacp_result(dlg.result)
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", output)
        self.status_var.set("CACP 分析完成")

    # =========================================================================
    # 操作：自动分析 Excel 数据（v3.0 核心功能）
    # =========================================================================

    def auto_analyze_excel(self) -> None:
        """自动分析已导入的 Excel 数据，生成统计报告和图表。"""
        if self._current_excel_data is None:
            messagebox.showinfo(
                "提示",
                "请先点击「导入 Excel 数据」选择文件。\n"
                "系统会自动完成全部分析。",
            )
            return

        from .data_analyzer import analyze_excel_data, format_analysis_report

        try:
            self._current_report = analyze_excel_data(self._current_excel_data)
        except Exception as e:
            messagebox.showerror("分析失败", str(e))
            return

        # 显示文本报告
        report_text = format_analysis_report(self._current_report)
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", report_text)

        # 自动生成图表（对每个数值列生成并弹出预览）
        self._auto_generate_charts()

        sheet_count = self._current_report.sheet_count
        num_count = self._current_report.total_numeric_columns
        self.status_var.set(
            "分析完成 — %d 个工作表，%d 个数值列，图表已生成" % (
                sheet_count, num_count))

    def _auto_generate_charts(self) -> None:
        """
        自动生成图表并弹出预览窗口。
        对每张表的每个数值列，生成直方图和箱线图。
        """
        from .charts import generate_column_charts

        if not self._current_report:
            return

        for sname, sa in self._current_report.sheets.items():
            for ca in sa.numeric_analyses:
                # 从 ExcelData 中取原始数值
                sheet_data = self._current_excel_data.sheets.get(sname)
                if not sheet_data:
                    continue
                col = next(
                    (c for c in sheet_data.numeric_columns if c.name == ca.column_name),
                    None,
                )
                if not col or len(col.numeric_values) < 3:
                    continue

                try:
                    charts = generate_column_charts(
                        col.numeric_values,
                        ca.column_name,
                        ca.mean,
                        ca.std_dev,
                    )
                    # 弹出直方图预览
                    ChartPreviewWindow(
                        self.root,
                        "直方图 — %s [%s]" % (ca.column_name, sname),
                        charts[0],
                    )
                except Exception:
                    # 图表生成失败不阻断主流程
                    pass


def launch(root: Optional[tk.Tk] = None) -> None:
    """启动应用程序。"""
    if root is None:
        root = tk.Tk()
    app = StatsApp(root)
    root.mainloop()
