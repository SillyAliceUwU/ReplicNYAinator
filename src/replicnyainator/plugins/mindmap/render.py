"""Writing the map as a single local HTML file: data and d3 inlined, opens from disk with no network."""

from __future__ import annotations

import json
import html as _html
from importlib.resources import files
from pathlib import Path


def render_html(map_json: dict, out: Path, title: str = "mind areas") -> Path:
    template = files(__package__).joinpath("viewer.html").read_text(encoding="utf-8")
    data = json.dumps(map_json, ensure_ascii=False).replace("</", "<\\/")
    d3 = files(__package__).joinpath("vendor/d3.v7.min.js").read_text(encoding="utf-8")
    # d3 is inlined so the map works fully offline; it goes in last so nothing inside it gets replaced
    page = template.replace("__TITLE__", _html.escape(title)).replace("__DATA__", data).replace("__D3__", d3)
    out.write_text(page, encoding="utf-8")
    return out
