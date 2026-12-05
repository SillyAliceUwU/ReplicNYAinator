"""What gets kept. Shared by every platform importer.

Alice's rule (2026-12-05): channels are ignored at all costs, and so is anything she
never wrote in. Concretely:

1. A channel is never imported. There is no flag to turn this off.
2. A post made in the name of a channel (a linked channel's post shown inside a
   group, an anonymous admin) is dropped wherever it appears.
3. A conversation where Alice has fewer than ``min_own`` messages of her own is not
   imported at all. Forwards and service events don't count as writing.
4. Bot chats she wrote in are kept (``skip_bots`` drops them). A bot's messages are
   never hers: the bot is its own speaker, and a bot marked as one of her clones
   speaks as ``clone``, so her replies to the clone become training data while the
   clone's own words never become her memories.
5. Forwarded messages keep only the fact that something was forwarded: their text
   (often a channel post) is dropped unless ``keep_forward_text`` is set.
6. In groups, other people's messages are kept only as context around Alice:
   the ``group_context`` messages before each of hers, and replies to her.
   ``group_context=0`` keeps the whole group.
"""

from __future__ import annotations

from dataclasses import dataclass

from .model import BOT, CHANNEL, DIRECT, GROUP, OTHER, SAVED, SELF, Conversation, Message


@dataclass
class Rules:
    min_own: int = 1
    skip_bots: bool = False
    keep_forward_text: bool = False
    group_context: int = 20


def is_own(m: Message) -> bool:
    return m.sender_uid == SELF and not m.forwarded and not m.sender_is_channel


def skip_reason(conv: Conversation, rules: Rules, excluded: set[str]) -> str | None:
    """Why a whole conversation is skipped, or None if it is kept."""
    if conv.kind == CHANNEL:
        return "channel"
    if conv.conv_id in excluded:
        return "excluded_by_you"
    if conv.kind == OTHER:
        return "other_type"
    if conv.kind == BOT and rules.skip_bots:
        return "bot"
    own = sum(1 for m in conv.messages if is_own(m))
    if own < rules.min_own:
        return "never_wrote"
    return None


def keep_messages(conv: Conversation, rules: Rules) -> tuple[list[Message], dict[str, int]]:
    """Filter the messages of a kept conversation. Returns kept messages and drop counts."""
    dropped = {"channel_post": 0, "outside_group_context": 0}
    msgs = []
    for m in conv.messages:
        if m.sender_is_channel:
            dropped["channel_post"] += 1
            continue
        msgs.append(m)

    if conv.kind == GROUP and rules.group_context > 0:
        own_ids = {m.msg_id for m in msgs if is_own(m)}
        replied_by_her = {m.reply_to for m in msgs if is_own(m) and m.reply_to}
        keep = [False] * len(msgs)
        for i, m in enumerate(msgs):
            if m.msg_id in own_ids:
                for j in range(max(0, i - rules.group_context), i + 1):
                    keep[j] = True
            if (m.reply_to and m.reply_to in own_ids) or m.msg_id in replied_by_her:
                keep[i] = True
        kept = [m for m, k in zip(msgs, keep) if k]
        dropped["outside_group_context"] = len(msgs) - len(kept)
        msgs = kept

    if not rules.keep_forward_text:
        for m in msgs:
            if m.forwarded:
                m.text = ""
    return msgs, dropped


def talking_to(conv: Conversation, m: Message, by_id: dict[str, Message]) -> str | None:
    """Who a message is addressed to, as a speaker uid (SELF or a platform uid)."""
    if conv.kind == SAVED:
        return SELF
    if conv.kind in (DIRECT, BOT):
        return conv.peer_uid if m.sender_uid == SELF else SELF
    target = by_id.get(m.reply_to) if m.reply_to else None
    if target is not None and target.sender_uid != m.sender_uid:
        return target.sender_uid
    return None
