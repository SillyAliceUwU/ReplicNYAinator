"""The normalized chat store: one SQLite file every later phase reads.

Tables
- ``contacts``: one row per person, id ``PERSON_0001`` (Alice is ``alice``). Ids are
  never reused. A merge keeps the older id and records ``merged_into`` on the other,
  so an id that was ever handed out (to Hindsight, a dataset, a bank) still resolves.
- ``identities``: a platform account (``telegram:user123``) -> contact id. One person
  can have several accounts on several platforms; linking them is a merge.
- ``identity_names``: display names seen per account. Used later by redaction; never
  printed by any command unless you ask for names.
- ``clone_accounts``: bot accounts Alice marked as her clones (``mark_bot``). In
  ``messages_v`` they read as ``clone``; the bot keeps its own contact id underneath,
  so unmarking restores it.
- ``circles``: the second layer on top of contacts (family, close friends, ...).
- ``conversations``: one row per imported chat, with its kind.
- ``messages``: one row per kept message. ``UNIQUE(conv_id, msg_id)`` makes re-imports
  add only new messages (an edited message gets its new text).
- ``excluded``: chats you excluded by hand; every later import skips them.
- ``imports``: one row per import run with its counts.

The ``messages_v`` view resolves speakers and addressees to contact ids, following
merges, so readers never see platform ids.
"""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path

from .model import SELF, Conversation, Message

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS contacts (
    contact_id TEXT PRIMARY KEY,
    created_unix INTEGER NOT NULL,
    merged_into TEXT REFERENCES contacts(contact_id)
);
CREATE TABLE IF NOT EXISTS identities (
    platform_uid TEXT PRIMARY KEY,          -- "telegram:user123"
    contact_id TEXT NOT NULL REFERENCES contacts(contact_id),
    first_seen_unix INTEGER, last_seen_unix INTEGER
);
CREATE TABLE IF NOT EXISTS identity_names (
    platform_uid TEXT NOT NULL, name TEXT NOT NULL,
    PRIMARY KEY (platform_uid, name)
);
CREATE TABLE IF NOT EXISTS circles (
    contact_id TEXT NOT NULL, circle TEXT NOT NULL,
    PRIMARY KEY (contact_id, circle)
);
CREATE TABLE IF NOT EXISTS conversations (
    conv_id TEXT PRIMARY KEY, platform TEXT NOT NULL, chat_id TEXT NOT NULL,
    kind TEXT NOT NULL, platform_type TEXT, title TEXT, peer_uid TEXT
);
CREATE TABLE IF NOT EXISTS messages (
    conv_id TEXT NOT NULL REFERENCES conversations(conv_id),
    msg_id TEXT NOT NULL,
    ts_unix INTEGER NOT NULL,
    local_time TEXT,
    speaker_uid TEXT,                        -- "self" or "telegram:user123"
    talking_to_uid TEXT,
    text TEXT NOT NULL,
    reply_to TEXT,
    forwarded INTEGER NOT NULL DEFAULT 0,
    edited_unix INTEGER,
    media_kind TEXT, media_path TEXT,
    import_id INTEGER,
    PRIMARY KEY (conv_id, msg_id)
);
CREATE INDEX IF NOT EXISTS messages_ts ON messages(ts_unix);
CREATE INDEX IF NOT EXISTS messages_speaker ON messages(speaker_uid);
CREATE TABLE IF NOT EXISTS excluded (conv_id TEXT PRIMARY KEY, added_unix INTEGER);
CREATE TABLE IF NOT EXISTS imports (
    import_id INTEGER PRIMARY KEY AUTOINCREMENT,
    platform TEXT, source TEXT, started_unix INTEGER, counts TEXT
);
INSERT OR IGNORE INTO contacts(contact_id, created_unix) VALUES ('alice', 0);
INSERT OR IGNORE INTO contacts(contact_id, created_unix) VALUES ('clone', 0);
CREATE TABLE IF NOT EXISTS clone_accounts (platform_uid TEXT PRIMARY KEY);
INSERT OR IGNORE INTO identities(platform_uid, contact_id) VALUES ('self', 'alice');

-- Follow merges (a chain of any length) to the surviving contact id.
DROP VIEW IF EXISTS messages_v;
DROP VIEW IF EXISTS contact_resolved;
CREATE VIEW contact_resolved AS
WITH RECURSIVE r(contact_id, final_id) AS (
    SELECT contact_id, contact_id FROM contacts WHERE merged_into IS NULL
    UNION ALL
    SELECT c.contact_id, r.final_id FROM contacts c JOIN r ON c.merged_into = r.contact_id
)
SELECT contact_id, final_id FROM r;

CREATE VIEW messages_v AS
SELECT m.conv_id, c.platform, c.kind AS conv_kind, m.msg_id, m.ts_unix, m.local_time,
       CASE WHEN m.speaker_uid IN (SELECT platform_uid FROM clone_accounts) THEN 'clone'
            ELSE COALESCE(rs.final_id, m.speaker_uid) END AS speaker,
       CASE WHEN m.talking_to_uid IN (SELECT platform_uid FROM clone_accounts) THEN 'clone'
            ELSE COALESCE(rt.final_id, m.talking_to_uid) END AS talking_to,
       m.text, m.reply_to, m.forwarded, m.edited_unix, m.media_kind, m.media_path
FROM messages m
JOIN conversations c ON c.conv_id = m.conv_id
LEFT JOIN identities i_s ON i_s.platform_uid = m.speaker_uid
LEFT JOIN contact_resolved rs ON rs.contact_id = i_s.contact_id
LEFT JOIN identities i_t ON i_t.platform_uid = m.talking_to_uid
LEFT JOIN contact_resolved rt ON rt.contact_id = i_t.contact_id;
"""


class ChatStore:
    def __init__(self, path: Path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript(SCHEMA)
        self.db.commit()

    def close(self) -> None:
        self.db.close()

    # ---- meta -------------------------------------------------------------
    def get_meta(self, key: str) -> str | None:
        row = self.db.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return row[0] if row else None

    def set_meta(self, key: str, value: str) -> None:
        self.db.execute("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", (key, value))

    # ---- contacts ---------------------------------------------------------
    def _new_contact_id(self) -> str:
        n = int(self.get_meta("next_contact") or "1")
        self.set_meta("next_contact", str(n + 1))
        cid = f"PERSON_{n:04d}"
        self.db.execute("INSERT INTO contacts(contact_id, created_unix) VALUES (?, ?)", (cid, int(time.time())))
        return cid

    def contact_for(self, platform_uid: str, name: str | None, seen_unix: int) -> tuple[str, bool]:
        """Contact id for a platform account, creating one on first sight."""
        row = self.db.execute("SELECT contact_id FROM identities WHERE platform_uid=?", (platform_uid,)).fetchone()
        created = False
        if row:
            cid = row[0]
            self.db.execute(
                "UPDATE identities SET first_seen_unix=MIN(COALESCE(first_seen_unix, ?), ?),"
                " last_seen_unix=MAX(COALESCE(last_seen_unix, ?), ?) WHERE platform_uid=?",
                (seen_unix, seen_unix, seen_unix, seen_unix, platform_uid),
            )
        else:
            cid, created = self._new_contact_id(), True
            self.db.execute(
                "INSERT INTO identities VALUES (?, ?, ?, ?)", (platform_uid, cid, seen_unix, seen_unix)
            )
        if name:
            self.db.execute("INSERT OR IGNORE INTO identity_names VALUES (?, ?)", (platform_uid, name))
        return cid, created

    def resolve(self, contact_id: str) -> str:
        row = self.db.execute("SELECT final_id FROM contact_resolved WHERE contact_id=?", (contact_id,)).fetchone()
        if not row:
            raise KeyError(contact_id)
        return row[0]

    def merge(self, keep: str, other: str) -> str:
        """Same person under two ids (e.g. Telegram and WhatsApp): keep one, alias the other."""
        keep, other = self.resolve(keep), self.resolve(other)
        if keep == other:
            return keep
        if "clone" in (keep, other):
            raise KeyError("clone (mark clone bots with `replic chats bots clone`)")
        if other == "alice":
            keep, other = other, keep
        self.db.execute("UPDATE contacts SET merged_into=? WHERE contact_id=?", (keep, other))
        self.db.execute("UPDATE identities SET contact_id=? WHERE contact_id=?", (keep, other))
        self.db.execute("INSERT OR IGNORE INTO circles SELECT ?, circle FROM circles WHERE contact_id=?", (keep, other))
        self.db.execute("DELETE FROM circles WHERE contact_id=?", (other,))
        self.db.commit()
        return keep

    def add_circle(self, contact_id: str, circle: str) -> None:
        self.db.execute("INSERT OR IGNORE INTO circles VALUES (?, ?)", (self.resolve(contact_id), circle))
        self.db.commit()

    def remove_circle(self, contact_id: str, circle: str) -> None:
        self.db.execute("DELETE FROM circles WHERE contact_id=? AND circle=?", (self.resolve(contact_id), circle))
        self.db.commit()

    def mark_bot(self, bot: str, role: str | None) -> int:
        """Mark a bot chat's account as one of Alice's clones (role "clone") or unmark it."""
        convs = self.db.execute(
            "SELECT peer_uid FROM conversations WHERE kind='bot' AND peer_uid IS NOT NULL"
            " AND (conv_id=? OR LOWER(TRIM(title))=LOWER(TRIM(?)))", (bot, bot)
        ).fetchall()
        for (uid,) in convs:
            if role == "clone":
                self.db.execute("INSERT OR IGNORE INTO clone_accounts VALUES (?)", (uid,))
            else:
                self.db.execute("DELETE FROM clone_accounts WHERE platform_uid=?", (uid,))
        self.db.commit()
        return len(convs)

    # ---- exclusions -------------------------------------------------------
    def excluded(self) -> set[str]:
        return {r[0] for r in self.db.execute("SELECT conv_id FROM excluded")}

    def exclude(self, conv_id: str) -> int:
        """Exclude a chat for good. Deletes what was already imported from it."""
        self.db.execute("INSERT OR IGNORE INTO excluded VALUES (?, ?)", (conv_id, int(time.time())))
        n = self.db.execute("DELETE FROM messages WHERE conv_id=?", (conv_id,)).rowcount
        self.db.execute("DELETE FROM conversations WHERE conv_id=?", (conv_id,))
        self.db.commit()
        return n

    def unexclude(self, conv_id: str) -> None:
        self.db.execute("DELETE FROM excluded WHERE conv_id=?", (conv_id,))
        self.db.commit()

    # ---- writing ----------------------------------------------------------
    def begin_import(self, platform: str, source: str) -> int:
        cur = self.db.execute(
            "INSERT INTO imports(platform, source, started_unix) VALUES (?, ?, ?)",
            (platform, source, int(time.time())),
        )
        return cur.lastrowid

    def finish_import(self, import_id: int, counts_json: str) -> None:
        self.db.execute("UPDATE imports SET counts=? WHERE import_id=?", (counts_json, import_id))
        self.db.commit()

    def uid(self, platform: str, sender_uid: str | None) -> str | None:
        if sender_uid is None or sender_uid == SELF:
            return sender_uid
        return f"{platform}:{sender_uid}"

    def write_conversation(
        self, conv: Conversation, rows: list[tuple[Message, str | None]], import_id: int
    ) -> dict[str, int]:
        """Upsert one conversation. rows = (message, talking_to platform uid or SELF)."""
        counts = {"new": 0, "updated": 0, "unchanged": 0, "new_contacts": 0}
        p = conv.platform
        peer = self.uid(p, conv.peer_uid)
        self.db.execute(
            "INSERT INTO conversations VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT(conv_id) DO UPDATE SET"
            " kind=excluded.kind, platform_type=excluded.platform_type, title=excluded.title,"
            " peer_uid=COALESCE(excluded.peer_uid, conversations.peer_uid)",
            (conv.conv_id, p, conv.chat_id, conv.kind, conv.platform_type, conv.title, peer),
        )
        if peer:
            counts["new_contacts"] += self.contact_for(peer, None, conv.messages[0].ts_unix if conv.messages else 0)[1]
        for m, to in rows:
            speaker = self.uid(p, m.sender_uid)
            if speaker and speaker != SELF:
                counts["new_contacts"] += self.contact_for(speaker, m.sender_name, m.ts_unix)[1]
            old = self.db.execute(
                "SELECT edited_unix, text FROM messages WHERE conv_id=? AND msg_id=?", (conv.conv_id, m.msg_id)
            ).fetchone()
            values = (
                conv.conv_id, m.msg_id, m.ts_unix, m.local_time, speaker, self.uid(p, to), m.text,
                m.reply_to, int(m.forwarded), m.edited_unix, m.media_kind, m.media_path, import_id,
            )
            if old is None:
                self.db.execute("INSERT INTO messages VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", values)
                counts["new"] += 1
            elif (m.edited_unix or 0) > (old[0] or 0) and m.text != old[1]:
                self.db.execute(
                    "UPDATE messages SET text=?, edited_unix=? WHERE conv_id=? AND msg_id=?",
                    (m.text, m.edited_unix, conv.conv_id, m.msg_id),
                )
                counts["updated"] += 1
            else:
                counts["unchanged"] += 1
        return counts

    def commit(self) -> None:
        self.db.commit()

    # ---- reading (counts only) -------------------------------------------
    def stats(self) -> dict:
        q = lambda sql: self.db.execute(sql).fetchall()  # noqa: E731
        return {
            "conversations_by_kind": dict(q("SELECT kind, COUNT(*) FROM conversations GROUP BY kind")),
            "messages_total": q("SELECT COUNT(*) FROM messages")[0][0],
            "messages_by_alice": q("SELECT COUNT(*) FROM messages WHERE speaker_uid='self' AND forwarded=0")[0][0],
            "messages_by_clone": q("SELECT COUNT(*) FROM messages WHERE speaker_uid IN"
                                   " (SELECT platform_uid FROM clone_accounts)")[0][0],
            "alice_replies_to_clone": q("SELECT COUNT(*) FROM messages WHERE speaker_uid='self' AND talking_to_uid IN"
                                        " (SELECT platform_uid FROM clone_accounts)")[0][0],
            "messages_by_platform": dict(
                q("SELECT c.platform, COUNT(*) FROM messages m JOIN conversations c USING(conv_id) GROUP BY 1")
            ),
            "contacts": q("SELECT COUNT(*) FROM contacts WHERE merged_into IS NULL AND contact_id NOT IN ('alice', 'clone')")[0][0],
            "contacts_merged_away": q("SELECT COUNT(*) FROM contacts WHERE merged_into IS NOT NULL")[0][0],
            "contacts_in_circles": q("SELECT COUNT(DISTINCT contact_id) FROM circles")[0][0],
            "circles": dict(q("SELECT circle, COUNT(*) FROM circles GROUP BY circle")),
            "excluded_by_you": q("SELECT COUNT(*) FROM excluded")[0][0],
            "imports": q("SELECT COUNT(*) FROM imports")[0][0],
        }
