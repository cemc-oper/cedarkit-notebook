"""cedarkit-notebook: example notebooks and documentation for cedarkit-plots."""

try:
    from importlib.metadata import PackageNotFoundError, version

    __version__ = version("cedarkit-notebook")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "unknown"
