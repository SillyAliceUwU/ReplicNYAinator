"""Loading an export folder into memory."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class Bank:
    ids: list[str]
    texts: list[str]
    fact_types: list[str]
    dates: list[str | None]
    vectors: np.ndarray  # (n, d), L2-normalized
    entity_names: dict[str, str] = field(default_factory=dict)  # entity id -> name
    memory_entities: list[list[str]] = field(default_factory=list)  # per memory: entity ids
    manifest: dict = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.ids)


def _read_jsonl(path: Path):
    if not path.exists():
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)


def normalize(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return (vectors / norms).astype(np.float32)


def load_export(folder: Path) -> Bank:
    rows = list(_read_jsonl(folder / "memories.jsonl"))
    vectors = normalize(np.load(folder / "embeddings.npy"))
    if len(rows) != len(vectors):
        raise SystemExit(f"{len(rows)} memories but {len(vectors)} embeddings in {folder}")
    ids = [r["id"] for r in rows]
    index = {mid: i for i, mid in enumerate(ids)}
    entity_names = {e["id"]: e["name"] for e in _read_jsonl(folder / "entities.jsonl")}
    memory_entities: list[list[str]] = [[] for _ in ids]
    for link in _read_jsonl(folder / "unit_entities.jsonl"):
        i = index.get(link["unit_id"])
        if i is not None and link["entity_id"] in entity_names:
            memory_entities[i].append(link["entity_id"])
    manifest = json.loads((folder / "manifest.json").read_text()) if (folder / "manifest.json").exists() else {}
    return Bank(
        ids=ids,
        texts=[r.get("text") or "" for r in rows],
        fact_types=[r.get("fact_type") or "world" for r in rows],
        dates=[r.get("date") for r in rows],
        vectors=vectors,
        entity_names=entity_names,
        memory_entities=memory_entities,
        manifest=manifest,
    )
