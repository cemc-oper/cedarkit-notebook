# 本地数据目录

本目录保存文档示例 notebook 使用的数据文件。下载时保留数据文件相对
CMADAAS 挂载点（`storage_base`）的路径结构，因此本目录可直接作为
reki 的 `storage_base` 使用，notebook 无需改动数据查找逻辑。

每个系统的数据信息（来源、起报时次、文件列表）记录在
`metadata/<system>.yaml` 中。Notebook 通过
`cedarkit_notebook.data.get_dataset_query("<system>")` 获取数据的
起报时次与预报时效。

除本文件外，本目录中的内容均被 git 忽略。

下载数据（手动执行，需要 CMADAAS 挂载环境）：

```bash
uv run cedarkit-notebook data download cma-meso-3km
uv run cedarkit-notebook data download cma-gfs
```

除主预报时效（默认 24h）外，还会按系统注册表中的配置下载附加时效
（如 12h、0h）——降水类图形需要用两个时次的累计量相减
（如 `apcp(24h) - apcp(0h)`），因此需要多个时效的文件。可用
`--forecast-time` 与 `--extra-forecast-time` 覆盖默认值。

查看已下载的数据：

```bash
uv run cedarkit-notebook data list
```

数据根目录可用环境变量 `CEDARKIT_NOTEBOOK_DATA_ROOT` 覆盖。
