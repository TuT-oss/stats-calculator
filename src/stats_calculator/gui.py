"""图形界面模块 (tkinter) — 支持基础统计 + CACP 制程能力分析"""

import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox, Menu, Toplevel, StringVar
from . import __version__, __app_name__
from .calculator import compute_stats, format_result, parse_numbers
from .cacp import compute_cacp, format_cacp_result


class AboutDialog:
    def __init__(self, parent):
        dlg = Toplevel(parent)
        dlg.title("关于")
        dlg.geometry("420x280")
        dlg.resizable(False, False)
        dlg.transient(parent)
        dlg.grab_set()

        info = (
            "%s  v%s\n\n"
            "一个简单易用的统计量计算工具。\n"
            "支持处理成百上千个数据，计算 8 种统计量。\n"
            "内置 CACP 制程能力分析（Ca / Cp / Cpk）。\n\n"
            "版本管理：语义化版本号 (SemVer)\n"
        ) % (__app_name__, __version__)

        lbl = tk.Label(dlg, text=info, justify="left", padx=20, pady=20)
        lbl.pack(fill="both", expand=True)
        tk.Button(dlg, text="确定", command=dlg.destroy, width=12).pack(pady=(0, 16))


class CacpInputDialog:
    """CACP 参数输入对话框。"""

    def __init__(self, parent, data_mean, data_std, data_n):
        self.result = None
        dlg = Toplevel(parent)
        dlg.title("CACP 制程能力参数")
        dlg.geometry("480x340")
        dlg.resizable(False, False)
        dlg.transient(parent)
        dlg.grab_set()

        frame = tk.Frame(dlg, padx=18, pady=14)
        frame.pack(fill="both", expand=True)

        # 提示
        tk.Label(frame, text="请输入规格上下限，点击确认计算 Ca / Cp / Cpk",
                 font=("TkDefaultFont", 10)).grid(row=0, column=0, columnspan=3, pady=(0, 12))

        # USL
        tk.Label(frame, text="USL (规格上限):").grid(row=1, column=0, sticky="e", padx=(0, 8), pady=4)
        self.usl_var = StringVar()
        tk.Entry(frame, textvariable=self.usl_var, width=18, font=("Consolas", 10)).grid(row=1, column=1, pady=4)
        tk.Label(frame, text="（可填 ∞ 表示无上限）", fg="#888", font=("TkDefaultFont", 9)).grid(row=1, column=2, padx=(6, 0))

        # LSL
        tk.Label(frame, text="LSL (规格下限):").grid(row=2, column=0, sticky="e", padx=(0, 8), pady=4)
        self.lsl_var = StringVar()
        tk.Entry(frame, textvariable=self.lsl_var, width=18, font=("Consolas", 10)).grid(row=2, column=1, pady=4)
        tk.Label(frame, text="（可填 -∞ 表示无下限）", fg="#888", font=("TkDefaultFont", 9)).grid(row=2, column=2, padx=(6, 0))

        # 分隔线
        ttk_sep = tk.Frame(frame, height=1, bg="#ccc")
        ttk_sep.grid(row=3, column=0, columnspan=3, sticky="ew", pady=10)

        # 预填的统计值（只读）
        tk.Label(frame, text="数据来源：", font=("TkDefaultFont", 10, "bold")).grid(
            row=4, column=0, columnspan=3, sticky="w", pady=(0, 4))

        info_text = "均值 (X-bar) = %.4f    标准差 (sigma) = %.4f    数据量 (n) = %d" % (data_mean, data_std, data_n)
        tk.Label(frame, text=info_text, font=("Consolas", 9), fg="#333",
                 bg="#f0f0f0", anchor="w", padx=6, pady=4).grid(
            row=5, column=0, columnspan=3, sticky="ew", pady=2)

        # 标准差类型选择
        self.use_pop = StringVar(value="1")
        tk.Radiobutton(frame, text="使用总体标准差 (sigma)", variable=self.use_pop,
                       value="1").grid(row=6, column=0, columnspan=3, sticky="w", pady=(6, 0))
        tk.Radiobutton(frame, text="使用样本标准差 (s)", variable=self.use_pop,
                       value="0").grid(row=7, column=0, columnspan=3, sticky="w")

        # 按钮
        btn_frame = tk.Frame(frame)
        btn_frame.grid(row=8, column=0, columnspan=3, pady=(14, 0))

        tk.Button(btn_frame, text="确认计算",
                  command=lambda: self._confirm(dlg, data_mean, data_std, data_n),
                  bg="#1a73e8", fg="white", font=("TkDefaultFont", 10, "bold"),
                  relief="flat", padx=16, pady=4, cursor="hand2",
                  activebackground="#1557b0", activeforeground="white"
                  ).pack(side="left", padx=(0, 12))

        tk.Button(btn_frame, text="取消", command=dlg.destroy,
                  relief="flat", padx=16).pack(side="left")

        self.dlg = dlg

    def _confirm(self, dlg, data_mean, data_std, data_n):
        """用户点击确认，校验并计算。"""
        usl_str = self.usl_var.get().strip()
        lsl_str = self.lsl_var.get().strip()

        if not usl_str or not lsl_str:
            messagebox.showwarning("提示", "请填写 USL 和 LSL！")
            return

        # 解析 USL
        if usl_str in ("∞", "inf", "Inf", "INF"):
            usl = float("inf")
        else:
            try:
                usl = float(usl_str)
            except ValueError:
                messagebox.showerror("错误", "USL 格式错误，请输入数字或 ∞")
                return

        # 解析 LSL
        if lsl_str in ("-∞", "-inf", "-Inf", "-INF"):
            lsl = float("-inf")
        else:
            try:
                lsl = float(lsl_str)
            except ValueError:
                messagebox.showerror("错误", "LSL 格式错误，请输入数字或 -∞")
                return

        if usl <= lsl and math.isfinite(usl) and math.isfinite(lsl):
            messagebox.showerror("错误", "USL 必须大于 LSL！")
            return

        use_pop = self.use_pop.get() == "1"
        if not use_pop and data_n < 2:
            messagebox.showerror("错误", "使用样本标准差时，数据量需要至少为 2。")
            return

        import math
        use_population_std = self.use_pop.get() == "1"

        try:
            result = compute_cacp(
                mean=data_mean,
                std=data_std,
                usl=usl,
                lsl=lsl,
                use_population_std=use_population_std,
            )
            self.result = result
            dlg.destroy()
        except ValueError as e:
            messagebox.showerror("错误", str(e))


class StatsApp:
    def __init__(self, root):
        self.root = root
        root.title("%s  v%s" % (__app_name__, __version__))
        root.geometry("760x700")
        root.minsize(600, 540)

        # 存储当前数据的统计值，供 CACP 使用
        self._last_mean = None
        self._last_std = None
        self._last_n = None

        # ===== 菜单栏 =====
        menubar = Menu(root)
        file_menu = Menu(menubar, tearoff=0)
        file_menu.add_command(label="从文件加载...", command=self.load_file)
        file_menu.add_separator()
        file_menu.add_command(label="退出", command=root.quit)
        menubar.add_cascade(label="文件", menu=file_menu)

        help_menu = Menu(menubar, tearoff=0)
        help_menu.add_command(label="关于", command=lambda: AboutDialog(root))
        menubar.add_cascade(label="帮助", menu=help_menu)
        root.config(menu=menubar)

        # ===== 顶部标题 =====
        header = tk.Label(root, text="统计数据计算器",
                          font=("TkDefaultFont", 16, "bold"), fg="#1a73e8")
        header.pack(pady=(12, 2))

        sub = tk.Label(root,
                       text="支持成百上千个数据分析  |  内置 CACP 制程能力指数（Ca / Cp / Cpk）",
                       fg="#555")
        sub.pack(pady=(0, 8))

        # ===== 输入区域 =====
        input_frame = tk.LabelFrame(root, text=" 输入数据 ", padx=8, pady=6)
        input_frame.pack(fill="both", padx=14, pady=4, expand=False)

        btn_frame = tk.Frame(input_frame)
        btn_frame.pack(fill="x", pady=(0, 6))

        self.load_btn = tk.Button(btn_frame, text="从文件加载",
                                  command=self.load_file, bg="#e8f0fe",
                                  relief="flat", padx=14)
        self.load_btn.pack(side="left", padx=(0, 8))

        self.clear_btn = tk.Button(btn_frame, text="清空",
                                   command=self.clear_all, bg="#fce8e6",
                                   relief="flat", padx=14)
        self.clear_btn.pack(side="left")

        self.text_input = scrolledtext.ScrolledText(
            input_frame, height=5, wrap="word", font=("Consolas", 10))
        self.text_input.pack(fill="both")

        # ===== 功能按钮区 =====
        btn_row = tk.Frame(root)
        btn_row.pack(fill="x", padx=14, pady=(8, 6))

        self.calc_btn = tk.Button(
            btn_row, text="计算统计量", command=self.calculate,
            bg="#1a73e8", fg="white", font=("TkDefaultFont", 11, "bold"),
            relief="flat", padx=18, pady=5, cursor="hand2",
            activebackground="#1557b0", activeforeground="white")
        self.calc_btn.pack(side="left", padx=(0, 10))

        self.cacp_btn = tk.Button(
            btn_row, text="CACP 制程能力分析", command=self.cacp_analysis,
            bg="#e8710a", fg="white", font=("TkDefaultFont", 11, "bold"),
            relief="flat", padx=18, pady=5, cursor="hand2",
            activebackground="#c45d00", activeforeground="white")
        self.cacp_btn.pack(side="left")

        # ===== 结果显示区域 =====
        result_frame = tk.LabelFrame(root, text=" 结果输出 ", padx=8, pady=6)
        result_frame.pack(fill="both", padx=14, pady=4, expand=True)

        self.result_text = scrolledtext.ScrolledText(
            result_frame, height=13, wrap="word", font=("Consolas", 10),
            bg="#f8f9fa", state="normal")
        self.result_text.pack(fill="both", expand=True)

        # ===== 底部状态栏 =====
        status_frame = tk.Frame(root)
        status_frame.pack(fill="x", padx=14, pady=(4, 8))

        tk.Label(status_frame, text="v%s" % __version__,
                 fg="#999", font=("Consolas", 8)).pack(side="right", padx=(0, 4))

        self.status_var = StringVar()
        self.status_var.set("就绪")
        tk.Label(status_frame, textvariable=self.status_var,
                 bd=1, relief="sunken", anchor="w").pack(fill="x", expand=True)

        # 快捷键
        root.bind("<Control-o>", lambda e: self.load_file())
        root.bind("<Return>", lambda e: self.calculate())
        root.bind("<Control-c>", lambda e: self.cacp_analysis())

    def load_file(self, event=None):
        path = filedialog.askopenfilename(
            title="选择数据文件",
            filetypes=[("文本文件", "*.txt *.csv"), ("所有文件", "*.*")])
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

    def clear_all(self):
        self.text_input.delete("1.0", "end")
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self._last_mean = self._last_std = self._last_n = None
        self.status_var.set("已清空")

    def calculate(self):
        raw = self.text_input.get("1.0", "end-1c").strip()
        if not raw:
            messagebox.showwarning("提示", "请先输入数据！")
            return

        nums, errors = parse_numbers(raw)
        if not nums:
            messagebox.showerror("错误", "没有找到有效数字，请检查输入。")
            return

        import math
        result = compute_stats(nums)
        output = format_result(result)

        # 保存统计值供 CACP 使用（总体标准差）
        self._last_mean = result["mean"]
        self._last_std = result["pop_std"]
        self._last_n = result["n"]

        if errors:
            preview = ", ".join(repr(e) for e in errors[:5])
            if len(errors) > 5:
                preview += "... 共 %d 个无效项" % len(errors)
            output += "\n\n警告：以下内容无法解析为数字：" + preview

        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", output)
        self.status_var.set("计算完成 — 共 %d 个有效数值 | Ctrl+C 启动 CACP" % result["n"])

    def cacp_analysis(self):
        """打开 CACP 制程能力分析对话框。"""
        if self._last_mean is None:
            messagebox.showinfo("提示", "请先点击「计算统计量」，再使用 CACP 分析。\n系统会自动使用已计算的均值和标准差。")
            return

        dlg = CacpInputDialog(self.root, self._last_mean, self._last_std, self._last_n)
        self.root.wait_window(dlg.dlg)

        if dlg.result is None:
            return  # 用户取消

        output = format_cacp_result(dlg.result)

        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", output)
        self.status_var.set("CACP 分析完成")


def launch(root=None):
    if root is None:
        root = tk.Tk()
    app = StatsApp(root)
    root.mainloop()