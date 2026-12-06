"""Chat ingest tests. Synthetic exports only: no real chat is ever read here."""

import copy
import json

import pytest

from replicnyainator.cli import main
from replicnyainator.plugin import discover_plugins
from replicnyainator.plugins.chats.ingest import import_telegram
from replicnyainator.plugins.chats.rules import Rules
from replicnyainator.plugins.chats.store import ChatStore
from replicnyainator.plugins.chats.synthetic import SELF_ID, extend_export, make_export, write_export
from replicnyainator.plugins.chats.telegram import ExportError


@pytest.fixture
def store(tmp_path):
    s = ChatStore(tmp_path / "chats.sqlite")
    yield s
    s.close()


def _import(store, tmp_path, data=None, rules=None, name="export", **kw):
    write_export(tmp_path / name, data)
    return import_telegram(store, tmp_path / name, rules or Rules(), **kw)


def q(store, sql, *a):
    return store.db.execute(sql, a).fetchall()


def test_plugin_is_discovered():
    assert "chats" in [p.name for p in discover_plugins()]


def test_channels_are_never_imported(store, tmp_path):
    res = _import(store, tmp_path)
    assert res["skipped_chats"]["channel"] == 2  # including the one she posts in
    assert q(store, "SELECT COUNT(*) FROM conversations WHERE conv_id IN ('telegram:9001','telegram:9002')")[0][0] == 0
    # A linked channel's post inside a group is dropped too.
    assert res["dropped_messages"]["channel_post"] == 1
    assert q(store, "SELECT COUNT(*) FROM messages WHERE speaker_uid LIKE 'telegram:channel%'")[0][0] == 0
    # No rule setting brings channels back.
    store2 = ChatStore(tmp_path / "b.sqlite")
    loose = Rules(min_own=0, skip_bots=False, keep_forward_text=True, group_context=0)
    res2 = import_telegram(store2, tmp_path / "export", loose)
    assert res2["skipped_chats"]["channel"] == 2
    store2.close()


def test_chats_she_never_wrote_in_are_skipped(store, tmp_path):
    res = _import(store, tmp_path)
    assert res["skipped_chats"]["never_wrote"] == 2  # public group she reads, DM with only a forward
    convs = {r[0] for r in q(store, "SELECT conv_id FROM conversations")}
    assert "telegram:5002" not in convs and "telegram:2003" not in convs
    for conv_id, own in q(store, "SELECT conv_id, SUM(speaker_uid='self' AND forwarded=0) FROM messages GROUP BY 1"):
        assert own >= 1, conv_id


def test_left_groups_saved_and_bots(store, tmp_path):
    res = _import(store, tmp_path)
    convs = {r[0]: r[1] for r in q(store, "SELECT conv_id, kind FROM conversations")}
    assert convs["telegram:5003"] == "group"           # left supergroup she wrote in
    assert convs[f"telegram:{SELF_ID}"] == "saved"
    assert convs["telegram:7777"] == "bot" and "bot" not in res["skipped_chats"]
    store2 = ChatStore(tmp_path / "b.sqlite")
    res2 = import_telegram(store2, tmp_path / "export", Rules(skip_bots=True))
    assert res2["skipped_chats"]["bot"] == 1
    store2.close()


def test_clone_bot_replies(store, tmp_path):
    _import(store, tmp_path)
    # Before marking, the bot is its own speaker, never alice.
    speakers = {r[0] for r in q(store, "SELECT speaker FROM messages_v WHERE conv_id='telegram:7777'")}
    assert "alice" in speakers and len(speakers) == 2 and "clone" not in speakers
    assert store.mark_bot("fake bot", "clone") == 1  # by name, any case
    rows = q(store, "SELECT speaker, talking_to FROM messages_v WHERE conv_id='telegram:7777'")
    assert set(rows) == {("alice", "clone"), ("clone", "alice")}
    st = store.stats()
    assert st["messages_by_clone"] == 10 and st["alice_replies_to_clone"] == 10
    # Survives a re-import, and can be undone.
    _import(store, tmp_path)
    assert store.stats()["messages_by_clone"] == 10
    bot_id_before = q(store, "SELECT contact_id FROM identities WHERE platform_uid='telegram:user7777'")
    assert store.mark_bot("telegram:7777", None) == 1
    assert store.stats()["messages_by_clone"] == 0
    # Unmarking gives the bot back its own id.
    assert q(store, "SELECT contact_id FROM identities WHERE platform_uid='telegram:user7777'") == bot_id_before
    assert "clone" not in {r[0] for r in q(store, "SELECT speaker FROM messages_v")}
    assert store.mark_bot("no such bot", "clone") == 0
    with pytest.raises(KeyError):
        store.merge("clone", "PERSON_0001")


def test_reimport_only_adds_new(store, tmp_path):
    first = _import(store, tmp_path)
    again = _import(store, tmp_path)
    assert again["counts"]["messages_new"] == 0
    assert again["counts"]["messages_already_had"] == first["counts"]["messages_new"]
    later = extend_export(make_export(), extra=5)
    res = _import(store, tmp_path, later, name="later")
    # 3 direct chats x 5 new, plus the chat she only forwarded into: now that she
    # wrote there it comes in whole (5 old messages, 1 forward, 5 new).
    assert res["counts"]["messages_new"] == 15 + 11
    assert res["counts"]["contacts_new"] == 1


def test_edits_update_text(store, tmp_path):
    data = make_export()
    _import(store, tmp_path, data)
    edited = copy.deepcopy(data)
    msg = edited["chats"]["list"][0]["messages"][0]
    msg["text"], msg["edited_unixtime"] = "new text", str(int(msg["date_unixtime"]) + 99)
    res = _import(store, tmp_path, edited, name="edited")
    assert res["counts"]["messages_updated"] == 1 and res["counts"]["messages_new"] == 0
    assert q(store, "SELECT text FROM messages WHERE conv_id='telegram:2000' AND msg_id=?", str(msg["id"])) == [("new text",)]


def test_forwards_lose_their_text(store, tmp_path):
    _import(store, tmp_path)
    rows = q(store, "SELECT text FROM messages WHERE forwarded=1")
    assert rows and all(t == "" for (t,) in rows)


def test_group_context_window(store, tmp_path):
    _import(store, tmp_path, rules=Rules(group_context=2))
    n_small = q(store, "SELECT COUNT(*) FROM messages WHERE conv_id='telegram:5001'")[0][0]
    store2 = ChatStore(tmp_path / "b.sqlite")
    import_telegram(store2, tmp_path / "export", Rules(group_context=0))
    n_all = q(store2, "SELECT COUNT(*) FROM messages WHERE conv_id='telegram:5001'")[0][0]
    store2.close()
    assert n_small < n_all
    # A reply to Alice is kept even outside the window.
    assert q(store, "SELECT talking_to_uid FROM messages WHERE conv_id='telegram:5001' AND text='replying to alice'") == [("self",)]


def test_talking_to_and_stable_contact_ids(store, tmp_path):
    _import(store, tmp_path)
    rows = q(store, "SELECT speaker, talking_to FROM messages_v WHERE conv_id='telegram:2000'")
    assert {r for r in rows} <= {("alice", "PERSON_0001"), ("PERSON_0001", "alice")}
    ids_before = dict(q(store, "SELECT platform_uid, contact_id FROM identities"))
    _import(store, tmp_path, extend_export(make_export()), name="later")
    ids_after = dict(q(store, "SELECT platform_uid, contact_id FROM identities"))
    assert all(ids_after[k] == v for k, v in ids_before.items())


def test_merge_and_circles(store, tmp_path):
    _import(store, tmp_path)
    store.add_circle("PERSON_0002", "close")
    kept = store.merge("PERSON_0001", "PERSON_0002")
    assert kept == "PERSON_0001"
    assert store.resolve("PERSON_0002") == "PERSON_0001"  # an id handed out earlier still resolves
    assert q(store, "SELECT circle FROM circles WHERE contact_id='PERSON_0001'") == [("close",)]
    speakers = {r[0] for r in q(store, "SELECT speaker FROM messages_v WHERE conv_id='telegram:2001'")}
    assert speakers == {"alice", "PERSON_0001"}
    # New contacts never reuse an id.
    store.merge("PERSON_0003", "PERSON_0001")
    assert store.resolve("PERSON_0002") == "PERSON_0003"


def test_single_chat_export_needs_self_id(store, tmp_path):
    one = make_export()["chats"]["list"][0]
    with pytest.raises(ExportError):
        _import(store, tmp_path, one)
    res = _import(store, tmp_path, one, name="one", self_id=str(SELF_ID))
    assert res["counts"]["chats_kept_direct"] == 1
    _import(store, tmp_path)  # a full export after: same account, fine
    other = make_export()
    other["personal_information"]["user_id"] = 42
    with pytest.raises(ExportError):
        _import(store, tmp_path, other, name="other")


def test_exclude_by_hand(store, tmp_path):
    _import(store, tmp_path)
    assert store.exclude("telegram:2000") > 0
    res = _import(store, tmp_path)
    assert res["skipped_chats"]["excluded_by_you"] == 1
    assert q(store, "SELECT COUNT(*) FROM messages WHERE conv_id='telegram:2000'")[0][0] == 0


def test_cli_prints_no_text_or_names(tmp_path, capsys):
    write_export(tmp_path / "export")
    db = str(tmp_path / "c.sqlite")
    assert main(["chats", "import", "telegram", str(tmp_path / "export"), "--db", db]) == 0
    assert main(["chats", "stats", "--db", db]) == 0
    assert main(["chats", "list", "--db", db]) == 0
    assert main(["chats", "contacts", "list", "--db", db]) == 0
    assert main(["chats", "dump", "--db", db, "--out", str(tmp_path / "m.jsonl")]) == 0
    out = capsys.readouterr().out
    assert "Fake Person" not in out and "Alice Test" not in out and "Fake Group" not in out
    for word in ("tea moon", "channel post", "replying to alice"):
        assert word not in out
    first = json.loads((tmp_path / "m.jsonl").read_text().splitlines()[0])
    assert {"speaker", "talking_to", "conv_kind", "text"} <= set(first)


def test_dry_run_writes_nothing(store, tmp_path):
    res = _import(store, tmp_path, dry_run=True)
    assert res["counts"]["messages_kept"] > 0
    assert q(store, "SELECT COUNT(*) FROM messages")[0][0] == 0


def test_ui_api_needs_token_and_local_host(tmp_path):
    import threading
    import urllib.request
    from http.server import ThreadingHTTPServer

    from replicnyainator.plugins.chats.ui import make_handler

    write_export(tmp_path / "export")
    server = ThreadingHTTPServer(("127.0.0.1", 0), None)
    port = server.server_address[1]
    server.RequestHandlerClass = make_handler(tmp_path / "c.sqlite", "tok", port)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port}"

    def call(path, body=None, token="tok", host=None):
        req = urllib.request.Request(base + path, data=None if body is None else json.dumps(body).encode(),
                                     headers={"X-Token": token, "Content-Type": "application/json"})
        if host:
            req.add_header("Host", host)
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    try:
        assert call("/api/stats", token="wrong")[0] == 403
        assert call("/api/stats", host="evil.example")[0] == 403
        code, res = call("/api/import", {"path": str(tmp_path / "export")})
        assert code == 200 and res["counts"]["messages_new"] > 0
        assert call("/api/bot", {"bot": "Fake Bot", "role": "clone"})[1] == {"changed": 1}
        assert call("/api/circle", {"contact_id": "PERSON_0001", "circle": "family"})[0] == 200
        people = call("/api/contacts")[1]
        assert any(p["circles"] == ["family"] for p in people)
        assert call("/api/import", {"path": str(tmp_path / "nope")})[0] == 400
        assert call("/api/topics/status")[1]["done"] is False
        assert call("/api/topics/find", {"model_url": "ftp://x"})[0] == 400
        if __import__("importlib").util.find_spec("sklearn"):
            assert call("/api/topics/find", {})[1]["groups"] >= 1
            assert call("/api/topics/status")[1]["done"] is True
        assert call("/api/check-path", {"path": str(tmp_path / "export")})[1]["ok"]
        assert not call("/api/check-path", {"path": str(tmp_path / "nope")})[1]["ok"]
        assert call("/api/mode", {"demo": True})[1]["demo"]
        assert call("/api/stats")[1]["messages_by_clone"] > 0
        assert not call("/api/mode", {"demo": False})[1]["demo"]
        with urllib.request.urlopen(base + "/") as r:
            assert b"tok" in r.read()
    finally:
        server.shutdown()


def test_circle_ideas(store, tmp_path):
    from replicnyainator.plugins.chats.circles import apply, suggest

    _import(store, tmp_path)
    ideas = {i["circle"]: i for i in suggest(store)}
    mom = q(store, "SELECT contact_id FROM identities WHERE platform_uid='telegram:user2002'")[0][0]
    assert [m["contact_id"] for m in ideas["family"]["members"]] == [mom]
    assert "relatives" in ideas["family"]["variants"]
    assert ideas["Fake Group A"]["kind"] == "group" and len(ideas["Fake Group A"]["members"]) >= 2
    assert ideas["group people"]["members"]  # people seen only in groups
    assert all(i["circle"] != "clone" for i in ideas.values())
    # Approve family under another name, skip one group member: neither comes back.
    apply(store, "relatives", [mom], [], skip_as="family")
    group = ideas["Fake Group A"]
    first, rest = group["members"][0]["contact_id"], [m["contact_id"] for m in group["members"][1:]]
    apply(store, "school", rest, [first], skip_as="Fake Group A")
    again = {i["circle"]: i for i in suggest(store)}
    assert q(store, "SELECT circle FROM circles WHERE contact_id=?", mom) == [("relatives",)]
    assert "Fake Group A" not in again
    assert "family" not in again  # approved under another name counts as answered
    # "Never suggest" for a whole idea.
    friends = [m["contact_id"] for m in again["friends"]["members"]]
    apply(store, "friends", [], friends)
    assert "friends" not in {i["circle"] for i in suggest(store)}


def _gaming_and_uni(store):
    ids = dict(q(store, "SELECT platform_uid, contact_id FROM identities"))
    gaming = {ids["telegram:user2000"], ids["telegram:user2001"], ids["telegram:user2010"]}
    uni_only = {ids[f"telegram:user{u}"] for u in range(2004, 2010) if f"telegram:user{u}" in ids}
    return gaming, uni_only


def test_topic_circles_built_in(store, tmp_path):
    pytest.importorskip("sklearn")
    from replicnyainator.plugins.chats.circles import suggest
    from replicnyainator.plugins.chats.topics import find_topics, person_documents

    _import(store, tmp_path)
    docs = person_documents(store)
    assert all(k.startswith("PERSON_") for k in docs)  # no alice, clone or bots
    res = find_topics(store)
    assert res["groups"] >= 2 and res["method"] == "built in"
    topics = [i for i in suggest(store) if i["kind"] == "topic"]
    gaming, uni_only = _gaming_and_uni(store)
    gaming_idea = next(i for i in topics if gaming & {m["contact_id"] for m in i["members"]})
    members = {m["contact_id"] for m in gaming_idea["members"]}
    assert gaming <= members and not (members & uni_only)
    assert any(w in gaming_idea["reason"] for w in ("raid", "loot", "ranked", "lobby", "steam", "speedrun"))


def test_topic_circles_with_local_model(store, tmp_path):
    pytest.importorskip("sklearn")
    import threading
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

    from replicnyainator.plugins.chats.topics import cached_topics, find_topics

    gaming_words = ("raid", "loot", "ranked", "lobby", "steam", "speedrun", "minecraft", "boss", "server", "patch")
    seen_prompts = []

    class Fake(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            if self.path == "/v1/embeddings":
                vec = lambda t: [sum(t.count(w) for w in gaming_words) + 0.1, t.count("exam") + t.count("lecture") + 0.1, 0.1]  # noqa: E731
                out = {"data": [{"embedding": vec(t)} for t in body["input"]]}
            else:
                seen_prompts.append(body["messages"][0]["content"])
                out = {"choices": [{"message": {"content": "<think>hm</think>gaming friends, raid squad, gamers"}}]}
            data = json.dumps(out).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(data)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        _import(store, tmp_path)
        res = find_topics(store, f"http://127.0.0.1:{srv.server_address[1]}")
        assert res["method"] == "local model" and res["groups"] >= 1
        ideas = cached_topics(store)["ideas"]
        assert ideas[0]["circle"] == "gaming friends" and "raid squad" in ideas[0]["variants"]
        # The naming call only ever sees keywords, never whole messages.
        assert seen_prompts and all("Fake" not in p and len(p) < 600 for p in seen_prompts)
        assert not cached_topics(store)["stale"]
        _import(store, tmp_path, extend_export(make_export()), name="later")
        assert cached_topics(store)["stale"]
    finally:
        srv.shutdown()
