# 绘图种类

本节使用 CMA-GFS 的 500 hPa 高度场和 850 hPa 风场分别绘制三种图形，再将它们叠加到一张图中。 [CMA-GFS 东亚业务图](http://10.1.64.146/npt/f/p-57489)

- 等值线
- 填充图
- 风场图
- [组合图](combine.ipynb)用 `Panel.plot()` 绑定三个图层，再切换带南海附图和仅主图的版式。

## 基本绘图步骤

绘图分为三步：准备数据、配置样式和绘制图形。

### 准备数据

示例通过 `cn.h_500_wind_850` 配方读取本地 GRIB2 文件。配方输出包含高度、风的两个分量及计算后的风速。单场查询见本地文件教程。 [本地文件](../guide/source/local.ipynb)

### 配置样式

每类图形有自己的样式，比如

- `ContourStyle`：等值线/填充图样式
- `BarbStyle`：风场图样式

```python
from cedarkit.plots.style import ContourStyle

contour_style = ContourStyle(
    levels=contour_levels,
    colors=("black",),
    linewidths=contour_linewidths,
)
```

### 绘制图形

等值线、填色和风羽的单项示例在 `Chart` 上指定画法。组合图由 `Panel.plot()` 根据业务样式选择画法。下面的等值线示例显式指定了输入坐标系。

```python
import cartopy.crs as ccrs
from cedarkit.plots import Panel
from cedarkit.plots.templates import east_asia

with Panel(template=east_asia()) as panel:
    chart = panel.add_chart(id="height")
    chart.contour(field, style=contour_style, data_crs=ccrs.PlateCarree())
    panel.show()
```
