"""Project configuration discovery for cedarkit-notebook."""

from __future__ import annotations

import logging
import tomllib
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


class ProjectError(Exception):
    """Raised when the project root or configuration cannot be located."""


@dataclass
class DocsConfig:
    """Documentation build configuration."""

    root_dir: Path
    source_dir: Path
    build_dir: Path
    html_dir: Path

    def __post_init__(self) -> None:
        self.source_dir = self._resolve(self.source_dir)
        self.build_dir = self._resolve(self.build_dir)
        self.html_dir = self._resolve(self.html_dir)

    def _resolve(self, path: Path) -> Path:
        if path.is_absolute():
            return path
        return (self.root_dir / path).resolve()


def find_project_root(start: Path | None = None) -> Path:
    """Locate the project root by searching upward for pyproject.toml."""
    start = (start or Path.cwd()).resolve()
    for candidate in [start, *start.parents]:
        pyproject = candidate / "pyproject.toml"
        if not pyproject.exists():
            continue
        try:
            data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("Could not parse %s: %s", pyproject, exc)
            continue

        tool_section = data.get("tool", {})
        if "cedarkit-notebook" in tool_section:
            logger.debug("Project root found via [tool.cedarkit-notebook]: %s", candidate)
            return candidate

        if data.get("project", {}).get("name") == "cedarkit-notebook":
            logger.debug("Project root found via project.name: %s", candidate)
            return candidate

    raise ProjectError(
        f"Could not find cedarkit-notebook project root starting from {start}"
    )


def load_config(root_dir: Path | None = None) -> DocsConfig:
    """Load documentation configuration from pyproject.toml."""
    root = find_project_root(root_dir) if root_dir is None else root_dir.resolve()
    pyproject = root / "pyproject.toml"

    defaults = {
        "source_dir": "docs",
        "build_dir": "docs/_build",
        "html_dir": "docs/_build/html",
    }

    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
        user = data.get("tool", {}).get("cedarkit-notebook", {}).get("docs", {})
        defaults.update(user)
    except Exception as exc:
        logger.warning("Using default doc config; failed to read pyproject.toml: %s", exc)

    return DocsConfig(
        root_dir=root,
        source_dir=Path(defaults["source_dir"]),
        build_dir=Path(defaults["build_dir"]),
        html_dir=Path(defaults["html_dir"]),
    )
