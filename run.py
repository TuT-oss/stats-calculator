"""PyInstaller 入口脚本 - 确保在打包环境中正确运行"""

import sys
import os

_src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
if _src not in sys.path:
    sys.path.insert(0, _src)

from stats_calculator.gui import launch
launch()