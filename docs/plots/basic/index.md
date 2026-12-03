# 绘图种类

本节使用 CMA-GFS 的 500 hPa 高度场和 850 hPa 风场分别绘制三种图形，再将它们叠加到一张图中。 [CMA-GFS 东亚业务图](http://10.1.64.146/npt/f/p-57489)

- [等值线](contour.ipynb)用 500 hPa 位势高度标出等高线。
- [填充图](contourf.ipynb)用颜色表示 850 hPa 风速，并给图层添加色标。
- [风场图](barb.ipynb)把 U、V 两个分量绘成主图上的风羽。
- [组合图](combine.ipynb)叠加这三个图层，再切换带南海附图和仅主图的版式。

## 基本绘图步骤

四个示例都用 `Panel.plot()` 按样式绑定数据。运行前请按[安装说明](../../started/install.md)准备绘图环境和本地 CMA-GFS 数据。

### 准备数据

示例通过 `cn.h_500_wind_850` 配方读取本地 GRIB2 文件。配方输出包含高度、风的两个分量及计算后的风速。单场查询见本地文件教程。 [本地文件](../guide/source/local.ipynb)

### 配置样式

可以直接使用内置业务样式。`h_500:cn_dagpm` 给出高度等值线，`ws_850:cn` 给出风速填色，`wind:cn_mps` 将单位为 m/s 的 U、V 分量绘成风羽。

要自行设置等值线的间隔和线宽，也可以传入样式对象。下面的样式每隔 4 dagpm 绘制一条黑色等值线。

```python
from cedarkit.plots.style import ContourStyle

contour_style = ContourStyle(
    levels=range(500, 589, 4),
    colors=("black",),
    linewidths=1.0,
)
```

### 绘制图形

下面用配方输出的高度场和内置样式绘制东亚地图。该场的纬度、经度坐标含有方向单位，绘图库能识别输入坐标系。

```python
from cedarkit.plots import Panel
from cedarkit.plots.templates import east_asia

height = result.outputs["h_500"]
with Panel(template=east_asia()) as panel:
    panel.plot(height, style="h_500:cn_dagpm")
    panel.show()
```

传入 `style=contour_style` 即可使用上面的自定义等值线。默认的 `subplots="all"` 会覆盖主图及已启用的附图，只画主图时传 `subplots="main"`。
