"""Circle suggestions: proposals Alice approves instead of typing circles one by one.

Everything is computed locally from the store, with no model involved:

- **Closeness** from direct chats: how much she writes to someone, on how many
  different days, and whether they write back. Tiers: close friends, friends,
  acquaintances. People she only meets in groups are proposed as "group people".
- **Family-looking names:** display names containing family words (EN, RU, HE),
  e.g. "Mom", "мама", "אמא".
- **Shared groups:** everyone who spoke in one of her group chats, proposed as a
  circle named after that group (she can rename it before approving).

A person already in a circle is not proposed for it again, and anything she
skips is remembered in ``circle_skips`` so it never comes back.
"""

from __future__ import annotations

import math
import re
from collections import defaultdict

from .store import ChatStore

FAMILY_WORDS = [
    # English
    "mom", "mum", "mommy", "mother", "mama", "dad", "daddy", "father", "papa", "sister", "brother",
    "grandma", "grandpa", "granny", "grandmother", "grandfather", "aunt", "auntie", "uncle", "cousin",
    "son", "daughter", "wife", "husband", "family",
    # Russian
    "мама", "мамочка", "мамуля", "мать", "папа", "папочка", "папуля", "отец", "бабушка", "бабуля", "баба",
    "дедушка", "деда", "дед", "сестра", "сестрёнка", "сестренка", "брат", "братик", "тётя", "тетя", "дядя",
    "кузен", "кузина", "сын", "дочь", "дочка", "муж", "жена", "семья",
    # Hebrew
    "אמא", "אימא", "אבא", "סבתא", "סבא", "אחות", "אח", "דודה", "דוד", "בן דוד", "בת דודה", "משפחה",
]
_FAMILY_RE = re.compile(r"(?<!\w)(" + "|".join(re.escape(w) for w in sorted(FAMILY_WORDS, key=len, reverse=True)) + r")(?!\w)",
                        re.IGNORECASE)

# Other names offered for each proposal, so she can pick instead of typing.
VARIANTS = {
    "family": ["family", "relatives", "close family"],
    "close friends": ["close friends", "besties", "inner circle", "best friend"],
    "friends": ["friends", "online friends", "school", "work"],
    "acquaintances": ["acquaintances", "strangers", "online friends"],
    "group people": ["group people", "strangers", "online friends", "school", "work"],
    "_group": ["school", "work", "online friends", "family"],
}

SKIP_SCHEMA = "CREATE TABLE IF NOT EXISTS circle_skips (contact_id TEXT NOT NULL, circle TEXT NOT NULL, PRIMARY KEY (contact_id, circle))"


def _norm(circle: str) -> str:
    return " ".join(circle.split()).strip()


def contact_signals(store: ChatStore) -> dict[str, dict]:
    """Per contact: direct-chat volume both ways, active days, groups seen in, names."""
    db = store.db
    sig: dict[str, dict] = defaultdict(lambda: {"her": 0, "theirs": 0, "days": 0, "groups": set(), "names": set(), "direct": False})
    resolve = dict(db.execute(
        "SELECT i.platform_uid, r.final_id FROM identities i JOIN contact_resolved r ON r.contact_id=i.contact_id"
        " WHERE r.final_id NOT IN ('alice', 'clone')"
        " AND i.platform_uid NOT IN (SELECT platform_uid FROM clone_accounts)"))
    for conv_id, peer, her, theirs, days in db.execute(
        "SELECT c.conv_id, c.peer_uid, SUM(m.speaker_uid='self' AND m.forwarded=0), SUM(m.speaker_uid=c.peer_uid),"
        " COUNT(DISTINCT substr(m.local_time, 1, 10)) FROM conversations c JOIN messages m USING(conv_id)"
        " WHERE c.kind='direct' GROUP BY c.conv_id"):
        cid = resolve.get(peer)
        if not cid:
            continue
        s = sig[cid]
        s["her"] += her or 0
        s["theirs"] += theirs or 0
        s["days"] += days or 0
        s["direct"] = True
    for conv_id, uid in db.execute(
        "SELECT DISTINCT m.conv_id, m.speaker_uid FROM messages m JOIN conversations c USING(conv_id)"
        " WHERE c.kind='group' AND m.speaker_uid IS NOT NULL AND m.speaker_uid!='self'"):
        cid = resolve.get(uid)
        if cid:
            sig[cid]["groups"].add(conv_id)
    for uid, name in db.execute("SELECT platform_uid, name FROM identity_names"):
        cid = resolve.get(uid)
        if cid:
            sig[cid]["names"].add(name)
    for cid in resolve.values():
        sig[cid]  # make sure everyone appears
    return sig


def suggest(store: ChatStore) -> list[dict]:
    db = store.db
    db.execute(SKIP_SCHEMA)
    have = {(c, k) for c, k in db.execute("SELECT contact_id, circle FROM circles")}
    skipped = {(c, k) for c, k in db.execute("SELECT contact_id, circle FROM circle_skips")}
    sig = contact_signals(store)

    def member(cid: str, circle: str, why: str) -> dict | None:
        key = (cid, _norm(circle))
        if key in have or key in skipped:
            return None
        return {"contact_id": cid, "why": why, "names": sorted(sig[cid]["names"])[:3]}

    ideas: list[dict] = []

    def add(circle: str, kind: str, reason: str, members: list[dict | None]) -> None:
        members = [m for m in members if m]
        if members:
            variants = [circle] + [v for v in VARIANTS.get(circle, VARIANTS["_group"]) if v != circle]
            ideas.append({"circle": circle, "kind": kind, "reason": reason, "variants": variants, "members": members})

    # Family-looking names.
    fam = []
    for cid, s in sig.items():
        hit = next((m.group(1) for n in s["names"] for m in [_FAMILY_RE.search(n)] if m), None)
        if hit:
            fam.append(member(cid, "family", f'name contains "{hit}"'))
    add("family", "names", "Their names look like family", fam)

    # Closeness tiers from direct chats.
    direct = {cid: s for cid, s in sig.items() if s["direct"] and s["her"] > 0}
    score = {cid: math.log1p(s["her"]) * math.sqrt(s["days"]) * (1 if s["theirs"] else 0.5) for cid, s in direct.items()}
    ranked = sorted(score, key=score.get, reverse=True)
    n = len(ranked)
    close, friends, acq = [], [], []
    for i, cid in enumerate(ranked):
        s = direct[cid]
        why = f'{s["her"]} messages from you on {s["days"]} days'
        if i < max(1, round(n * 0.15)) and s["days"] >= 3:
            close.append(member(cid, "close friends", why))
        elif s["her"] >= 10 and i < max(1, round(n * 0.5)):
            friends.append(member(cid, "friends", why))
        else:
            acq.append(member(cid, "acquaintances", why))
    add("close friends", "closeness", "You write to them the most, on the most days", close)
    add("friends", "closeness", "Regular direct chats", friends)
    add("acquaintances", "closeness", "A few direct messages", acq)

    # People she only meets in groups.
    only_groups = [member(cid, "group people", f'seen in {len(s["groups"])} group(s), no direct chat')
                   for cid, s in sig.items() if not s["direct"] and s["groups"]]
    add("group people", "closeness", "You only meet them in group chats", only_groups)

    # One circle per group she writes in.
    titles = dict(db.execute("SELECT conv_id, COALESCE(title, conv_id) FROM conversations WHERE kind='group'"))
    her_in = dict(db.execute(
        "SELECT conv_id, COUNT(*) FROM messages WHERE speaker_uid='self' AND forwarded=0 GROUP BY conv_id"))
    by_group: dict[str, list[str]] = defaultdict(list)
    for cid, s in sig.items():
        for g in s["groups"]:
            by_group[g].append(cid)
    for g in sorted(by_group, key=lambda g: her_in.get(g, 0), reverse=True):
        if len(by_group[g]) < 2:
            continue
        circle = _norm(titles.get(g, g))[:40] or g
        add(circle, "group", f"Everyone who spoke in this group ({her_in.get(g, 0)} of your messages there)",
            [member(cid, circle, "spoke in this group") for cid in by_group[g]])
    # Topic circles, if they were computed (see topics.py).
    from .topics import cached_topics

    cached = cached_topics(store)
    for t in (cached or {}).get("ideas", []):
        members = [member(cid, t["circle"], "talks about this with you") for cid in t["member_ids"] if cid in sig]
        members = [m for m in members if m]
        if members:  # topic ideas go first: they say the most about people
            ideas.insert(sum(1 for i in ideas if i["kind"] == "topic"), {"circle": t["circle"], "kind": "topic", "reason": t["reason"],
                          "variants": t["variants"], "members": members})
    return ideas


def apply(store: ChatStore, circle: str, accept: list[str], skip: list[str], skip_as: str | None = None) -> dict:
    """Put ``accept`` in the circle; remember ``skip`` so they aren't proposed again."""
    store.db.execute(SKIP_SCHEMA)
    circle = _norm(circle)
    if not circle:
        raise ValueError("circle name is empty")
    for cid in accept:
        store.db.execute("INSERT OR IGNORE INTO circles VALUES (?, ?)", (store.resolve(cid), circle))
    original = _norm(skip_as or circle)
    # Renamed on approval: the original proposal is answered for these people too.
    answered = skip + (accept if original != circle else [])
    for cid in answered:
        store.db.execute("INSERT OR IGNORE INTO circle_skips VALUES (?, ?)", (store.resolve(cid), original))
    store.db.commit()
    return {"added": len(accept), "skipped": len(skip)}
