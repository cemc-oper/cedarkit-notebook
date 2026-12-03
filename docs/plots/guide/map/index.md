# 地图

cedarkit-plots 的 `cedarkit.plots.map` 模块负责地图加载，主要解决 Cartopy 的中国地图问题。目前支持两种地图底图，通过类的形式封装，所有地图包类继承自 `MapLoader`。

- 默认地图使用 `DefaultMapLoader` 加载随包提供的中国底图。示例用 `Panel.plot()` 在底图上叠加温度填色。[默认地图](default.ipynb) · [执行环境](../../../started/install.md)
- CEMC 地图使用 `CemcMapLoader` 加载 `cemc-meda-data` 的底图资源。示例通过 `chart.configure()` 为主图指定加载器。[CEMC 地图](cemc.ipynb)

cedarkit-plots 默认使用 `DefaultMapLoader` 底图包，可以使用 `set_default_map_loader_package` 修改默认使用的地图包，底图布局类调用  `get_map_class` 函数获取当前默认的地图包类。

下面代码将默认地图包设为项目内置的 CEMC 地图包。

```{note}
需要单独安装内部项目库 cemc-meda-data 才能使用 CEMC 地图包
```

```python
from cedarkit.plots.map import set_default_map_loader_package

set_default_map_loader_package("cedarkit.plots.map.cemc")
```
