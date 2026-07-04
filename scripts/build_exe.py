"""构建脚本：将 StatsCalculator 打包为单文件 exe。"""

import subprocess
import sys
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
SRC_DIR = os.path.join(PROJECT_DIR, "src")
DIST_DIR = os.path.join(PROJECT_DIR, "dist")

sys.path.insert(0, SRC_DIR)
from stats_calculator import __version__

EXE_NAME = "StatsCalculator"

cmd = [
    sys.executable, "-m", "PyInstaller",
    "--onefile",
    "--windowed",
    "--name", EXE_NAME,
    "--distpath", DIST_DIR,
    "--specpath", PROJECT_DIR,
    "--hidden-import", "tkinter",
    "--hidden-import", "tkinter.filedialog",
    "--hidden-import", "tkinter.scrolledtext",
    "--hidden-import", "tkinter.messagebox",
    "-p", SRC_DIR,
    os.path.join(PROJECT_DIR, "run.py"),
]

print("Building %s v%s..." % (EXE_NAME, __version__))
print()

subprocess.check_call(cmd)

out = os.path.join(DIST_DIR, "%s.exe" % EXE_NAME)
print("\nBuild complete!")
print("Output:", out)