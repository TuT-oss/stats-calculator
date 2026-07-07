"""
构建 R&D Data Analyzer 可执行文件。
用法：python scripts/build_exe.py
"""
import os
import sys
import shutil

# 项目根目录
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
DIST = os.path.join(ROOT, "dist")

# 确保 src 在 sys.path
if SRC not in sys.path:
    sys.path.insert(0, SRC)

# 清理旧构建
for d in ["build", "dist"]:
    p = os.path.join(ROOT, d)
    if os.path.exists(p):
        shutil.rmtree(p, ignore_errors=True)

# 使用 PyInstaller 打包
import PyInstaller.__main__

PyInstaller.__main__.run([
    "run.py",
    "--name=R&D-Data-Analyzer",
    "--onefile",
    "--windowed",
    "--icon=NONE",
    "--add-data=%s:stats_calculator" % SRC,
    "--distpath=%s" % DIST,
    "--workpath=%s/build" % ROOT,
    "--clean",
    "--noconfirm",
])
