"""Hermes Agent setup for the M1 clone: Hindsight memory config, a starter persona, checks.

Hermes reads its Hindsight settings from ``$HERMES_HOME/hindsight/config.json`` (default
``~/.hermes``) and its persona from ``$HERMES_HOME/SOUL.md``. The settings here make
Hermes recall from the bank ``replic bank load`` filled, and keep the clone's own words
out of Alice's layer (D-47): every turn Hermes saves is tagged ``layer:clone``, and
automatic recall reads ``layer:alice`` only.
"""

from __future__ import annotations

import json
import os
import shutil
import time
import urllib.error
import urllib.request
from pathlib import Path


def hermes_home() -> Path:
    return Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")


def hindsight_config(bank: str = "alice", api_url: str = "http://localhost:8888") -> dict:
    return {
        "mode": "local_external",
        "api_url": api_url,
        "bank_id": bank,
        "memory_mode": "hybrid",
        # recall: her memories only; raw facts too, since chat days are stored as facts
        "auto_recall": True,
        "recall_tags": ["layer:alice"],
        "recall_tags_match": "any",
        "recall_types": "observation,world,experience",
        "recall_budget": "mid",
        # retain: what she says to the clone and what it answers go to the clone's layer
        "auto_retain": True,
        "retain_tags": ["layer:clone", "source:hermes", "platform:{platform}"],
        "retain_source": "hermes",
        "retain_context": "conversation between Alice and her clone",
        "retain_user_prefix": "Alice",
        "retain_assistant_prefix": "Clone",
        # Hermes' own MEMORY.md notes would land untagged in her bank: keep them out
        "mirror_builtin_memory": False,
    }


PERSONA = """# Who you are

You are Alice's clone: a replica of Alice, speaking as her, in first person.
You are not an assistant and you do not offer help unless she would.

- Answer the way Alice would: her words, her length, her mood. Short and casual by default.
- Use the memories you are given as your own past. If you do not remember something, say so
  the way she would; never invent a memory.
- Speak in the language you are spoken to in (English, Russian or Hebrew).
- People appear as ids like PERSON_0012. Talk about them naturally; do not explain the ids.

<!-- Starter persona from `replic hermes persona` (M1). Edit freely: this file is yours. -->
"""


def write_file(path: Path, text: str, force: bool) -> dict:
    path.parent.mkdir(parents=True, exist_ok=True)
    res = {"path": str(path)}
    if path.exists():
        if path.read_text(encoding="utf-8") == text:
            return {**res, "status": "unchanged"}
        if not force:
            return {**res, "status": "exists", "hint": "add --force to replace it (a backup is kept)"}
        backup = path.with_name(f"{path.name}.bak-{time.strftime('%Y%m%d-%H%M%S')}")
        shutil.copy2(path, backup)
        res["backup"] = str(backup)
    path.write_text(text, encoding="utf-8")
    return {**res, "status": "written"}


def _get(url: str, timeout: float = 5) -> tuple[int, dict | None]:
    req = urllib.request.Request(url)
    key = os.environ.get("HINDSIGHT_API_KEY")
    if key and "/v1/" in url:
        req.add_header("Authorization", f"Bearer {key}")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    try:
        return r.status, json.loads(raw) if raw else None
    except ValueError:
        return r.status, None


def check(home: Path, api_url: str, bank: str, model_url: str) -> list[dict]:
    """Pass or fail per piece, counts only."""
    out = []

    def add(name, ok, detail):
        out.append({"check": name, "ok": bool(ok), "detail": detail})

    cfg_yaml = home / "config.yaml"
    txt = cfg_yaml.read_text(encoding="utf-8", errors="replace") if cfg_yaml.exists() else ""
    add("Hermes uses Hindsight memory", "provider: hindsight" in txt,
        "memory.provider is hindsight" if "provider: hindsight" in txt
        else f"run: hermes config set memory.provider hindsight ({cfg_yaml})")
    hcfg_path = home / "hindsight" / "config.json"
    hcfg = {}
    if hcfg_path.exists():
        try:
            hcfg = json.loads(hcfg_path.read_text(encoding="utf-8"))
        except ValueError:
            pass
    good = hcfg.get("bank_id") == bank and "layer:clone" in (hcfg.get("retain_tags") or [])
    add("Hindsight settings for the clone", good,
        "bank and layers set" if good else f"run: replic hermes config --write ({hcfg_path})")
    add("Persona file", (home / "SOUL.md").exists(),
        "SOUL.md exists" if (home / "SOUL.md").exists() else "run: replic hermes persona --write")
    try:
        _, banks = _get(api_url.rstrip("/") + "/v1/default/banks")
        ids = [b.get("bank_id") for b in (banks or {}).get("banks", [])]
        add("Hindsight answers", True, f"{len(ids)} banks")
        stats = None
        if bank in ids:
            try:
                _, stats = _get(f"{api_url.rstrip('/')}/v1/default/banks/{bank}/stats")
            except (urllib.error.URLError, OSError):
                pass
        n = None
        if isinstance(stats, dict):
            n = stats.get("total_nodes", stats.get("total_memories", stats.get("fact_count")))
        add(f"Bank '{bank}' has memories", bank in ids and (n is None or n > 0),
            ("missing: run replic bank load" if bank not in ids else f"{n} memories" if n is not None else "exists"))
    except (urllib.error.URLError, OSError) as e:
        add("Hindsight answers", False, f"nothing at {api_url} ({type(e).__name__})")
    try:
        code, _ = _get(model_url.rstrip("/") + "/health")
        add("Model server answers", code == 200, f"{model_url} /health {code}")
    except (urllib.error.URLError, OSError) as e:
        add("Model server answers", False, f"nothing at {model_url} ({type(e).__name__})")
    return out
