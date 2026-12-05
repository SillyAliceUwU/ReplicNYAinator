"""The `replic` command: one subcommand per installed plugin."""

from __future__ import annotations

import argparse
import sys

from .plugin import discover_plugins


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="replic", description="ReplicNYAinator harness core")
    sub = parser.add_subparsers(dest="plugin", metavar="PLUGIN")
    for plugin in discover_plugins():
        plugin.register_cli(sub)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 1
    return int(args.func(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
