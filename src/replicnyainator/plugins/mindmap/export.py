"""Read-only export of one Hindsight bank to a local folder.

Works on a pg0 (embedded Postgres) instance or any Postgres that Hindsight used.
The session is set to read-only, so nothing in the bank can change. Point it at a
copy of a backup if you want to be extra careful.

Output folder:
    manifest.json       counts and where it came from (no contents)
    memories.jsonl      one memory per line: id, text, fact_type, date, document_id
    embeddings.npy      float32 matrix, one row per memory, same order
    entities.jsonl      id, name, mentions
    unit_entities.jsonl memory id -> entity id
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np


def _connect(dsn: str):
    try:
        import psycopg
    except ImportError as e:  # pragma: no cover
        raise SystemExit("Export needs psycopg: pip install 'replicnyainator[export]'") from e
    conn = psycopg.connect(dsn)
    conn.execute("SET client_encoding TO 'UTF8'")  # an SQL_ASCII server would otherwise hand back bytes
    conn.execute("SET SESSION CHARACTERISTICS AS TRANSACTION READ ONLY")
    conn.commit()
    return conn


def find_schema(conn, schema: str | None = None) -> str:
    """Hindsight may put its tables in a schema other than public; find the one with memory_units."""
    rows = conn.execute(
        "SELECT table_schema FROM information_schema.tables WHERE table_name = 'memory_units' ORDER BY table_schema"
    ).fetchall()
    if not rows:
        raise SystemExit("No memory_units table found: is this a Hindsight database?")
    schemas = [r[0] for r in rows]
    if schema:
        if schema not in schemas:
            raise SystemExit(f"No memory_units in schema {schema!r}; found: {', '.join(schemas)}")
        return schema
    if len(schemas) > 1:
        print(f"Several schemas hold memory_units ({', '.join(schemas)}); using the first. Pick one with --schema.")
    return "public" if "public" in schemas else schemas[0]


def _columns(conn, schema: str, table: str) -> set[str]:
    rows = conn.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_schema = %s AND table_name = %s",
        (schema, table),
    ).fetchall()
    return {r[0] for r in rows}


def list_banks(dsn: str, schema: str | None = None) -> list[tuple[str, int]]:
    """Bank ids and memory counts only. Never contents."""
    with _connect(dsn) as conn:
        schema = find_schema(conn, schema)
        rows = conn.execute(
            f'SELECT bank_id, count(*) FROM "{schema}".memory_units GROUP BY bank_id ORDER BY count(*) DESC'
        ).fetchall()
    return [(r[0], int(r[1])) for r in rows]


def parse_vector(value) -> list[float]:
    """pgvector text looks like '[0.1,0.2]'; a float array looks like '{0.1,0.2}'."""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [float(x) for x in value]
    s = str(value).strip().strip("[]{}")
    return [float(x) for x in s.split(",")] if s else []


def export_bank(dsn: str, bank_id: str, out_dir: Path, schema: str | None = None) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    with _connect(dsn) as conn:
        schema = find_schema(conn, schema)
        cols = _columns(conn, schema, "memory_units")
        date_col = next((c for c in ("occurred_start", "event_date", "mentioned_at", "created_at") if c in cols), None)
        date_expr = f"COALESCE({', '.join(c for c in ('occurred_start', 'event_date', 'mentioned_at', 'created_at') if c in cols)})" if date_col else "NULL"
        fact_expr = "fact_type" if "fact_type" in cols else "'world'"
        doc_expr = "document_id" if "document_id" in cols else "NULL"
        if "embedding" not in cols:
            raise SystemExit("memory_units has no embedding column")

        ids: list[str] = []
        vectors: list[list[float]] = []
        with open(out_dir / "memories.jsonl", "w", encoding="utf-8") as f:
            cur = conn.execute(
                f'SELECT id::text, text, {fact_expr}, {date_expr}, {doc_expr}, embedding::text '
                f'FROM "{schema}".memory_units WHERE bank_id = %s AND embedding IS NOT NULL ORDER BY id',
                (bank_id,),
            )
            for mid, text, fact_type, date, doc_id, emb in cur:
                ids.append(mid)
                vectors.append(parse_vector(emb))
                f.write(json.dumps({
                    "id": mid,
                    "text": text,
                    "fact_type": fact_type,
                    "date": date.isoformat() if date else None,
                    "document_id": doc_id,
                }, ensure_ascii=False) + "\n")
        if not ids:
            raise SystemExit(f"Bank {bank_id!r} has no memories with embeddings")
        np.save(out_dir / "embeddings.npy", np.asarray(vectors, dtype=np.float32))

        n_entities = n_links = 0
        ent_cols = _columns(conn, schema, "entities")
        if ent_cols:
            mention = "mention_count" if "mention_count" in ent_cols else "1"
            with open(out_dir / "entities.jsonl", "w", encoding="utf-8") as f:
                for eid, name, mentions in conn.execute(
                    f'SELECT id::text, canonical_name, {mention} FROM "{schema}".entities WHERE bank_id = %s',
                    (bank_id,),
                ):
                    n_entities += 1
                    f.write(json.dumps({"id": eid, "name": name, "mentions": int(mentions or 0)}, ensure_ascii=False) + "\n")
            with open(out_dir / "unit_entities.jsonl", "w", encoding="utf-8") as f:
                for uid, eid in conn.execute(
                    f'SELECT ue.unit_id::text, ue.entity_id::text FROM "{schema}".unit_entities ue '
                    f'JOIN "{schema}".memory_units mu ON mu.id = ue.unit_id WHERE mu.bank_id = %s',
                    (bank_id,),
                ):
                    n_links += 1
                    f.write(json.dumps({"unit_id": uid, "entity_id": eid}) + "\n")

    manifest = {
        "bank_id": bank_id,
        "schema": schema,
        "memories": len(ids),
        "dimensions": len(vectors[0]),
        "entities": n_entities,
        "entity_mentions": n_links,
        "exported_at": datetime.now(timezone.utc).isoformat(),
    }
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest
