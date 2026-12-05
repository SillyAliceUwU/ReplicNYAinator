"""Run one import: parse, apply the rules, write to the store, return counts only."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from . import telegram
from .model import SELF
from .rules import Rules, keep_messages, skip_reason, talking_to
from .store import ChatStore


def import_telegram(
    store: ChatStore, path: Path, rules: Rules, self_id: str | None = None, dry_run: bool = False
) -> dict:
    data = telegram.load(path)
    found = telegram.self_id_of(data)
    known = store.get_meta("telegram_self_id")
    self_id = self_id or found or known
    if not self_id:
        raise telegram.ExportError(
            "can't tell which account is you: this looks like a single-chat export. "
            "Import a full export once, or pass --self-id with your Telegram user id."
        )
    if known and found and known != found:
        raise telegram.ExportError("this export is from a different Telegram account than earlier imports")

    c = Counter()
    skipped = Counter()
    dropped = Counter()
    import_id = None if dry_run else store.begin_import(telegram.PLATFORM, Path(path).name)
    excluded = store.excluded()

    for conv in telegram.iter_conversations(data, self_id):
        c["chats_seen"] += 1
        reason = skip_reason(conv, rules, excluded)
        if reason:
            skipped[reason] += 1
            continue
        by_id = {m.msg_id: m for m in conv.messages}
        kept, drops = keep_messages(conv, rules)
        dropped.update(drops)
        rows = [(m, talking_to(conv, m, by_id)) for m in kept]
        c[f"chats_kept_{conv.kind}"] += 1
        c["messages_kept"] += len(kept)
        c["messages_kept_alice"] += sum(1 for m in kept if m.sender_uid == SELF and not m.forwarded)
        c["forwards_text_dropped"] += sum(1 for m in kept if m.forwarded and not rules.keep_forward_text)
        if not dry_run:
            res = store.write_conversation(conv, rows, import_id)
            c["messages_new"] += res["new"]
            c["messages_updated"] += res["updated"]
            c["messages_already_had"] += res["unchanged"]
            c["contacts_new"] += res["new_contacts"]

    if not dry_run:
        if not known:
            store.set_meta("telegram_self_id", self_id)
        result = {"counts": dict(c), "skipped_chats": dict(skipped), "dropped_messages": dict(dropped)}
        store.finish_import(import_id, json.dumps(result))
    return {"counts": dict(c), "skipped_chats": dict(skipped), "dropped_messages": dict(dropped)}
