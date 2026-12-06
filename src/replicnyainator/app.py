"""Double-click entry point: the local UI as one program (ReplicNYAinator.exe).

Built into a single Windows .exe by .github/workflows/windows-exe.yml. It works in
the folder it sits in: the chat store goes to ``data/``, maps to ``maps/`` and
exports to ``exports/`` next to the .exe, the same folders the ``replic`` commands
use when run from there. Put the .exe in your ReplicNYAinator folder and both share
one store.

Temporary: once the UI lives inside the main harness program this launcher becomes
redundant and should be removed.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path


def home_dir() -> Path:
    if getattr(sys, "frozen", False):  # running as the built .exe
        return Path(sys.executable).resolve().parent
    return Path.cwd()


def selftest() -> int:
    """Import every part the UI needs; the build checks this before publishing."""
    from .plugins.chats import ui  # noqa: F401
    from .plugins.chats.ui import PAGE
    from .plugins.mindmap import ui_api  # noqa: F401
    from .plugins.mindmap.build import BuildSettings  # noqa: F401
    import numpy  # noqa: F401
    import sklearn  # noqa: F401

    assert PAGE.exists(), PAGE
    print("selftest ok")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="ReplicNYAinator", description="Open the ReplicNYAinator UI")
    p.add_argument("--port", type=int, default=8765)
    p.add_argument("--no-browser", action="store_true")
    p.add_argument("--selftest", action="store_true", help=argparse.SUPPRESS)
    args = p.parse_args(argv)
    if args.selftest:
        return selftest()

    os.chdir(home_dir())
    from .plugins.chats.ui import serve

    if os.name == "nt":
        os.system("title ReplicNYAinator nya~")
    print(r"""
     /\_/\     ReplicNYAinator
    ( o.o )    your clone's memory den
     > ^ <     nya~
""", flush=True)
    print(f"Working folder: {Path.cwd()}", flush=True)
    print("Your browser opens by itself. Close this window to stop. =^.^=", flush=True)
    serve(Path("data/chats.sqlite"), args.port, not args.no_browser)
    return 0


if __name__ == "__main__":
    sys.exit(main())
