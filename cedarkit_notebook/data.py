"""本地数据管理：从 CMADAAS 下载数据到本地目录，并维护元信息。

本地数据目录直接作为 reki 的 ``storage_base`` 使用：下载时保留
源文件相对 ``storage_base`` 的路径结构，因此 notebook 中只需将
``storage_base`` 指向本地数据根目录，``find_local_file`` 即可命中
本地文件，无需改动查找逻辑::

    data/
    ├── README.md
    ├── metadata/
    │   └── cma-meso-3km.yaml
    └── DATA/NAFP/GRAPES/RAFS/2026/20260725/
        └── Z_NAFP_C_BABJ_..._3KM-ORIG-02400.grb2

数据下载为手动操作，使用 CLI
``cedarkit-notebook data download <system>`` 完成。
"""

from __future__ import annotations

import logging
import os
import shutil
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import yaml

from cedarkit_notebook.config import ProjectError, find_project_root

logger = logging.getLogger(__name__)

#: 数据根目录中保存元信息的子目录名
METADATA_DIR_NAME = "metadata"

#: 数据根目录环境变量
DATA_ROOT_ENV_VAR = "CEDARKIT_NOTEBOOK_DATA_ROOT"

#: 已知系统的下载配置注册表
#:
#: - ``data_type``：reki 数据类型
#: - ``description``：系统描述
#: - ``extra_forecast_times``：除主预报时效外还需下载的时效。
#:   降水类图形需要用两个时次的累计量相减（如 apcp(24h) - apcp(0h)），
#:   因此除主时效 24h 外还需 0h 与 12h 的文件。
SYSTEMS: Dict[str, Dict[str, Any]] = {
    "cma-meso-3km": {
        "data_type": "cma_meso_3km/grib2/orig",
        "description": "CMA-MESO 3km 区域模式 GRIB2 产品",
        "extra_forecast_times": ["12h", "0h"],
    },
    "cma-gfs": {
        "data_type": "cma_gfs_gmf/grib2/orig",
        "description": "CMA-GFS 全球模式原始分辨率 GRIB2 产品",
    },
}


class DataError(Exception):
    """Raised when local dataset or its metadata is missing or invalid."""


def get_data_root() -> Path:
    """返回本地数据根目录。

    解析优先级：

    1. 环境变量 ``CEDARKIT_NOTEBOOK_DATA_ROOT``
    2. ``pyproject.toml`` 中 ``[tool.cedarkit-notebook.data]`` 的 ``data_dir``
       （相对路径基于项目根目录，默认 ``data``）
    """
    env_value = os.environ.get(DATA_ROOT_ENV_VAR)
    if env_value:
        return Path(env_value).expanduser().resolve()

    root = find_project_root()
    data_dir: Union[str, Path] = "data"
    pyproject = root / "pyproject.toml"
    try:
        config = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        data_dir = (
            config.get("tool", {})
            .get("cedarkit-notebook", {})
            .get("data", {})
            .get("data_dir", "data")
        )
    except Exception as exc:
        logger.warning("Using default data dir; failed to read %s: %s", pyproject, exc)

    path = Path(data_dir)
    if path.is_absolute():
        return path
    return (root / path).resolve()


def get_metadata_dir(data_root: Optional[Path] = None) -> Path:
    """返回元信息目录（不要求存在）。"""
    root = data_root if data_root is not None else get_data_root()
    return root / METADATA_DIR_NAME


def get_metadata_path(system: str, data_root: Optional[Path] = None) -> Path:
    """返回指定系统的元信息文件路径（不要求存在）。"""
    return get_metadata_dir(data_root) / f"{system}.yaml"


def load_metadata(system: str, data_root: Optional[Path] = None) -> Dict[str, Any]:
    """读取 ``data/metadata/<system>.yaml`` 并返回其内容。

    Raises
    ------
    DataError
        元信息文件缺失或内容不合法时抛出，错误信息中附带下载提示。
    """
    metadata_path = get_metadata_path(system, data_root)
    if not metadata_path.exists():
        raise DataError(
            f"数据元信息文件不存在: {metadata_path}\n"
            f"请先下载数据: uv run cedarkit-notebook data download {system}"
        )

    metadata = yaml.safe_load(metadata_path.read_text(encoding="utf-8"))
    if not isinstance(metadata, dict) or not metadata.get("files"):
        raise DataError(f"数据元信息文件内容不合法（缺少 files 字段）: {metadata_path}")
    return metadata


def get_dataset_query(system: str, data_root: Optional[Path] = None) -> Dict[str, Any]:
    """返回指定系统已下载数据的查询条件（起报时次、预报时效等）。

    用于在 notebook 中将 ``start_time`` / ``forecast_time`` 固定为
    本地数据文件对应的时次。

    Returns
    -------
    dict
        元信息中的 ``query`` 字段，如
        ``{"start_time": "2026072500", "forecast_time": "24h"}``。

    Raises
    ------
    DataError
        元信息缺失或不合法时抛出。
    """
    metadata = load_metadata(system, data_root)
    query = metadata.get("query")
    if not isinstance(query, dict):
        raise DataError(
            f"数据元信息文件缺少 query 字段: {get_metadata_path(system, data_root)}"
        )
    return query


def get_data_file(
        system: str,
        index: int = 0,
        data_root: Optional[Path] = None,
) -> Path:
    """从元信息中获取已下载数据文件的绝对路径。

    Parameters
    ----------
    system
        系统标识，即 ``data/metadata/<system>.yaml`` 的文件名，如 ``cma-meso-3km``。
    index
        文件序号，对应元信息中 ``files`` 列表的下标，默认 0。
    data_root
        数据根目录。默认使用 :func:`get_data_root` 的解析结果。

    Raises
    ------
    DataError
        元信息缺失、序号越界或文件不存在时抛出。
    """
    root = data_root if data_root is not None else get_data_root()
    metadata = load_metadata(system, data_root)

    files = metadata["files"]
    if not 0 <= index < len(files):
        raise DataError(
            f"文件序号越界: index={index}, "
            f"{get_metadata_path(system, data_root)} 中共有 {len(files)} 个文件"
        )

    file_path = (root / files[index]["path"]).resolve()
    if not file_path.exists():
        raise DataError(
            f"数据文件不存在: {file_path}\n"
            f"请重新下载数据: uv run cedarkit-notebook data download {system}"
        )
    return file_path


def download_dataset(
        system: str,
        start_time: Optional[str] = None,
        forecast_time: str = "24h",
        extra_forecast_times: Optional[List[str]] = None,
        storage_base: str = "/CMADAAS",
        data_class: str = "cmadaas",
        data_root: Optional[Path] = None,
        force: bool = False,
) -> List[Path]:
    """从 CMADAAS 目录下载指定系统的数据文件到本地数据目录。

    使用 ``reki.data_finder.find_local_file`` 定位文件，按源文件相对
    ``storage_base`` 的路径复制到本地数据根目录下，使本地数据根目录
    可直接作为新的 ``storage_base`` 使用，并生成
    ``data/metadata/<system>.yaml`` 元信息文件。

    除主预报时效 ``forecast_time`` 外，还会下载
    ``extra_forecast_times`` 中的时效（默认取系统注册表中的配置）。
    降水类图形需要用两个时次的累计量相减（如 apcp(24h) - apcp(0h)），
    因此需要多个时效的文件。

    Parameters
    ----------
    system
        系统标识，须存在于 :data:`SYSTEMS` 注册表中。
    start_time
        起报时次，``YYYYMMDDHH`` 格式字符串。默认为当前 UTC 时间
        向前取整天再减 2 天。
    forecast_time
        主预报时效，如 ``24h``。Notebook 以此为准。
    extra_forecast_times
        附加预报时效列表，如 ``["12h", "0h"]``。为 None 时使用
        系统注册表中的 ``extra_forecast_times`` 配置。
    storage_base
        CMADAAS 挂载点根目录。
    data_class
        reki 数据类别。
    data_root
        数据根目录。默认使用 :func:`get_data_root` 的解析结果。
    force
        为 True 时覆盖已存在的同名文件。

    Returns
    -------
    list of Path
        下载后的本地文件路径列表，主时效在前。

    Raises
    ------
    DataError
        系统未注册或在 CMADAAS 上找不到文件时抛出。
    """
    if system not in SYSTEMS:
        known = ", ".join(sorted(SYSTEMS))
        raise DataError(f"未注册的系统: {system}（已知系统: {known}）")

    if start_time is None:
        import pandas as pd

        start_time = (
            pd.Timestamp.now("UTC").floor(freq="D") - pd.Timedelta(days=2)
        ).strftime("%Y%m%d%H")

    registry = SYSTEMS[system]
    data_type = registry["data_type"]
    if extra_forecast_times is None:
        extra_forecast_times = registry.get("extra_forecast_times", [])
    forecast_times = [forecast_time, *extra_forecast_times]

    from reki.data_finder import find_local_file

    # 先定位所有时效的文件，任一缺失则不执行复制
    source_paths: List[tuple[str, Path]] = []
    for ft in forecast_times:
        logger.info(
            "Locating %s file: data_type=%s, start_time=%s, forecast_time=%s",
            system, data_type, start_time, ft,
        )
        source_path = find_local_file(
            data_type,
            start_time=start_time,
            forecast_time=ft,
            data_class=data_class,
            storage_base=storage_base,
        )
        if source_path is None:
            raise DataError(
                f"在 CMADAAS 上找不到数据文件: data_type={data_type}, "
                f"start_time={start_time}, forecast_time={ft}, "
                f"storage_base={storage_base}"
            )
        source_paths.append((str(ft), Path(source_path)))

    root = data_root if data_root is not None else get_data_root()
    target_paths: List[Path] = []
    files: List[Dict[str, Any]] = []
    for ft, source_path in source_paths:
        # 保留源文件相对 storage_base 的路径结构，
        # 使本地数据根目录可直接作为新的 storage_base 使用
        try:
            relative_path = source_path.relative_to(storage_base)
        except ValueError:
            raise DataError(
                f"源文件不在 storage_base 之下: source={source_path}, "
                f"storage_base={storage_base}"
            )
        target_path = root / relative_path

        if target_path.exists() and not force:
            logger.info("File already exists, skipping copy: %s", target_path)
        else:
            target_path.parent.mkdir(parents=True, exist_ok=True)
            logger.info("Copying %s -> %s", source_path, target_path)
            shutil.copy2(source_path, target_path)

        target_paths.append(target_path)
        files.append(
            {
                "path": str(target_path.relative_to(root)),
                "source_path": str(source_path),
                "forecast_time": ft,
                "size": target_path.stat().st_size,
            }
        )

    metadata = {
        "system": system,
        "description": registry.get("description", ""),
        "data_type": data_type,
        "source": {
            "data_class": data_class,
            "storage_base": storage_base,
        },
        "query": {
            "start_time": str(start_time),
            "forecast_time": str(forecast_time),
            "extra_forecast_times": [str(ft) for ft in extra_forecast_times],
        },
        "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "files": files,
    }
    metadata_path = get_metadata_path(system, root)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.write_text(
        yaml.safe_dump(metadata, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    logger.info("Metadata written: %s", metadata_path)
    return target_paths


def list_datasets(data_root: Optional[Path] = None) -> Dict[str, Dict[str, Any]]:
    """列出元信息目录下所有系统及其元信息。"""
    metadata_dir = get_metadata_dir(data_root)
    datasets: Dict[str, Dict[str, Any]] = {}
    if not metadata_dir.exists():
        return datasets
    for metadata_path in sorted(metadata_dir.glob("*.yaml")):
        try:
            metadata = yaml.safe_load(metadata_path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("Failed to parse %s: %s", metadata_path, exc)
            continue
        if isinstance(metadata, dict):
            datasets[metadata_path.stem] = metadata
    return datasets
