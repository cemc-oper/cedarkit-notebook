# 欢迎使用cedarkit-notebook

本指南介绍如何使用 cedarkit 工具栈实现气象数据的加载、处理与可视化绘图。

cedarkit 是 CEMC 地球系统数据分析和可视化工具套件 (**C**EMC **E**arth **D**ata **A**nalysis and **R**endering Tool**kit**，cedarkit) 的简称，提供一组 Python 工具集，用于分析地球系统数值预报数据。
该套件基于 Python 科学计算社区的开源工具库开发，并开源发布。

cedarkit 目前包括以下工具库：

- [reki](https://github.com/cemc-oper/reki)：气象数据准备工具库
- [cedarkit-comp](https://github.com/cemc-oper/cedarkit-comp)：气象数据计算工具库
- [cedarkit-plots](https://github.com/cemc-oper/cedarkit-plots)：气象数据绘图工具库
- [cedar-graph](https://github.com/cemc-oper/cedar-graph)：基于 cedarkit 的预定义气象绘图工具库

本指南内容涵盖：

- **快速开始**：安装与入门示例
- [基础绘图](plots/basic/index.md)用 `Panel.plot()` 绘制等值线、填色和风羽，再将三个图层叠加到东亚地图上。
- **数据指南**：使用 reki 加载本地与业务系统数据、GRIB2 格式说明、CEMC 业务系统参数清单
- **绘图指南**：数据源配置、区域底图、地图包设置
- **绘图示例**：使用 cedar-graph 绘制常规量、诊断量、降水量等预定义图形

本指南以 CMA 超算平台上的数值天气预报业务系统数据为例，介绍如何使用上述工具库来处理和绘制业务系统图片产品。

```{note}
想先看地图效果，可以运行使用合成风场的[东亚版式示例](plots/guide/domain/east_asia.ipynb)。基础绘图使用已下载的本地 CMA-GFS 文件，运行方法见[安装说明](started/install.md)。

直接访问超算平台挂载目录的数据示例需要选择目录中仍保留的起报时次。
```
