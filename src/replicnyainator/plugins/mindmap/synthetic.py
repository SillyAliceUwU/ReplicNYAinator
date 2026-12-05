"""Fake memories for testing the map without touching real data.

Topics nest two levels deep (domain > subtopic), vectors are built from that
nesting plus noise, and some memories deliberately sit between two subtopics so
overlap has something to find.
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

DOMAINS = {
    "music": {
        "synth jamming": ["synth", "patch", "oscillator", "jam", "modular"],
        "concerts": ["concert", "crowd", "stage", "ticket", "encore"],
        "playlists": ["playlist", "track", "shuffle", "mix", "album"],
    },
    "coding": {
        "memory systems": ["hindsight", "bank", "recall", "embedding", "vector"],
        "game modding": ["mod", "shader", "texture", "engine", "patch"],
        "home server": ["server", "docker", "nvme", "backup", "linux"],
    },
    "friends": {
        "late night calls": ["call", "night", "voice", "talked", "laughing"],
        "board games": ["board", "dice", "game", "turn", "cards"],
    },
    "school": {
        "exams": ["exam", "study", "grade", "teacher", "notes"],
        "art class": ["drawing", "paint", "sketch", "canvas", "colour"],
    },
    "diary": {
        "moods": ["tired", "happy", "anxious", "calm", "restless"],
        "dreams": ["dream", "falling", "ocean", "strange", "woke"],
    },
}
PEOPLE = ["Mira", "Tomas", "Yael", "Dima", "Noa", "Lev", "Sasha", "Ori"]
TEMPLATES = [
    "Spent the evening on {a} and {b} with {p}.",
    "{p} said the {a} thing reminded them of {b}.",
    "Kept thinking about {a}, then {b}, before sleeping.",
    "Remember when {p} and I got lost in {a} and {b}?",
    "Wrote down a note about {a} and {b}.",
]


def make_synthetic(out_dir: Path, n: int = 1200, dim: int = 64, seed: int = 7) -> dict:
    rng = np.random.default_rng(seed)
    rnd = random.Random(seed)
    out_dir.mkdir(parents=True, exist_ok=True)

    domain_vecs = {d: rng.normal(size=dim) for d in DOMAINS}
    sub_vecs = {
        (d, s): domain_vecs[d] + 0.8 * rng.normal(size=dim)
        for d, subs in DOMAINS.items() for s in subs
    }
    keys = list(sub_vecs)
    people = [{"id": f"ent-{i}", "name": name, "mentions": 0} for i, name in enumerate(PEOPLE)]
    start = datetime(2016, 1, 1)

    memories, vectors, links = [], [], []
    for i in range(n):
        d, s = rnd.choice(keys)
        words = DOMAINS[d][s]
        vec = sub_vecs[(d, s)].copy()
        if rnd.random() < 0.12:  # a memory that sits between two subtopics
            d2, s2 = rnd.choice(keys)
            vec = 0.5 * vec + 0.5 * sub_vecs[(d2, s2)]
            words = words + DOMAINS[d2][s2]
        vec += 1.1 * rng.normal(size=dim)
        person = rnd.choice(people)
        person["mentions"] += 1
        text = rnd.choice(TEMPLATES).format(a=rnd.choice(words), b=rnd.choice(words), p=person["name"])
        mid = f"mem-{i:05d}"
        memories.append({
            "id": mid,
            "text": text,
            "fact_type": rnd.choice(["experience", "world", "observation"]),
            "date": (start + timedelta(days=rnd.randrange(3650))).isoformat(),
            "document_id": None,
        })
        vectors.append(vec)
        links.append({"unit_id": mid, "entity_id": person["id"]})

    with open(out_dir / "memories.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(m) + "\n" for m in memories)
    np.save(out_dir / "embeddings.npy", np.asarray(vectors, dtype=np.float32))
    with open(out_dir / "entities.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(p) + "\n" for p in people)
    with open(out_dir / "unit_entities.jsonl", "w", encoding="utf-8") as f:
        f.writelines(json.dumps(link) + "\n" for link in links)
    manifest = {"bank_id": "synthetic", "memories": n, "dimensions": dim, "entities": len(people), "synthetic": True}
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest
