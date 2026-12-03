# 底图布局

从 `cedarkit.plots.templates` 选择版式并传给 `Panel`。版式声明地图投影、图框、底图及标注位置。

单张地图用 `panel.plot(field, style=..., data_crs=...)` 绑定图层，再通过返回图层的 `chart` 设置标题和色标。本节的合成场使用经纬度格点，坐标缺少方向单位，因此显式传入 `data_crs=ccrs.PlateCarree()`。东亚示例在同一张图上调用 `apply_template()` 开关南海附图。[东亚版式](east_asia.ipynb) · [执行环境](../../../started/install.md)

集合邮票图给每个成员分配独立的 `Chart`。用 `panel.add_chart(id=..., role=...)` 选择成员的位置，再将各成员的图层传给 `panel.colorbar()` 共用色标。[集合邮票图](ens_cn.ipynb)

