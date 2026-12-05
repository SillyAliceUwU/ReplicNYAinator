"""Mind-map actions for the local web UI (the "Mind map" tab of ``replic chats ui``).

Every action returns ids, counts and file names only, never memory text. The map
files themselves stay in ``maps/`` on this PC and are opened from there.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
INSTALL_HINT = 'The mind map needs its extras. Close this window and run:  uv pip install -e ".[mindmap,export]"'


def _check_name(name: str) -> str:
    name = (name or "").strip()
    if not NAME_RE.match(name) or ".." in name:
        raise ValueError("Map name: letters, digits, dash, dot or underscore only (up to 64).")
    return name


def list_maps(maps_dir: Path) -> list[dict]:
    out = []
    for p in sorted(maps_dir.glob("*.mindmap.html"), key=lambda p: p.stat().st_mtime, reverse=True):
        name = p.name[: -len(".mindmap.html")]
        stats = {}
        j = p.with_name(name + ".mindmap.json")
        if j.exists():
            try:
                data = json.loads(j.read_text(encoding="utf-8"))
                stats = (data.get("meta") or {}).get("stats") or {}
            except (OSError, ValueError):
                pass
        out.append({"name": name, "built_unix": int(p.stat().st_mtime), "stats": stats})
    return out


def map_file(maps_dir: Path, name: str) -> Path:
    path = maps_dir / (_check_name(name) + ".mindmap.html")
    if not path.is_file():
        raise KeyError(name)
    return path


def _build(folder: Path, out: Path) -> dict:
    from .build import BuildSettings, MindAreaBuilder
    from .data import load_export
    from .render import render_html

    bank = load_export(folder)
    mind_map = MindAreaBuilder(bank, BuildSettings()).build()
    out.parent.mkdir(parents=True, exist_ok=True)
    data = mind_map.to_json()
    out.with_name(out.name + ".mindmap.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    render_html(data, out.with_name(out.name + ".mindmap.html"), title=str(bank.manifest.get("bank_id", out.name)))
    return {"name": out.name, "stats": mind_map.stats()}


def demo(maps_dir: Path) -> dict:
    try:
        from .synthetic import make_synthetic
    except ImportError as e:
        raise ValueError(INSTALL_HINT) from e
    folder = maps_dir / "demo-export"
    make_synthetic(folder)
    return _build(folder, maps_dir / "demo")


def banks(dsn: str, schema: str | None) -> list[dict]:
    try:
        from .export import list_banks
    except ImportError as e:
        raise ValueError(INSTALL_HINT) from e
    if not (dsn or "").strip().startswith(("postgresql://", "postgres://")):
        raise ValueError("The database address starts with postgresql://")
    try:
        return [{"bank_id": b, "memories": n} for b, n in list_banks(dsn.strip(), schema or None)]
    except SystemExit as e:  # missing psycopg
        raise ValueError(INSTALL_HINT) from e


def build_bank(dsn: str, bank_id: str, schema: str | None, name: str, maps_dir: Path, exports_dir: Path) -> dict:
    try:
        from .export import export_bank
    except ImportError as e:
        raise ValueError(INSTALL_HINT) from e
    name = _check_name(name)
    folder = exports_dir / name
    try:
        manifest = export_bank(dsn.strip(), bank_id, folder, schema or None)
    except SystemExit as e:  # missing psycopg
        raise ValueError(INSTALL_HINT) from e
    result = _build(folder, maps_dir / name)
    result["memories"] = manifest.get("memories")
    return result
