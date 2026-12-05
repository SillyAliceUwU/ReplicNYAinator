"""Chat ingest plugin: chat exports -> one normalized SQLite store.

    replic chats import telegram PATH     import a Telegram Desktop JSON export
    replic chats stats                    counts of what is stored
    replic chats list                     chats with counts (titles only with --show-titles)
    replic chats exclude CONV_ID          drop a chat for good (and what was imported from it)
    replic chats contacts list|merge|circle
    replic chats bots [--show-titles]     bot chats with counts
    replic chats bots clone NAME|CONV_ID  mark a bot as one of your clones
    replic chats dump --out FILE.jsonl    messages with contact ids, for later phases
    replic chats ui                       local web UI for all of the above
    replic chats demo                     the whole thing on a synthetic export

Channels are never imported, nor any chat Alice never wrote in (see rules.py).
Every command prints counts and ids only, never message text or names, unless a
``--show-...`` flag asks for names on your own screen.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

DEFAULT_DB = Path("data/chats.sqlite")


class ChatsPlugin:
    name = "chats"
    description = "Import chat exports into one normalized store"

    def register_cli(self, subparsers: argparse._SubParsersAction) -> None:
        from .rules import Rules

        p = subparsers.add_parser(self.name, help=self.description)
        sub = p.add_subparsers(dest="action", metavar="ACTION")

        def with_db(sp):
            sp.add_argument("--db", type=Path, default=DEFAULT_DB, help=f"store file (default {DEFAULT_DB})")
            return sp

        imp = with_db(sub.add_parser("import", help="import an export"))
        imp.add_argument("platform", choices=["telegram"])
        imp.add_argument("path", type=Path, help="export folder or its result.json")
        imp.add_argument("--self-id", help="your Telegram user id, only for single-chat exports")
        imp.add_argument("--dry-run", action="store_true", help="count only, write nothing")
        d = Rules()
        imp.add_argument("--min-own", type=int, default=d.min_own,
                         help="skip chats where you wrote fewer messages than this (default %(default)s)")
        imp.add_argument("--group-context", type=int, default=d.group_context,
                         help="in groups keep this many messages before each of yours; 0 keeps all (default %(default)s)")
        imp.add_argument("--skip-bots", action="store_true", help="leave out bot chats")
        imp.add_argument("--keep-forward-text", action="store_true", help="keep the text of forwarded messages")
        imp.set_defaults(func=_import)

        with_db(sub.add_parser("stats", help="counts of what is stored")).set_defaults(func=_stats)

        ls = with_db(sub.add_parser("list", help="stored chats with counts"))
        ls.add_argument("--show-titles", action="store_true", help="print chat titles (your screen only)")
        ls.set_defaults(func=_list)

        ex = with_db(sub.add_parser("exclude", help="drop a chat for good"))
        ex.add_argument("conv_id")
        ex.set_defaults(func=_exclude)
        un = with_db(sub.add_parser("unexclude", help="allow a chat again on the next import"))
        un.add_argument("conv_id")
        un.set_defaults(func=_unexclude)

        ct = sub.add_parser("contacts", help="pseudonymous contact ids and circles")
        csub = ct.add_subparsers(dest="contacts_action", metavar="ACTION")
        cl = with_db(csub.add_parser("list", help="contact ids with counts"))
        cl.add_argument("--show-names", action="store_true", help="print display names (your screen only)")
        cl.set_defaults(func=_contacts_list)
        cm = with_db(csub.add_parser("merge", help="same person under two ids: keep the first"))
        cm.add_argument("keep")
        cm.add_argument("other")
        cm.set_defaults(func=_contacts_merge)
        cc = with_db(csub.add_parser("circle", help="put a contact in a circle (family, close, ...)"))
        cc.add_argument("contact_id")
        cc.add_argument("circle")
        cc.add_argument("--remove", action="store_true")
        cc.set_defaults(func=_contacts_circle)
        ct.set_defaults(func=lambda a: ct.print_help() or 1)

        bots = with_db(sub.add_parser("bots", help="bot chats; mark which bots are your clones"))
        bots.add_argument("--show-titles", action="store_true", help="print bot names (your screen only)")
        bots.set_defaults(func=_bots_list)
        bsub = bots.add_subparsers(dest="bots_action", metavar="ACTION")
        for name, helptext, role in (("clone", "mark a bot as one of your clones", "clone"),
                                     ("unclone", "make a bot an ordinary bot again", None)):
            b = with_db(bsub.add_parser(name, help=helptext))
            b.add_argument("bot", help="the bot chat's name as Telegram shows it, or its conv id (telegram:123)")
            b.set_defaults(func=_bots_mark, role=role)

        dump = with_db(sub.add_parser("dump", help="write messages with contact ids as JSON lines"))
        dump.add_argument("--out", type=Path, required=True)
        dump.set_defaults(func=_dump)

        ui = with_db(sub.add_parser("ui", help="open the local web UI"))
        ui.add_argument("--port", type=int, default=8765)
        ui.add_argument("--no-browser", action="store_true", help="don't open a browser tab")
        ui.add_argument("--demo", action="store_true", help="use a throwaway store with a synthetic export")
        ui.set_defaults(func=_ui)

        demo = sub.add_parser("demo", help="import a synthetic export into a throwaway store")
        demo.set_defaults(func=_demo)

        p.set_defaults(func=lambda a: p.print_help() or 1)


def _print(obj) -> None:
    print(json.dumps(obj, indent=2, ensure_ascii=False))


def _store(args):
    from .store import ChatStore

    return ChatStore(args.db)


def _import(args) -> int:
    from .ingest import import_telegram
    from .rules import Rules
    from .telegram import ExportError

    rules = Rules(args.min_own, args.skip_bots, args.keep_forward_text, args.group_context)
    store = _store(args)
    try:
        _print(import_telegram(store, args.path, rules, args.self_id, args.dry_run))
    except ExportError as e:
        print(f"error: {e}")
        return 2
    finally:
        store.close()
    return 0


def _stats(args) -> int:
    store = _store(args)
    _print(store.stats())
    store.close()
    return 0


def _list(args) -> int:
    store = _store(args)
    rows = store.db.execute(
        "SELECT c.conv_id, c.kind, c.title, COUNT(m.msg_id),"
        " SUM(m.speaker_uid='self' AND m.forwarded=0) FROM conversations c"
        " LEFT JOIN messages m USING(conv_id) GROUP BY c.conv_id ORDER BY 4 DESC"
    ).fetchall()
    for conv_id, kind, title, n, own in rows:
        line = f"{conv_id}\t{kind}\t{n} messages\t{own or 0} yours"
        print(line + (f"\t{title}" if args.show_titles and title else ""))
    print(f"{len(rows)} chats")
    store.close()
    return 0


def _exclude(args) -> int:
    store = _store(args)
    n = store.exclude(args.conv_id)
    print(f"excluded {args.conv_id}; removed {n} stored messages; later imports skip it")
    store.close()
    return 0


def _unexclude(args) -> int:
    store = _store(args)
    store.unexclude(args.conv_id)
    print(f"{args.conv_id} will be imported again if you wrote in it")
    store.close()
    return 0


def _contacts_list(args) -> int:
    store = _store(args)
    rows = store.db.execute(
        "SELECT r.final_id, GROUP_CONCAT(DISTINCT i.platform_uid),"
        " (SELECT COUNT(*) FROM messages m JOIN identities i2 ON i2.platform_uid=m.speaker_uid"
        "   JOIN contact_resolved r2 ON r2.contact_id=i2.contact_id WHERE r2.final_id=r.final_id),"
        " (SELECT GROUP_CONCAT(circle) FROM circles WHERE contact_id=r.final_id)"
        " FROM identities i JOIN contact_resolved r ON r.contact_id=i.contact_id"
        " WHERE r.final_id NOT IN ('alice', 'clone') AND i.platform_uid NOT IN (SELECT platform_uid FROM clone_accounts) GROUP BY r.final_id ORDER BY 3 DESC"
    ).fetchall()
    for cid, uids, n, circles in rows:
        line = f"{cid}\t{n} messages\tcircles: {circles or '-'}"
        if args.show_names:
            names = [r[0] for r in store.db.execute(
                "SELECT DISTINCT name FROM identity_names WHERE platform_uid IN (%s)"
                % ",".join("?" * len(uids.split(","))), uids.split(","))]
            line += f"\t{uids}\t{' / '.join(names)}"
        print(line)
    print(f"{len(rows)} contacts")
    store.close()
    return 0


def _contacts_merge(args) -> int:
    store = _store(args)
    try:
        kept = store.merge(args.keep, args.other)
    except KeyError as e:
        print(f"error: unknown contact {e}")
        return 2
    print(f"merged; both ids now resolve to {kept}")
    store.close()
    return 0


def _contacts_circle(args) -> int:
    store = _store(args)
    try:
        (store.remove_circle if args.remove else store.add_circle)(args.contact_id, args.circle)
    except KeyError as e:
        print(f"error: unknown contact {e}")
        return 2
    print("done")
    store.close()
    return 0


def _bots_list(args) -> int:
    store = _store(args)
    rows = store.db.execute(
        "SELECT c.conv_id, c.title, CASE WHEN c.peer_uid IN (SELECT platform_uid FROM clone_accounts)"
        " THEN 'clone' END, COUNT(m.msg_id),"
        " SUM(m.speaker_uid='self' AND m.forwarded=0) FROM conversations c"
        " LEFT JOIN messages m ON m.conv_id=c.conv_id WHERE c.kind='bot' GROUP BY c.conv_id ORDER BY 4 DESC"
    ).fetchall()
    for conv_id, title, cid, n, own in rows:
        line = f"{conv_id}\t{'clone' if cid == 'clone' else 'bot'}\t{n} messages\t{own or 0} yours"
        print(line + (f"\t{title}" if args.show_titles and title else ""))
    print(f"{len(rows)} bot chats")
    store.close()
    return 0


def _bots_mark(args) -> int:
    store = _store(args)
    n = store.mark_bot(args.bot, args.role)
    store.close()
    if n == 0:
        print("error: no imported bot chat has that name or id (import first; `replic chats bots` lists them)")
        return 2
    print(f"{n} bot chat(s) now {'your clone' if args.role else 'an ordinary bot'}")
    return 0


def _dump(args) -> int:
    store = _store(args)
    cur = store.db.execute("SELECT * FROM messages_v ORDER BY ts_unix, conv_id, msg_id")
    cols = [d[0] for d in cur.description]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(args.out, "w", encoding="utf-8") as f:
        for row in cur:
            f.write(json.dumps(dict(zip(cols, row)), ensure_ascii=False) + "\n")
            n += 1
    print(f"wrote {n} messages to {args.out}")
    store.close()
    return 0


def _ui(args) -> int:
    from .ui import serve

    if args.demo:
        from .synthetic import write_export

        tmp = Path(tempfile.mkdtemp(prefix="replic-demo-"))
        write_export(tmp / "export")
        args.db = tmp / "chats.sqlite"
        print(f"demo store; synthetic export to import: {tmp / 'export'}")
    serve(args.db, args.port, not args.no_browser)
    return 0


def _demo(args) -> int:
    from .ingest import import_telegram
    from .rules import Rules
    from .store import ChatStore
    from .synthetic import write_export

    with tempfile.TemporaryDirectory() as tmp:
        write_export(Path(tmp) / "export")
        store = ChatStore(Path(tmp) / "chats.sqlite")
        print("first import:")
        _print(import_telegram(store, Path(tmp) / "export", Rules()))
        print("same export again (should add nothing):")
        _print(import_telegram(store, Path(tmp) / "export", Rules())["counts"])
        _print(store.stats())
        store.close()
    return 0


plugin = ChatsPlugin()
