"""Local HTTP preview server for built documentation."""

from __future__ import annotations

import argparse
import logging
import socket
import sys
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

logger = logging.getLogger(__name__)


def get_host_ip() -> str:
    """Return a non-loopback IPv4 address, or 127.0.0.1 as fallback."""
    try:
        hostname = socket.gethostname()
        addrs = socket.getaddrinfo(hostname, None, socket.AF_INET)
        ips = {info[4][0] for info in addrs}
        ips.discard("127.0.0.1")
        if ips:
            return sorted(ips)[0]
    except Exception:
        pass
    return "127.0.0.1"


def get_free_port() -> int:
    """Return an available TCP port."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def run_server(
    directory: Path | str | None = None,
    host: str = "0.0.0.0",
    port: int = 0,
) -> int:
    """Start a simple HTTP server to preview built documentation.

    Parameters
    ----------
    directory
        Directory to serve. Defaults to the configured html_dir.
    host
        Host to bind to. Use ``0.0.0.0`` to listen on all interfaces.
    port
        Port to listen on. Use ``0`` to auto-select a free port.

    Returns
    -------
    int
        Exit code.
    """
    if directory is None:
        from cedarkit_notebook.config import load_config

        cfg = load_config()
        directory = cfg.html_dir

    directory = Path(directory).resolve()
    if not directory.exists():
        logger.error("Directory does not exist: %s", directory)
        return 1
    if not directory.is_dir():
        logger.error("Not a directory: %s", directory)
        return 1

    bind_host = "" if host == "0.0.0.0" else host
    chosen_port = port or get_free_port()

    handler = partial(SimpleHTTPRequestHandler, directory=str(directory))
    httpd = HTTPServer((bind_host, chosen_port), handler)

    display_host = get_host_ip() if host == "0.0.0.0" else host

    logger.info("Starting preview server for %s", directory)
    # Use print() (not logger.info) so the URL always shows regardless of verbosity.
    print(f"Preview server started, visit: http://localhost:{chosen_port}")
    if host == "0.0.0.0" and display_host != "127.0.0.1":
        print(f"LAN access:         http://{display_host}:{chosen_port}")

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        logger.info("Server stopped")
    finally:
        httpd.server_close()
    return 0


def main(argv: list[str] | None = None) -> int:
    """CLI entry point kept for ``python tool/run_server.py [dir]``."""
    parser = _build_arg_parser()
    args = parser.parse_args(argv)
    return run_server(directory=args.directory)


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Preview built cedarkit-notebook documentation."
    )
    parser.add_argument(
        "directory",
        nargs="?",
        help="Directory to serve (default: docs/_build/html from config)",
    )
    return parser


if __name__ == "__main__":
    sys.exit(main())
