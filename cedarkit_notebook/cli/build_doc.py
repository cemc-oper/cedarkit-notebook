"""CLI for building and previewing cedarkit-notebook documentation."""

from __future__ import annotations

import argparse
import logging
import shutil
import subprocess
import sys
from pathlib import Path

from cedarkit_notebook.config import DocsConfig, ProjectError, load_config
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


def find_myst() -> list[str] | None:
    """Return the myst CLI command as a list, or None if not found."""
    exe = shutil.which("myst")
    if exe:
        return [exe]
    return None


def cmd_build(cfg: DocsConfig, args: argparse.Namespace) -> int:
    """Build documentation with Jupyter Book."""
    if not cfg.source_dir.exists():
        logger.error("Documentation source directory missing: %s", cfg.source_dir)
        return 1

    myst_cmd = find_myst()
    if myst_cmd is None:
        logger.error("myst CLI not found; ensure mystmd is installed")
        return 1

    if args.clean:
        cmd_clean(cfg, args)

    logger.info("Building MyST site from %s", cfg.source_dir)
    command = [*myst_cmd, "build", "--html"]
    if not args.no_execute:
        command.append("--execute")
        command.extend(["--execute-parallel", str(args.execute_parallel)])
    result = subprocess.run(command, cwd=cfg.source_dir)
    return result.returncode


def cmd_start(cfg: DocsConfig, args: argparse.Namespace) -> int:
    """Start the Jupyter Book (MySTMD) live preview server."""
    if not cfg.source_dir.exists():
        logger.error("Documentation source directory missing: %s", cfg.source_dir)
        return 1

    myst_cmd = find_myst()
    if myst_cmd is None:
        logger.error("myst CLI not found; ensure mystmd is installed")
        return 1

    logger.info("Starting MyST dev server from %s", cfg.source_dir)
    command = [*myst_cmd, "start"]
    result = subprocess.run(command, cwd=cfg.source_dir)
    return result.returncode


def cmd_clean(cfg: DocsConfig, args: argparse.Namespace) -> int:
    """Remove the build directory and, when available, run myst clean."""
    myst_cmd = find_myst()
    if myst_cmd is not None:
        logger.info("Running myst clean in %s", cfg.source_dir)
        result = subprocess.run([*myst_cmd, "clean", "--all", "-y"], cwd=cfg.source_dir)
        if result.returncode != 0:
            logger.warning("myst clean exited with code %d", result.returncode)
    else:
        logger.warning("myst CLI not found; skipping myst clean")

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


def build_parser() -> argparse.ArgumentParser:
    """Build the argparse parser."""
    parser = argparse.ArgumentParser(
        prog="cedarkit-notebook-build",
        description="Build and preview cedarkit-notebook documentation.",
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
        help="Remove the build directory before building",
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

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    setup_logging(args.verbose)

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
