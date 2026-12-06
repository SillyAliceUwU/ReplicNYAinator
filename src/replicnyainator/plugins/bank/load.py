"""Load Alice's own chat messages from the chat store into a Hindsight bank.

One Hindsight document per chat per day, holding only Alice's own messages (D-44:
other people's words stay out of her memory). Each document has a stable id
(``chat:<conv_id>:<day>``), so a re-run sends only days that are new or changed; a
changed day replaces the old document in Hindsight (its upsert rule). The clone's
words are never loaded (D-43, D-47): only rows whose speaker is ``alice`` are read.

Everything prints counts only. Message text goes to Hindsight and nowhere else.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

ONE_TO_ONE = {"direct", "bot", "saved"}  # chat kinds with a single other side

STATE_SCHEMA = """
CREATE TABLE IF NOT EXISTS loaded (
    bank TEXT NOT NULL, doc_id TEXT NOT NULL, hash TEXT NOT NULL,
    messages INTEGER NOT NULL, loaded_unix INTEGER NOT NULL,
    PRIMARY KEY (bank, doc_id)
);
"""


@dataclass
class Doc:
    doc_id: str
    day: str
    platform: str
    conv_kind: str
    talking_to: str | None
    first_ts: int
    lines: list[str] = field(default_factory=list)

    @property
    def content(self) -> str:
        return "\n".join(self.lines)

    @property
    def hash(self) -> str:
        return hashlib.sha256(self.content.encode()).hexdigest()[:16]

    def item(self, layer: str) -> dict:
        who = ("herself (saved notes)" if self.talking_to == "alice"
               else self.talking_to or f"a {self.conv_kind} chat")
        tags = [f"layer:{layer}", "source:chat", f"platform:{self.platform}", f"chat:{self.conv_kind}"]
        if self.talking_to:
            tags.append(f"talking_to:{self.talking_to}")
        return {
            "content": self.content,
            "timestamp": datetime.fromtimestamp(self.first_ts, timezone.utc).isoformat(),
            "context": f"Alice's own {self.platform} messages to {who} on {self.day}",
            "document_id": self.doc_id,
            "tags": tags,
            "metadata": {"platform": self.platform, "conv_kind": self.conv_kind,
                         "talking_to": self.talking_to or "", "day": self.day,
                         "messages": str(len(self.lines))},
        }


def collect_docs(chats_db: Path) -> list[Doc]:
    """Alice's own, non-forwarded messages grouped per chat per local day."""
    db = sqlite3.connect(f"file:{Path(chats_db)}?mode=ro", uri=True)
    try:
        rows = db.execute(
            "SELECT conv_id, platform, conv_kind, ts_unix, local_time, talking_to, text "
            "FROM messages_v WHERE speaker = 'alice' AND forwarded = 0 AND text <> '' "
            "ORDER BY conv_id, ts_unix, msg_id").fetchall()
    finally:
        db.close()
    docs: dict[str, Doc] = {}
    for conv, platform, kind, ts, local, to, text in rows:
        stamp = local or datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M")
        day, hhmm = stamp[:10], stamp[11:16]
        did = f"chat:{conv}:{day}"
        d = docs.get(did)
        if d is None:
            # a one-to-one chat's addressee is fixed; in groups it changes, so it goes per line
            d = docs[did] = Doc(did, day, platform, kind, to if kind in ONE_TO_ONE else None, ts)
        target = f" to {to}" if to and kind not in ONE_TO_ONE else ""
        d.lines.append(f"[{hhmm}]{target} {text}")
    return list(docs.values())


class Hindsight:
    """The few Hindsight HTTP calls the loader needs (stdlib only)."""

    def __init__(self, url: str, api_key: str | None = None, timeout: float = 120):
        self.url, self.key, self.timeout = url.rstrip("/"), api_key, timeout

    def _call(self, method: str, path: str, body: dict | None = None) -> dict:
        req = urllib.request.Request(self.url + path, method=method,
                                     data=None if body is None else json.dumps(body).encode())
        req.add_header("Content-Type", "application/json")
        if self.key:
            req.add_header("Authorization", f"Bearer {self.key}")
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            raw = r.read()
        return json.loads(raw) if raw else {}

    def banks(self) -> list[str]:
        return [b["bank_id"] for b in self._call("GET", "/v1/default/banks").get("banks", [])]

    def create_bank(self, bank: str) -> None:
        self._call("PUT", f"/v1/default/banks/{bank}", {"name": bank})

    def retain(self, bank: str, items: list[dict], wait: bool) -> dict:
        return self._call("POST", f"/v1/default/banks/{bank}/memories", {"items": items, "async": not wait})


def load(chats_db: Path, state_db: Path, client: Hindsight | None, bank: str, layer: str = "alice",
         batch: int = 20, wait: bool = False, dry_run: bool = False, create: bool = True) -> dict:
    docs = collect_docs(chats_db)
    state_db = Path(state_db)
    state_db.parent.mkdir(parents=True, exist_ok=True)
    st = sqlite3.connect(state_db)
    st.executescript(STATE_SCHEMA)
    seen = dict(st.execute("SELECT doc_id, hash FROM loaded WHERE bank = ?", (bank,)).fetchall())
    new = [d for d in docs if d.doc_id not in seen]
    changed = [d for d in docs if d.doc_id in seen and seen[d.doc_id] != d.hash]
    todo = new + changed
    counts = {"bank": bank, "days_in_store": len(docs), "messages_in_store": sum(len(d.lines) for d in docs),
              "new_days": len(new), "changed_days": len(changed), "unchanged_days": len(docs) - len(todo),
              "sent_days": 0, "sent_messages": 0, "errors": 0, "dry_run": dry_run}
    if dry_run or not todo:
        st.close()
        return counts
    assert client is not None
    try:
        if create and bank not in client.banks():
            client.create_bank(bank)
            counts["created_bank"] = True
    except (urllib.error.URLError, OSError) as e:
        st.close()
        counts["errors"] += 1
        counts["error"] = f"cannot reach Hindsight at {client.url}: {type(e).__name__}"
        return counts
    for i in range(0, len(todo), batch):
        chunk = todo[i:i + batch]
        try:
            client.retain(bank, [d.item(layer) for d in chunk], wait)
        except urllib.error.HTTPError as e:
            counts["errors"] += 1
            counts.setdefault("http_errors", {}).setdefault(str(e.code), 0)
            counts["http_errors"][str(e.code)] += 1
            continue
        except (urllib.error.URLError, OSError) as e:
            counts["errors"] += 1
            counts["error"] = f"lost Hindsight at {client.url}: {type(e).__name__}"
            break
        now = int(time.time())
        st.executemany("INSERT OR REPLACE INTO loaded VALUES (?, ?, ?, ?, ?)",
                       [(bank, d.doc_id, d.hash, len(d.lines), now) for d in chunk])
        st.commit()
        counts["sent_days"] += len(chunk)
        counts["sent_messages"] += sum(len(d.lines) for d in chunk)
    st.close()
    return counts


def status(state_db: Path) -> dict:
    if not Path(state_db).exists():
        return {"banks": {}}
    st = sqlite3.connect(state_db)
    rows = st.execute("SELECT bank, COUNT(*), SUM(messages), MAX(loaded_unix) FROM loaded GROUP BY bank").fetchall()
    st.close()
    return {"banks": {b: {"days": n, "messages": m,
                          "last_load": datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M")} for b, n, m, t in rows}}
