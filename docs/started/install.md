# 安装

本节介绍如何在 CMA 国家级气象超算子系统 1 (CMA-HPC2023-SC1) 上安装 cedarkit 工具栈。

## cedarkit 工具栈

cedarkit 工具栈均在 GitHub 开源，并可以通过 pip 安装。

使用 pip 在线安装 cedarkit 工具栈及 cedar-graph：

```bash
pip install reki cedarkit-comp cedarkit-plots cedar-graph
```

如果想要获取最新代码，可以访问 GitHub 代码库克隆主分支：

- reki: https://github.com/cemc-oper/reki
- cedarkit-comp: https://github.com/cemc-oper/cedarkit-comp
- cedarkit-plots: https://github.com/cemc-oper/cedarkit-plots
- cedar-graph: https://github.com/cemc-oper/cedar-graph

### 运行 `Panel.plot()` 示例

[基础绘图](../plots/basic/index.md)、[单图版式](../plots/guide/domain/index.md)和[默认底图](../plots/guide/map/default.ipynb)使用绘图库提交 `9211000` 引入的 `Panel.plot()`。已验证的候选 wheel 为 `cedarkit-plots 2026.11.1.dev6+g72a994bbf`。在 Notebook 内核使用的 Python 环境中，将 `PLOTS_WHEEL` 设为这个 wheel 的实际路径，从 `cedarkit-notebook` 仓库根目录执行以下命令。

```bash
python -m pip install -e . "$PLOTS_WHEEL" "cedar-graph==2026.11.0" "reki==2026.11.0" nbclient ipykernel
```

[东亚版式](../plots/guide/domain/east_asia.ipynb)使用合成数据，安装后即可运行 `jupyter execute docs/plots/guide/domain/east_asia.ipynb`。

[组合图](../plots/basic/combine.ipynb)等基础绘图示例使用本地 CMA-GFS 文件。首次准备数据时，在已挂载 CMADAAS 的环境运行 `cedarkit-notebook data download cma-gfs`。有了数据文件及其元数据后，运行 `jupyter execute docs/plots/basic/combine.ipynb`。

## 附加工具库

从 METCODE 中下载 cemc-meda-data 包并安装。
项目地址（需要 CEMC 组权限）： http://codingcorp.mc.met.cma/p/cedarkit/d/cemc-meda-data/git

```bash
cd cemc-meda-data
pip install .
```

```{note}
如果使用 CMA 超算平台，可以设置 CMA 的 PYPI 镜像，支持内网访问，详情请参考 [PyPI 镜像使用帮助](http://mirrors.cma.cn/help/pypi.html)。

例如上述安装 cedarkit 工具栈的命令可以修改为

```bash
pip install reki cedarkit-comp cedarkit-plots cedar-graph \
    -i http://pypi.mirrors.cma.cn:8080/root/pypi/+simple/ \
    --trusted-host pypi.mirrors.cma.cn 
```
```

## 预安装环境

CMA 国家级气象超算子系统 1 和 2 可以使用 **wangdp** 账户预安装 miniforge3 环境 (**py312-cedar**) 进行测试，使用方法如下：

激活 miniforge3 环境

```bash
. /g1/u/wangdp/start_miniforge3.sh
```

激活 py312-cedar 环境

```bash
conda activate py312-cedar
```

```{warning}
该环境仅供测试，请不要在业务环境中使用。
个人账户环境可能会有变动，如果无法使用，请及时联系账户负责人。
```
