"""CLI for building and previewing cedarkit-notebook documentation."""

from __future__ import annotations

import argparse
import logging
import os
import shutil
import signal
import subprocess
import sys
from pathlib import Path

from cedarkit_notebook.config import DocsConfig, ProjectError, load_config
from cedarkit_notebook.data import (
    SYSTEMS,
    DataError,
    download_dataset,
    get_data_root,
    list_datasets,
)
from cedarkit_notebook.server import run_server

logger = logging.getLogger(__name__)


def setup_logging(verbose: int) -> None:
    """Configure logging level from verbosity flags."""
    level = logging.WARNING
    if verbose >= 2:
        level = logging.DEBUG
    elif verbose >= 1:
        level = logging.INFO
    logging.basicConfig(
        level=level,
        format="[%(levelname)s] %(message)s",
    )


def find_book_cli() -> list[str] | None:
    """Return the Jupyter Book (or MyST) CLI command as a list, or None if not found.

    Prefer ``myst`` over ``jupyter-book``: jupyter-book v2.1.6 parses
    ``--execute-parallel`` but ignores it (its ``clirun`` never passes the
    option to the execution semaphore), so notebooks always run with
    ``cpus - 1`` parallelism. ``myst`` honors the flag, which our ``build``
    always passes (default ``1`` = serial execution).
    """
    for name in ("myst", "jupyter-book"):
        exe = shutil.which(name)
        if exe:
            return [exe]
    return None


def _cleanup_orphan_build_processes(source_dir: Path) -> int:
    """Kill jupyter_server and kernel processes left running by the book CLI.

    Jupyter Book / MyST executes notebooks through a temporary
    ``python -m jupyter_server`` that is never shut down on exit; the server
    is orphaned to init and keeps listening on a port. Killing just that
    server leaves its ``python -m ipykernel_launcher`` kernels orphaned too
    (notably after a Ctrl-C mid-build), so reap both here. Two criteria keep
    user processes safe:

    - jupyter_servers must match the exact invocation the book CLI uses
      (``-m jupyter_server`` + root_dir under the project source dir +
      ``--ServerApp.port_retries``), and
    - an ipykernel is only killed if its parent is a matched server, or its
      parent is already dead/init — i.e. a genuine orphan, never a live
      notebook kernel under a user's own Jupyter server.

    Returns the number of processes killed.
    """
    if not source_dir.exists():
        return 0
    try:
        out = subprocess.run(
            ["ps", "-eo", "pid=,ppid=,args="],
            capture_output=True,
            text=True,
            timeout=10,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return 0

    root = source_dir.as_posix()

    def is_book_server(args: str) -> bool:
        return (
            "jupyter_server" in args
            and "--ServerApp.root_dir" in args
            and "--ServerApp.port_retries" in args
            and root in args
        )

    def is_orphaned_kernel(args: str) -> bool:
        return (
            "ipykernel_launcher" in args
            and "-f " in args
            and "/kernel-" in args
            and args.strip().endswith(".json")
        )

    procs: list[tuple[int, int, str]] = []
    for line in out.splitlines():
        parts = line.split(maxsplit=2)
        if len(parts) != 3:
            continue
        try:
            pid, ppid = int(parts[0]), int(parts[1])
        except ValueError:
            continue
        procs.append((pid, ppid, parts[2]))

    def orphaned(ppid: int) -> bool:
        """True if the parent process is positively identified as the init
        reaper (a true orphan). A live process whose parent is merely absent
        from the snapshot is left alone."""
        if ppid == 1:
            return True
        for opid, _, oargs in procs:
            if opid == ppid:
                return oargs.startswith("/init")
        return False

    server_pids = {pid for pid, _, args in procs if is_book_server(args)}
    killed = 0
    for pid, ppid, args in procs:
        matches = is_book_server(args) or (
            is_orphaned_kernel(args)
            and (ppid in server_pids or orphaned(ppid))
        )
        if not matches:
            continue
        try:
            os.kill(pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            continue
        killed += 1
        logger.info("Killed orphaned build process (pid %d): %s", pid, args[:120])
    if killed:
        logger.info("Cleaned up %d orphaned build process(es)", killed)
    return killed


def cmd_build(cfg: DocsConfig, args: argparse.Namespace) -> int:
    """Build documentation with Jupyter Book v2 (MyST)."""
    if not cfg.source_dir.exists():
        logger.error("Documentation source directory missing: %s", cfg.source_dir)
        return 1

    book_cmd = find_book_cli()
    if book_cmd is None:
        logger.error("Jupyter Book / MyST CLI not found; ensure jupyter-book is installed")
        return 1

    if args.clean:
        cmd_clean(cfg, args)

    if args.all and not args.clean:
        # Force re-execution of all notebooks by clearing the execution cache
        # (--clean above already clears it).
        logger.info("Clearing MyST execution cache (--all)")
        result = subprocess.run(
            [*book_cmd, "clean", "--execute", "-y"],
            cwd=cfg.source_dir,
        )
        if result.returncode != 0:
            logger.warning("myst clean --execute exited with code %d", result.returncode)

    logger.info("Building MyST site from %s", cfg.source_dir)
    command = [*book_cmd, "build", "--html"]
    if not args.no_execute:
        command.append("--execute")
        command.extend(["--execute-parallel", str(args.execute_parallel)])
    result = subprocess.run(command, cwd=cfg.source_dir)
    # The book CLI (mystmd) leaves its python jupyter_server running after
    # execution; reclaim it (and any kernels it spawned) so builds don't
    # accumulate orphaned processes.
    _cleanup_orphan_build_processes(cfg.source_dir)
    return result.returncode


def cmd_start(cfg: DocsConfig, args: argparse.Namespace) -> int:
    """Start the Jupyter Book (MySTMD) live preview server."""
    if not cfg.source_dir.exists():
        logger.error("Documentation source directory missing: %s", cfg.source_dir)
        return 1

    book_cmd = find_book_cli()
    if book_cmd is None:
        logger.error("Jupyter Book / MyST CLI not found; ensure jupyter-book is installed")
        return 1

    logger.info("Starting MyST dev server from %s", cfg.source_dir)
    result = subprocess.run([*book_cmd, "start"], cwd=cfg.source_dir)
    return result.returncode


def cmd_clean(cfg: DocsConfig, args: argparse.Namespace) -> int:
    """Remove the build directory and, when available, run myst clean."""
    book_cmd = find_book_cli()
    if book_cmd is not None:
        logger.info("Running Jupyter Book clean in %s", cfg.source_dir)
        result = subprocess.run([*book_cmd, "clean", "--all", "-y"], cwd=cfg.source_dir)
        if result.returncode != 0:
            logger.warning("Jupyter Book clean exited with code %d", result.returncode)
    else:
        logger.warning("Jupyter Book / MyST CLI not found; skipping clean")

    if cfg.build_dir.exists():
        logger.info("Removing %s", cfg.build_dir)
        shutil.rmtree(cfg.build_dir, ignore_errors=True)
        return 0

    logger.info("Build directory already absent: %s", cfg.build_dir)
    return 0


def cmd_serve(cfg: DocsConfig, args: argparse.Namespace) -> int:
    """Start a local preview server."""
    directory = args.dir if args.dir else cfg.html_dir
    return run_server(directory=directory, host=args.host, port=args.port)


def cmd_deploy(cfg: DocsConfig, args: argparse.Namespace) -> int:
    """Deploy built HTML to a target directory."""
    if not cfg.html_dir.exists():
        logger.error("HTML output missing: %s", cfg.html_dir)
        return 1

    target = args.target
    rsync = shutil.which("rsync")
    if rsync:
        command = [
            rsync,
            "-avz",
            "--delete",
            f"{cfg.html_dir}/",
            str(target),
        ]
        if args.dry_run:
            command.append("--dry-run")
        logger.info("Deploying with rsync: %s", " ".join(command))
        result = subprocess.run(command, cwd=cfg.root_dir)
        return result.returncode

    logger.warning("rsync not found; falling back to shutil.copytree")
    shutil.copytree(
        cfg.html_dir,
        Path(target),
        dirs_exist_ok=True,
    )
    return 0


def cmd_data_download(args: argparse.Namespace) -> int:
    """Download a system's dataset from CMADAAS into the local data dir."""
    try:
        target_paths = download_dataset(
            args.system,
            start_time=args.start_time,
            forecast_time=args.forecast_time,
            extra_forecast_times=args.extra_forecast_time,
            storage_base=args.storage_base,
            data_class=args.data_class,
            force=args.force,
        )
    except DataError as exc:
        logger.error("%s", exc)
        return 1
    for target_path in target_paths:
        print(target_path)
    return 0


def cmd_data_list(args: argparse.Namespace) -> int:
    """List local datasets with metadata."""
    data_root = get_data_root()
    datasets = list_datasets(data_root)
    print(f"数据根目录: {data_root}")
    if not datasets:
        print("（暂无数据，请使用 cedarkit-notebook data download <system> 下载）")
        return 0
    for system, metadata in datasets.items():
        query = metadata.get("query", {})
        print(f"\n[{system}] {metadata.get('description', '')}")
        print(
            f"  起报时次: {query.get('start_time', '-')}"
            f"  预报时效: {query.get('forecast_time', '-')}"
            f"  下载时间: {metadata.get('downloaded_at', '-')}"
        )
        for entry in metadata.get("files", []):
            size = entry.get("size", 0)
            forecast_time = entry.get("forecast_time", "-")
            print(
                f"  文件: {entry.get('path')} "
                f"(时效 {forecast_time}, {size / 1024**3:.2f} GiB)"
            )
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the argparse parser."""
    parser = argparse.ArgumentParser(
        prog="cedarkit-notebook",
        description="Build documentation and manage local datasets for cedarkit-notebook.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        help="Project root directory (default: auto-discover pyproject.toml)",
    )
    parser.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=0,
        help="Increase verbosity (-v for INFO, -vv for DEBUG)",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    build_parser = subparsers.add_parser("build", help="Build the documentation")
    build_parser.add_argument(
        "--clean",
        action="store_true",
        help="Clean the build directory before building",
    )
    build_parser.add_argument(
        "--all",
        action="store_true",
        help="Force re-execution of all notebooks (clears the MyST execution cache)",
    )
    build_parser.add_argument(
        "--no-execute",
        action="store_true",
        help="Skip executing notebooks (use existing outputs)",
    )
    build_parser.add_argument(
        "--execute-parallel",
        type=int,
        default=1,
        metavar="N",
        help="Maximum number of notebooks to execute in parallel (default: 1)",
    )

    subparsers.add_parser("clean", help="Remove the build directory")

    subparsers.add_parser(
        "start", help="Start the Jupyter Book (MySTMD) live preview server"
    )

    serve_parser = subparsers.add_parser("serve", help="Start a local preview server")
    serve_parser.add_argument(
        "--dir",
        type=Path,
        help="Directory to serve (default: html_dir from config)",
    )
    serve_parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="Host to bind to (default: 0.0.0.0)",
    )
    serve_parser.add_argument(
        "--port",
        type=int,
        default=0,
        help="Port to listen on (default: auto-select)",
    )

    deploy_parser = subparsers.add_parser(
        "deploy", help="Deploy built HTML to a target directory"
    )
    deploy_parser.add_argument(
        "target",
        help="rsync destination or local path",
    )
    deploy_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what rsync would do without copying",
    )

    data_parser = subparsers.add_parser(
        "data", help="Manage local datasets (download/list)"
    )
    data_parser.set_defaults(command="data")
    data_subparsers = data_parser.add_subparsers(dest="data_command", required=True)

    download_parser = data_subparsers.add_parser(
        "download", help="Download a system's dataset from CMADAAS"
    )
    download_parser.add_argument(
        "system",
        choices=sorted(SYSTEMS),
        help="System identifier (data/metadata/<system>.yaml file name)",
    )
    download_parser.add_argument(
        "--start-time",
        help="Start time in YYYYMMDDHH (default: current UTC day minus 2 days)",
    )
    download_parser.add_argument(
        "--forecast-time",
        default="24h",
        help="Primary forecast time such as 24h (default: 24h)",
    )
    download_parser.add_argument(
        "--extra-forecast-time",
        action="append",
        metavar="FT",
        help="Additional forecast time to download (repeatable; "
             "default: from system registry, e.g. 12h and 0h)",
    )
    download_parser.add_argument(
        "--storage-base",
        default="/CMADAAS",
        help="CMADAAS storage base directory (default: /CMADAAS)",
    )
    download_parser.add_argument(
        "--data-class",
        default="cmadaas",
        help="reki data class (default: cmadaas)",
    )
    download_parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite an existing local file",
    )

    data_subparsers.add_parser("list", help="List local datasets")

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    setup_logging(args.verbose)

    if args.command == "data":
        if args.data_command == "download":
            return cmd_data_download(args)
        if args.data_command == "list":
            return cmd_data_list(args)
        return 2

    try:
        cfg = load_config(args.root)
    except ProjectError as exc:
        logger.error("%s", exc)
        return 1

    if args.command == "build":
        return cmd_build(cfg, args)
    if args.command == "start":
        return cmd_start(cfg, args)
    if args.command == "clean":
        return cmd_clean(cfg, args)
    if args.command == "serve":
        return cmd_serve(cfg, args)
    if args.command == "deploy":
        return cmd_deploy(cfg, args)
    return 2


if __name__ == "__main__":
    sys.exit(main())
