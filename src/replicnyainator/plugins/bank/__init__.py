"""Bank plugin: load memories into Hindsight banks.

    replic bank load [--bank alice] [--url URL]   send Alice's own chat messages to a bank
    replic bank load --dry-run                     count what would be sent, send nothing
    replic bank status                             what has been loaded, per bank

Reads the chat store (``data/chats.sqlite``) read-only, and keeps its own small record
of what was sent in ``data/bank.sqlite``, so re-runs send only new or changed days.
Prints counts only, never message text.
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

DEFAULT_CHATS = Path("data/chats.sqlite")
DEFAULT_STATE = Path("data/bank.sqlite")
DEFAULT_URL = os.environ.get("HINDSIGHT_URL", "http://localhost:8888")


class BankPlugin:
    name = "bank"
    description = "Load memories into Hindsight banks"

    def register_cli(self, subparsers: argparse._SubParsersAction) -> None:
        p = subparsers.add_parser(self.name, help=self.description)
        sub = p.add_subparsers(dest="action", metavar="ACTION")
        ld = sub.add_parser("load", help="send your own chat messages to a bank")
        ld.add_argument("--db", type=Path, default=DEFAULT_CHATS, help=f"chat store (default {DEFAULT_CHATS})")
        ld.add_argument("--state", type=Path, default=DEFAULT_STATE, help=f"load record (default {DEFAULT_STATE})")
        ld.add_argument("--url", default=DEFAULT_URL, help="Hindsight API address (default %(default)s, or HINDSIGHT_URL)")
        ld.add_argument("--bank", default="alice", help="bank id (default %(default)s)")
        ld.add_argument("--layer", default="alice", help="layer tag on every memory (default %(default)s)")
        ld.add_argument("--batch", type=int, default=20, help="days per request (default %(default)s)")
        ld.add_argument("--wait", action="store_true", help="wait for Hindsight to finish each batch")
        ld.add_argument("--dry-run", action="store_true", help="count only, send nothing")
        ld.set_defaults(func=_load)
        stt = sub.add_parser("status", help="what has been loaded, per bank")
        stt.add_argument("--state", type=Path, default=DEFAULT_STATE)
        stt.set_defaults(func=_status)


def _load(args) -> int:
    from .load import Hindsight, load
    if not Path(args.db).exists():
        print(json.dumps({"error": f"no chat store at {args.db}; import a chat export first"}))
        return 1
    client = None if args.dry_run else Hindsight(args.url, os.environ.get("HINDSIGHT_API_KEY"))
    res = load(args.db, args.state, client, args.bank, args.layer, args.batch, args.wait, args.dry_run)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 1 if res["errors"] else 0


def _status(args) -> int:
    from .load import status
    print(json.dumps(status(args.state), indent=2))
    return 0


plugin = BankPlugin()
