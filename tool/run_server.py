#!/usr/bin/env python3
"""Backward-compatibility wrapper for cedarkit_notebook.server.

This file preserves the old usage::

    python tool/run_server.py [DIRECTORY]

New code should use the ``cedarkit-notebook-build serve`` command instead.
"""

import sys

from cedarkit_notebook.server import main

if __name__ == "__main__":
    sys.exit(main())
