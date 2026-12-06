"""A fake Telegram full export, for tests and the demo. No real chats involved.

It holds one of every case the rules care about: direct chats, groups Alice writes in,
a big group she only reads, channels (one she even posts in), a bot chat, saved
messages, a left supergroup, forwards, channel posts inside a group, edits.
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from pathlib import Path

SELF_ID = 1000
WORDS = (
    "tea moon cat code night rain bus exam game sleep idea train map song window snow "
    "lamp book river glitch pixel nya cloud tomorrow maybe really okay wait what why"
).split()


# Topic words, so fake chats have something to be "about" (for topic circles).
TOPICS = {
    "gaming": "raid boss loot minecraft server lobby speedrun steam discord patch ranked".split(),
    "home": "dinner groceries doctor grandma laundry holidays recipe garden visit soup".split(),
    "uni": "lecture exam deadline professor homework campus seminar thesis library grades".split(),
}


def _text(rng: random.Random) -> str:
    return " ".join(rng.choice(WORDS) for _ in range(rng.randint(2, 9)))


class _Chat:
    def __init__(self, rng: random.Random, start: int):
        self.rng, self.t, self.next_id, self.messages = rng, start, 1, []
        self.topic: list[str] | None = None

    def add(self, uid: int | str, name: str, text: str | list | None = None, **extra) -> dict:
        self.t += self.rng.randint(20, 4000)
        from_id = uid if isinstance(uid, str) else f"user{uid}"
        m = {
            "id": self.next_id,
            "type": "message",
            "date": datetime.fromtimestamp(self.t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
            "date_unixtime": str(self.t),
            "from": name,
            "from_id": from_id,
            "text": text if text is not None else self._topical(_text(self.rng)),
        }
        m.update(extra)
        self.messages.append(m)
        self.next_id += 1
        return m

    def _topical(self, text: str) -> str:
        if not self.topic:
            return text
        n = self.next_id
        # No rng draws here, so adding topics never shifts the rest of the fake export.
        return f"{text} {self.topic[(n * 7) % len(self.topic)]} {self.topic[(n * 3 + 1) % len(self.topic)]}"

    def service(self, actor: int, action: str) -> None:
        self.t += 60
        self.messages.append({
            "id": self.next_id, "type": "service", "date": "2020-01-01T00:00:00",
            "date_unixtime": str(self.t), "actor": "Fake", "actor_id": f"user{actor}", "action": action,
        })
        self.next_id += 1


def make_export(seed: int = 7, start: int = 1_577_836_800) -> dict:
    rng = random.Random(seed)
    me = "Alice Test"
    people = {2000 + i: f"Fake Person {i}" for i in range(12)}
    people[2002] = "Fake Mom"  # a family-looking name, for circle suggestions
    chats, left = [], []

    def chat(cid, name, ctype, msgs):
        return {"id": cid, "name": name, "type": ctype, "messages": msgs}

    # Direct chats: lots of back and forth, a reply, an edit, a photo, a forward.
    for pid in (2000, 2001, 2002):
        c = _Chat(rng, start)
        c.topic = TOPICS["home" if pid == 2002 else "gaming"]
        for _ in range(40):
            who = rng.choice([SELF_ID, pid])
            c.add(who, me if who == SELF_ID else people[pid])
        c.add(SELF_ID, me, "look", reply_to_message_id=3)
        c.add(SELF_ID, me, "fixed typo", edited="x", edited_unixtime=str(c.t + 30))
        c.add(pid, people[pid], "", photo="photos/photo_1.jpg", width=10, height=10)
        c.add(SELF_ID, me, "channel post text", forwarded_from="Some Channel")
        c.add(SELF_ID, me, [{"type": "plain", "text": "see "}, {"type": "mention", "text": "@someone"}],
              text_entities=[])
        chats.append(chat(pid, people[pid], "personal_chat", c.messages))

    # A direct chat with someone who wrote but Alice never answered.
    c = _Chat(rng, start)
    for _ in range(5):
        c.add(2003, people[2003])
    c.add(SELF_ID, me, "fwd only", forwarded_from="Other Channel")  # a forward is not writing
    chats.append(chat(2003, people[2003], "personal_chat", c.messages))

    # A group Alice writes in, with a linked channel's post inside it.
    c = _Chat(rng, start)
    c.topic = TOPICS["uni"]
    c.service(2004, "create_group")
    for i in range(120):
        who = SELF_ID if i % 15 == 0 else rng.choice(list(people)[4:10])
        c.add(who, me if who == SELF_ID else people[who])
        if i == 50:
            c.add("channel9001", "Linked Channel", "channel post in group")
    c.add(2005, people[2005], "replying to alice", reply_to_message_id=2)
    chats.append(chat(5001, "Fake Group A", "private_supergroup", c.messages))

    # A big public group she only reads.
    c = _Chat(rng, start)
    for _ in range(300):
        who = rng.choice(list(people)[4:])
        c.add(who, people[who])
    chats.append(chat(5002, "Fake Public Group", "public_supergroup", c.messages))

    # Channels: one she reads, one she owns and posts in. Both are skipped.
    for cid, ctype, posts_by_her in ((9001, "public_channel", False), (9002, "private_channel", True)):
        c = _Chat(rng, start)
        for _ in range(60):
            c.add(SELF_ID if posts_by_her else f"channel{cid}", me if posts_by_her else "Fake Channel")
        chats.append(chat(cid, f"Fake Channel {cid}", ctype, c.messages))

    # A bot chat (like the clone's own Telegram bot).
    c = _Chat(rng, start)
    for i in range(20):
        c.add(SELF_ID if i % 2 == 0 else 7777, me if i % 2 == 0 else "Fake Bot")
    chats.append(chat(7777, "Fake Bot", "bot_chat", c.messages))

    # Saved messages: her notes to herself.
    c = _Chat(rng, start)
    for _ in range(10):
        c.add(SELF_ID, me)
    chats.append(chat(SELF_ID, "", "saved_messages", c.messages))

    # A supergroup she left, where she did write.
    c = _Chat(rng, start)
    c.topic = TOPICS["gaming"]
    for i in range(30):
        who = SELF_ID if i % 10 == 0 else 2010
        c.add(who, me if who == SELF_ID else people[2010])
    left.append(chat(5003, "Fake Left Group", "private_supergroup", c.messages))

    return {
        "about": "synthetic export",
        "personal_information": {"user_id": SELF_ID, "first_name": "Alice", "last_name": "Test"},
        "chats": {"about": "", "list": chats},
        "left_chats": {"about": "", "list": left},
    }


def extend_export(data: dict, extra: int = 5, seed: int = 8) -> dict:
    """The same export a month later: every direct chat gets ``extra`` new messages."""
    rng = random.Random(seed)
    for chat in data["chats"]["list"]:
        if chat["type"] != "personal_chat" or not chat["messages"]:
            continue
        c = _Chat(rng, int(chat["messages"][-1]["date_unixtime"]))
        c.next_id = chat["messages"][-1]["id"] + 1
        for _ in range(extra):
            c.add(SELF_ID, "Alice Test")
        chat["messages"].extend(c.messages)
    return data


def write_export(folder: Path, data: dict | None = None) -> Path:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / "result.json"
    out.write_text(json.dumps(data or make_export(), ensure_ascii=False, indent=1), encoding="utf-8")
    return out
