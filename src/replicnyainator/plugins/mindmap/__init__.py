"""Mind-area map plugin: zoomable, overlapping groups over a Hindsight bank.

    replic mindmap banks  --dsn URL                     list banks and memory counts
    replic mindmap export --dsn URL --bank ID --out DIR read-only export of one bank
    replic mindmap build  --input DIR --out NAME        build areas, write NAME.mindmap.json/.html
    replic mindmap demo   --out NAME                    the same, on synthetic memories

Only counts are printed. Memory text stays in the files on your machine.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


class MindMapPlugin:
    name = "mindmap"
    description = "Zoomable mind-area map over a Hindsight bank"

    def register_cli(self, subparsers: argparse._SubParsersAction) -> None:
        p = subparsers.add_parser(self.name, help=self.description)
        sub = p.add_subparsers(dest="action", metavar="ACTION")

        banks = sub.add_parser("banks", help="list bank ids and memory counts")
        banks.add_argument("--dsn", required=True, help="Postgres URL, e.g. postgresql://user@localhost:5432/hindsight")
        banks.add_argument("--schema", help="Postgres schema, if Hindsight used more than one")
        banks.set_defaults(func=_banks)

        exp = sub.add_parser("export", help="read-only export of one bank to a folder")
        exp.add_argument("--dsn", required=True)
        exp.add_argument("--bank", required=True)
        exp.add_argument("--out", required=True, type=Path)
        exp.add_argument("--schema", help="Postgres schema, if Hindsight used more than one")
        exp.set_defaults(func=_export)

        build = sub.add_parser("build", help="build areas from an export folder")
        build.add_argument("--input", required=True, type=Path)
        build.add_argument("--out", required=True, type=Path, help="output name, without extension")
        _add_settings(build)
        build.set_defaults(func=_build)

        demo = sub.add_parser("demo", help="build a map from synthetic memories")
        demo.add_argument("--out", type=Path, default=Path("maps/demo"))
        demo.add_argument("--n", type=int, default=1200)
        _add_settings(demo)
        demo.set_defaults(func=_demo)

        p.set_defaults(func=lambda a: p.print_help() or 1)


def _add_settings(p: argparse.ArgumentParser) -> None:
    from .build import BuildSettings

    for name, default in vars(BuildSettings()).items():
        p.add_argument(f"--{name.replace('_', '-')}", dest=name, type=type(default), default=default)


def _settings(args):
    from .build import BuildSettings

    return BuildSettings(**{k: getattr(args, k) for k in vars(BuildSettings())})


def _banks(args) -> int:
    from .export import list_banks

    for bank_id, count in list_banks(args.dsn, args.schema):
        print(f"{bank_id}\t{count} memories")
    return 0


def _export(args) -> int:
    from .export import export_bank

    manifest = export_bank(args.dsn, args.bank, args.out, args.schema)
    print(json.dumps({k: manifest[k] for k in ("bank_id", "memories", "dimensions", "entities", "entity_mentions")}))
    return 0


def _build_from(folder: Path, out: Path, args) -> int:
    from .build import MindAreaBuilder
    from .data import load_export
    from .render import render_html

    bank = load_export(folder)
    mind_map = MindAreaBuilder(bank, _settings(args)).build()
    out.parent.mkdir(parents=True, exist_ok=True)
    data = mind_map.to_json()
    json_path = out.with_name(out.name + ".mindmap.json")
    json_path.write_text(json.dumps(data, ensure_ascii=False))
    html_path = render_html(data, out.with_name(out.name + ".mindmap.html"), title=str(bank.manifest.get("bank_id", out.name)))
    print(json.dumps(mind_map.stats()))
    print(f"Open {html_path} in a browser.")
    return 0


def _build(args) -> int:
    return _build_from(args.input, args.out, args)


def _demo(args) -> int:
    from .synthetic import make_synthetic

    folder = args.out.with_name(args.out.name + "-export")
    make_synthetic(folder, n=args.n)
    return _build_from(folder, args.out, args)


plugin = MindMapPlugin()
