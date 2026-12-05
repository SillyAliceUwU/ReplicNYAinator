"""Platform-neutral shapes every importer produces.

An importer only parses. It turns one export into ``Conversation`` objects holding
``Message`` objects, with platform user ids as they appear in the export. The shared
rules (``rules.py``) decide what is kept, and the store (``store.py``) maps platform
user ids to stable pseudonymous contact ids.
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Conversation kinds, shared by all platforms.
DIRECT = "direct"      # one-to-one chat with a person
GROUP = "group"        # group or supergroup with several people
CHANNEL = "channel"    # broadcast channel: never imported (Alice's rule)
BOT = "bot"            # chat with a bot (skipped unless asked, keeps clone replies out)
SAVED = "saved"        # notes to self (Telegram "Saved Messages")
OTHER = "other"        # anything else the platform has (skipped)

SELF = "self"          # speaker uid used for Alice herself on every platform


@dataclass
class Message:
    msg_id: str                  # stable id inside the conversation (re-imports key on it)
    ts_unix: int                 # UTC seconds
    local_time: str              # wall-clock time as the export shows it (ISO, no zone)
    sender_uid: str | None       # platform uid ("user123"), SELF, or None if unknown
    sender_name: str | None      # display name from the export (stored, never printed)
    text: str                    # plain text, entities flattened
    reply_to: str | None = None
    forwarded: bool = False      # forwarded from somewhere else: not her own words
    edited_unix: int | None = None
    media_kind: str | None = None    # photo, sticker, voice, video, file, ...
    media_path: str | None = None    # path inside the export folder, if any
    sender_is_channel: bool = False  # a post made in the name of a channel


@dataclass
class Conversation:
    platform: str                # "telegram", later "whatsapp", "discord", ...
    chat_id: str                 # platform chat id
    kind: str                    # one of the kinds above
    platform_type: str           # the platform's own type string, for stats
    title: str | None            # stored, never printed unless asked
    peer_uid: str | None = None  # for DIRECT: the other person's uid
    messages: list[Message] = field(default_factory=list)

    @property
    def conv_id(self) -> str:
        return f"{self.platform}:{self.chat_id}"
