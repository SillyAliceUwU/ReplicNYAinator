"""Hermes plugin: set up Hermes Agent as the M1 clone and check it is all connected.

    replic hermes config [--write] [--force]    Hindsight memory settings for Hermes
    replic hermes persona [--write] [--force]   a starter persona (SOUL.md) to edit
    replic hermes check                         is Hermes, Hindsight, the bank and the model up?

Without --write the file is printed, so you can look first. Writing never overwrites a
changed file unless --force is given, and then a dated backup is kept. Plugins never
import Hermes itself; this one only writes the files Hermes reads.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

DEFAULT_URL = os.environ.get("HINDSIGHT_URL", "http://localhost:8888")
DEFAULT_MODEL = os.environ.get("MODEL_SERVER_URL", "http://localhost:8080")


class HermesPlugin:
    name = "hermes"
    description = "Set up Hermes Agent as the clone and check the connections"

    def register_cli(self, subparsers: argparse._SubParsersAction) -> None:
        from .setup import hermes_home

        p = subparsers.add_parser(self.name, help=self.description)
        sub = p.add_subparsers(dest="action", metavar="ACTION")

        def common(sp):
            sp.add_argument("--home", type=Path, default=hermes_home(), help="Hermes folder (default %(default)s)")
            sp.add_argument("--bank", default="alice", help="bank id (default %(default)s)")
            sp.add_argument("--url", default=DEFAULT_URL, help="Hindsight API address (default %(default)s)")
            return sp

        c = common(sub.add_parser("config", help="Hindsight memory settings for Hermes"))
        c.add_argument("--write", action="store_true", help="write to HOME/hindsight/config.json")
        c.add_argument("--force", action="store_true", help="replace a different file (keeps a backup)")
        c.set_defaults(func=_config)
        s = common(sub.add_parser("persona", help="starter persona file (SOUL.md)"))
        s.add_argument("--write", action="store_true", help="write to HOME/SOUL.md")
        s.add_argument("--force", action="store_true", help="replace a different file (keeps a backup)")
        s.set_defaults(func=_persona)
        k = common(sub.add_parser("check", help="check Hermes, Hindsight, the bank and the model server"))
        k.add_argument("--model-url", default=DEFAULT_MODEL, help="llama.cpp server (default %(default)s)")
        k.set_defaults(func=_check)


def _config(args) -> int:
    from .setup import hindsight_config, write_file
    text = json.dumps(hindsight_config(args.bank, args.url), indent=2) + "\n"
    if not args.write:
        print(text, end="")
        return 0
    res = write_file(args.home / "hindsight" / "config.json", text, args.force)
    print(json.dumps(res, indent=2))
    return 1 if res["status"] == "exists" else 0


def _persona(args) -> int:
    from .setup import PERSONA, write_file
    if not args.write:
        print(PERSONA, end="")
        return 0
    res = write_file(args.home / "SOUL.md", PERSONA, args.force)
    print(json.dumps(res, indent=2))
    return 1 if res["status"] == "exists" else 0


def _check(args) -> int:
    from .setup import check
    res = check(args.home, args.url, args.bank, args.model_url)
    for r in res:
        print(f"{'ok  ' if r['ok'] else 'FAIL'}  {r['check']}: {r['detail']}")
    return 0 if all(r["ok"] for r in res) else 1


plugin = HermesPlugin()
