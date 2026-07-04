# StatsCalculator 统计数据计算器

一个简单易用的统计量计算工具，支持处理成百上千个数据，快速计算 8 种统计量。

## 功能

- **有效数据数量** (n)
- **平均值** (Mean)
- **截尾平均值** (Trimmed Mean) — 默认去掉 1 个最大值和 1 个最小值
- **中位数** (Median)
- **总体方差** (σ²) 与 **样本方差** (s²)
- **总体标准差** (σ) 与 **样本标准差** (s)
- 支持手动输入和从文本文件加载
- 自动过滤无效数据并给出警告

## 使用方式

### 方式一：运行打包好的 exe（推荐）

```
dist\StatsCalculator.exe
```

### 方式二：Python 源码运行

```bash
cd src
python -m stats_calculator
```

### 方式三：安装为包

```bash
pip install -e .
stats-calculator
```

## 输入格式

数字之间用空格、逗号（中英文均可）或换行分隔。例如：

```
12.5, 23, 34.7, 45, 56.2
67  78.9  89  90.1
```

## 版本管理

采用 [语义化版本号 (SemVer)](https://semver.org/) 规范，格式为 `MAJOR.MINOR.PATCH`。

## 构建

```bash
pip install pyinstaller
python scripts/build_exe.py
```

## 许可

MIT License