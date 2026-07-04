"""命令行入口：python -m stats_calculator"""

import sys
import os

# 确保包路径可访问（兼容 PyInstaller 打包环境）
_pkg_dir = os.path.dirname(os.path.abspath(__file__))
if _pkg_dir not in sys.path:
    sys.path.insert(0, os.path.dirname(_pkg_dir))

from stats_calculator.gui import launch

if __name__ == "__main__":
    launch()