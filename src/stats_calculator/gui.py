"""图形界面模块 (tkinter)"""

import tkinter as tk
from tkinter import filedialog, scrolledtext, messagebox, Menu, Toplevel
from . import __version__, __app_name__
from .calculator import compute_stats, format_result, parse_numbers


class AboutDialog:
    def __init__(self, parent):
        dlg = Toplevel(parent)
        dlg.title("关于")
        dlg.geometry("400x260")
        dlg.resizable(False, False)
        dlg.transient(parent)
        dlg.grab_set()

        info = (
            "%s  v%s\n\n"
            "一个简单易用的统计量计算工具。\n"
            "支持处理成百上千个数据，计算 8 种统计量。\n\n"
            "版本管理：语义化版本号 (SemVer)\n"
            "仓库：https://github.com/Codex-CLI/stats-calculator\n"
        ) % (__app_name__, __version__)

        lbl = tk.Label(dlg, text=info, justify="left", padx=20, pady=20)
        lbl.pack(fill="both", expand=True)

        btn = tk.Button(dlg, text="确定", command=dlg.destroy, width=12)
        btn.pack(pady=(0, 16))


class StatsApp:
    def __init__(self, root):
        self.root = root
        root.title("%s  v%s" % (__app_name__, __version__))
        root.geometry("740x660")
        root.minsize(600, 520)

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
        header = tk.Label(
            root,
            text="统计数据计算器",
            font=("TkDefaultFont", 16, "bold"),
            fg="#1a73e8",
        )
        header.pack(pady=(12, 2))

        sub = tk.Label(
            root,
            text="支持处理成百上千个数据，计算 8 种统计量  |  截尾平均值默认去掉最大值和最小值",
            fg="#555",
        )
        sub.pack(pady=(0, 8))

        # ===== 输入区域 =====
        input_frame = tk.LabelFrame(root, text=" 输入数据 ", padx=8, pady=6)
        input_frame.pack(fill="both", padx=14, pady=4, expand=False)

        btn_frame = tk.Frame(input_frame)
        btn_frame.pack(fill="x", pady=(0, 6))

        self.load_btn = tk.Button(
            btn_frame,
            text="从文件加载",
            command=self.load_file,
            bg="#e8f0fe",
            relief="flat",
            padx=14,
        )
        self.load_btn.pack(side="left", padx=(0, 8))

        self.clear_btn = tk.Button(
            btn_frame,
            text="清空",
            command=self.clear_all,
            bg="#fce8e6",
            relief="flat",
            padx=14,
        )
        self.clear_btn.pack(side="left")

        self.text_input = scrolledtext.ScrolledText(
            input_frame, height=5, wrap="word", font=("Consolas", 10)
        )
        self.text_input.pack(fill="both")

        # ===== 计算按钮 =====
        self.calc_btn = tk.Button(
            root,
            text="计算统计量",
            command=self.calculate,
            bg="#1a73e8",
            fg="white",
            font=("TkDefaultFont", 12, "bold"),
            relief="flat",
            padx=24,
            pady=6,
            cursor="hand2",
            activebackground="#1557b0",
            activeforeground="white",
        )
        self.calc_btn.pack(pady=(8, 6))

        # ===== 结果显示区域 =====
        result_frame = tk.LabelFrame(root, text=" 结果输出 ", padx=8, pady=6)
        result_frame.pack(fill="both", padx=14, pady=4, expand=True)

        self.result_text = scrolledtext.ScrolledText(
            result_frame,
            height=12,
            wrap="word",
            font=("Consolas", 10),
            bg="#f8f9fa",
            state="normal",
        )
        self.result_text.pack(fill="both", expand=True)

        # ===== 底部状态栏 =====
        status_frame = tk.Frame(root)
        status_frame.pack(fill="x", padx=14, pady=(4, 8))

        ver_label = tk.Label(
            status_frame,
            text="v%s" % __version__,
            fg="#999",
            font=("Consolas", 8),
        )
        ver_label.pack(side="right", padx=(0, 4))

        self.status_var = tk.StringVar()
        self.status_var.set("就绪")
        status_bar = tk.Label(
            status_frame,
            textvariable=self.status_var,
            bd=1,
            relief="sunken",
            anchor="w",
        )
        status_bar.pack(fill="x", expand=True)

        # 快捷键
        root.bind("<Control-o>", lambda e: self.load_file())
        root.bind("<Return>", lambda e: self.calculate())

    def load_file(self, event=None):
        path = filedialog.askopenfilename(
            title="选择数据文件",
            filetypes=[("文本文件", "*.txt *.csv"), ("所有文件", "*.*")],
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

    def clear_all(self):
        self.text_input.delete("1.0", "end")
        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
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

        result = compute_stats(nums)
        output = format_result(result)

        if errors:
            preview = ", ".join(repr(e) for e in errors[:5])
            if len(errors) > 5:
                preview += "... 共 %d 个无效项" % len(errors)
            output += "\n\n警告：以下内容无法解析为数字：" + preview

        self.result_text.configure(state="normal")
        self.result_text.delete("1.0", "end")
        self.result_text.insert("1.0", output)
        self.status_var.set("计算完成 — 共 %d 个有效数值" % result["n"])


def launch(root=None):
    if root is None:
        root = tk.Tk()
    app = StatsApp(root)
    root.mainloop()