"""Telegram Desktop JSON export -> Conversations.

Reads either a full account export (``result.json`` with ``chats`` and ``left_chats``)
or a single-chat export (``result.json`` that is one chat). Schema reference:
https://core.telegram.org/import-export

Only parses. What is kept is decided in ``rules.py``.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from datetime import datetime, timezone
from pathlib import Path

from .model import BOT, CHANNEL, DIRECT, GROUP, OTHER, SAVED, SELF, Conversation, Message

PLATFORM = "telegram"

KINDS = {
    "personal_chat": DIRECT,
    "bot_chat": BOT,
    "saved_messages": SAVED,
    "private_group": GROUP,
    "private_supergroup": GROUP,
    "public_supergroup": GROUP,
    "private_channel": CHANNEL,
    "public_channel": CHANNEL,
    "replies": OTHER,
}

MEDIA_KINDS = {
    "sticker": "sticker",
    "video_message": "video_note",
    "voice_message": "voice",
    "animation": "gif",
    "video_file": "video",
    "audio_file": "audio",
}


class ExportError(Exception):
    pass


def find_result_json(path: Path) -> Path:
    path = Path(path)
    if path.is_dir():
        path = path / "result.json"
    if not path.is_file():
        raise ExportError(f"no result.json at {path}; export with format 'Machine-readable JSON'")
    return path


def load(path: Path) -> dict:
    with open(find_result_json(path), encoding="utf-8") as f:
        return json.load(f)


def self_id_of(data: dict) -> str | None:
    info = data.get("personal_information") or {}
    uid = info.get("user_id")
    return str(uid) if uid is not None else None


def flatten_text(text) -> str:
    if isinstance(text, str):
        return text
    parts = []
    for p in text or []:
        parts.append(p if isinstance(p, str) else str(p.get("text", "")))
    return "".join(parts)


def _ts(m: dict) -> tuple[int, str]:
    local = m.get("date") or ""
    if m.get("date_unixtime"):
        return int(m["date_unixtime"]), local
    # Older exports have no unixtime: treat the wall-clock time as UTC and say so in stats.
    dt = datetime.fromisoformat(local).replace(tzinfo=timezone.utc)
    return int(dt.timestamp()), local


def _media(m: dict) -> tuple[str | None, str | None]:
    if "photo" in m:
        return "photo", m.get("photo")
    if m.get("media_type"):
        return MEDIA_KINDS.get(m["media_type"], m["media_type"]), m.get("file")
    if "file" in m:
        return "file", m.get("file")
    for key in ("poll", "location_information", "contact_vcard"):
        if key in m:
            return key.split("_")[0], None
    return None, None


def parse_message(m: dict, self_uid: str) -> Message | None:
    if m.get("type") != "message":
        return None  # service events (joins, pins, calls) are not messages
    ts, local = _ts(m)
    from_id = m.get("from_id")
    if from_id == self_uid:
        sender = SELF
    else:
        sender = from_id
    media_kind, media_path = _media(m)
    text = flatten_text(m.get("text", ""))
    if not text and m.get("sticker_emoji"):
        text = m["sticker_emoji"]
    edited = m.get("edited_unixtime")
    return Message(
        msg_id=str(m["id"]),
        ts_unix=ts,
        local_time=local,
        sender_uid=sender,
        sender_name=m.get("from"),
        text=text,
        reply_to=str(m["reply_to_message_id"]) if m.get("reply_to_message_id") is not None else None,
        forwarded="forwarded_from" in m,
        edited_unix=int(edited) if edited else None,
        media_kind=media_kind,
        media_path=media_path if isinstance(media_path, str) else None,
        sender_is_channel=bool(from_id and str(from_id).startswith("channel")),
    )


def parse_chat(chat: dict, self_id: str) -> Conversation:
    ptype = chat.get("type", "")
    kind = KINDS.get(ptype, OTHER)
    chat_id = str(chat.get("id"))
    self_uid = f"user{self_id}"
    conv = Conversation(
        platform=PLATFORM,
        chat_id=chat_id,
        kind=kind,
        platform_type=ptype,
        title=chat.get("name"),
        peer_uid=f"user{chat_id}" if kind in (DIRECT, BOT) else None,
    )
    if kind == CHANNEL:
        return conv  # never even parse channel messages
    for m in chat.get("messages", []):
        msg = parse_message(m, self_uid)
        if msg is not None:
            conv.messages.append(msg)
    return conv


def iter_conversations(data: dict, self_id: str) -> Iterator[Conversation]:
    if "chats" in data or "left_chats" in data:
        for section in ("chats", "left_chats"):
            for chat in (data.get(section) or {}).get("list", []):
                yield parse_chat(chat, self_id)
    elif "messages" in data:
        yield parse_chat(data, self_id)
    else:
        raise ExportError("result.json holds no chats; tick chats in the export dialog")
