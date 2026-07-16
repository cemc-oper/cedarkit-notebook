---
jupytext:
  formats: md:myst
  text_representation:
    extension: .md
    format_name: myst
kernelspec:
  display_name: Python 3
  language: python
  name: python3
---
# 示例说明

包含以下示例：

- 常规量
- 诊断量
- 降水

## 前置代码

每个实例都包含了下面两段隐藏代码，在文档生成时会自动运行。
不执行隐藏代码依然可以跑通示例。

第一段代码用于隐藏日志输出，代码段输出可以直接忽略：

```{code-cell} ipython3
import sys
from loguru import logger
logger.remove()
logger.add(sys.stderr, level="INFO")
```

第二段代码自动识别 CEMC 地图包：

```{code-cell} ipython3
from importlib.metadata import metadata, PackageNotFoundError
from cedarkit.plots.map import set_default_map_loader_package

try:
    meda_metadata = metadata("cemc_meda_data")
    set_default_map_loader_package("cedarkit.plots.map.cemc")
except PackageNotFoundError:
    # package is not installed
    pass
```
