# cedarkit-notebook

`cedarkit-notebook` 是 [cedarkit](https://github.com/cedarkit) 工具套件的示例 Jupyter 笔记本集合与在线指南，涵盖数据加载、处理、可视化，以及 [cedar-graph](https://github.com/cemc-oper/cedar-graph) 预定义绘图示例。

本仓库使用 [Jupyter Book v2](https://next.jupyterbook.org/)（基于 [MyST Markdown](https://mystmd.org/)）构建为静态网站。

## 内容概览

在线指南包含以下章节：

- **快速开始**：环境安装、cedarkit 入门、数据加载入门、cedar-graph 入门
- **基本用法**：cedarkit-plots 基础绘图（等值线 `contour`、填充等值线 `contourf`、风羽 `barb`、组合图 `combine`）
- **数据指南**：
  - 使用 [reki](https://github.com/cemc-oper/reki) 加载本地数据与 CMADAAS 挂载目录中的业务系统数据
  - GRIB2 格式说明（参数、层次、GRIB key）
- **绘图指南**：
  - 数据源：本地文件、cfgrib、CMA 气象数据接口（CMADaaS）
  - 区域底图：东亚、中国区域、北极、欧亚、全球等
  - 地图包配置：默认地图包、CEMC 地图包
- **绘图示例**：使用 cedar-graph 绘制常规量、诊断量、降水量等预定义图形

> **注意**：部分示例依赖 CMADAAS 挂载目录中的业务系统数据。运行前请使用 CMADAAS 提供的挂载工具（例如 `music-dir`）将远程数据目录挂载到本地，并确保 `storage_base` 指向正确的挂载点（例如 `/CMADAAS`）。

## 项目结构

```text
.
├── cedarkit_notebook/      # Python 包：配置发现、本地预览服务器、CLI
│   ├── cli/
│   │   └── build_doc.py    # cedarkit-notebook-build 命令实现
│   ├── config.py           # pyproject.toml 配置读取
│   └── server.py           # 本地 HTTP 预览服务器
├── docs/                   # 指南源文件（MyST Markdown + Jupyter Notebook）
│   ├── myst.yml            # Jupyter Book v2 / MyST 站点配置
│   ├── intro.md            # 首页
│   ├── started/            # 快速开始
│   ├── plots/              # 基本用法、绘图指南、绘图示例
│   └── data/               # 数据指南
├── tool/
│   └── run_server.py       # 本地预览服务器脚本入口
├── pyproject.toml
├── LICENSE
└── README.md
```

## 安装

### 环境要求

- Python >= 3.11
- 访问 CMADAAS 数据需要先将远程目录挂载到本地文件系统（详见下方 [CMADAAS 数据挂载](#cmadaas-数据挂载)）

### 使用 uv（推荐）

```bash
uv sync
```

或创建虚拟环境并安装：

```bash
uv venv --python 3.11
source .venv/bin/activate
uv pip install -e .
```

### 使用 pip

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
```

## CMADAAS 数据挂载

本项目的部分示例使用 CMADAAS（天擎大数据云平台）上的业务系统数据。读取这些数据前，需要先用 CMADAAS 提供的挂载工具将远程数据目录映射到本地文件系统。常见方式包括：

- **music-dir 等 CMADAAS 挂载工具**：按平台提供的说明，将数据目录挂载到本地挂载点（如 `/CMADAAS`）。
- 在 Windows 环境中，挂载点可能显示为盘符（如 `M:`），使用时将 `storage_base` 设为对应路径即可。

示例中使用 `reki.data_finder.find_local_file` 查找文件时，通过 `data_class="cmadaas"` 和 `storage_base="/CMADAAS"` 指定数据来源与挂载目录：

```python
from reki.data_finder import find_local_file

file_path = find_local_file(
    "cma_gfs_gmf/grib2/orig",
    start_time=start_time,
    forecast_time=forecast_time,
    data_class="cmadaas",
    storage_base="/CMADAAS",
)
```

如果挂载点不在 `/CMADAAS`，请将 `storage_base` 替换为实际路径。

## 构建文档

本项目提供 `cedarkit-notebook-build` CLI 工具来管理文档的构建与预览。

```bash
# 构建文档（默认会执行 Notebook）
uv run cedarkit-notebook-build build

# 构建前清理输出目录
uv run cedarkit-notebook-build build --clean

# 不执行 Notebook，仅使用已有输出构建
uv run cedarkit-notebook-build build --no-execute
```

构建完成后，生成的静态网站位于 `docs/_build/html` 目录。

也可以直接使用 `jupyter-book`：

```bash
cd docs
jupyter-book build --html --execute
```

## 本地预览

构建完成后，启动本地 HTTP 服务器预览：

```bash
uv run cedarkit-notebook-build serve
```

可选参数：

```bash
uv run cedarkit-notebook-build serve --host 127.0.0.1 --port 8080
uv run cedarkit-notebook-build serve --dir docs/_build/html
```

或使用脚本入口：

```bash
python tool/run_server.py docs/_build/html
```

默认在可用网卡地址上绑定随机端口，命令行会输出类似如下 URL：

```text
Starting preview server for /.../docs/_build/html
Visit http://10.40.150.29:46925
```

使用浏览器打开该 URL 即可查看生成的文档网站。

## 实时开发服务器

在编辑文档时，可以启动 Jupyter Book v2 内置的实时预览服务器：

```bash
uv run cedarkit-notebook-build start
```

## CLI 命令参考

```text
uv run cedarkit-notebook-build --help
```

可用子命令：

| 子命令 | 说明 |
| --- | --- |
| `build` | 构建文档 |
| `start` | 启动 Jupyter Book v2 实时预览服务器 |
| `serve` | 启动本地 HTTP 服务器预览已构建的 HTML |
| `clean` | 删除构建目录 `docs/_build` |
| `deploy` | 使用 rsync 将 `docs/_build/html` 部署到目标目录 |

## 部署

将构建好的 HTML 站点部署到目标目录：

```bash
uv run cedarkit-notebook-build deploy /path/to/target
```

使用 `--dry-run` 可查看 rsync 将要执行的操作而不实际复制文件：

```bash
uv run cedarkit-notebook-build deploy /path/to/target --dry-run
```

## 许可证

Copyright &copy; 2024-2026, developers at cemc-oper.

`cedarkit-notebook` is licensed under [Apache License, Version 2.0](./LICENSE).
