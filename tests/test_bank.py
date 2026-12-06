"""Bank loader tests: synthetic chat export, fake Hindsight server. No real data."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from replicnyainator.plugin import discover_plugins
from replicnyainator.plugins.bank.load import Hindsight, collect_docs, load, status
from replicnyainator.plugins.chats.ingest import import_telegram
from replicnyainator.plugins.chats.rules import Rules
from replicnyainator.plugins.chats.store import ChatStore
from replicnyainator.plugins.chats.synthetic import extend_export, make_export, write_export


class FakeHindsight:
    def __init__(self, fail_codes=()):
        self.banks, self.docs, self.requests, self.fail = {}, {}, [], list(fail_codes)
        fake = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _reply(self, code, obj):
                body = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _body(self):
                n = int(self.headers.get("Content-Length") or 0)
                return json.loads(self.rfile.read(n) or b"{}")

            def do_GET(self):
                fake.requests.append(("GET", self.path))
                self._reply(200, {"banks": [{"bank_id": b} for b in fake.banks]})

            def do_PUT(self):
                fake.requests.append(("PUT", self.path))
                fake.banks[self.path.rsplit("/", 1)[1]] = self._body()
                self._reply(200, {})

            def do_POST(self):
                body = self._body()
                fake.requests.append(("POST", self.path, body))
                if fake.fail:
                    return self._reply(fake.fail.pop(0), {"detail": "nope"})
                bank = self.path.split("/")[4]
                for it in body["items"]:
                    fake.docs[(bank, it["document_id"])] = it  # upsert by document id
                self._reply(200, {"success": True, "items_count": len(body["items"])})

        self.server = HTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def close(self):
        self.server.shutdown()


@pytest.fixture
def chats(tmp_path):
    write_export(tmp_path / "export", make_export())
    s = ChatStore(tmp_path / "chats.sqlite")
    import_telegram(s, tmp_path / "export", Rules())
    s.close()
    return tmp_path / "chats.sqlite"


@pytest.fixture
def hs():
    f = FakeHindsight()
    yield f
    f.close()


def test_plugin_is_discovered():
    assert "bank" in [p.name for p in discover_plugins()]


def test_only_her_own_messages_go_in(chats):
    import sqlite3
    db = sqlite3.connect(chats)
    own = db.execute("SELECT COUNT(*) FROM messages_v WHERE speaker='alice' AND forwarded=0 AND text<>''").fetchone()[0]
    others = db.execute("SELECT COUNT(*) FROM messages_v WHERE speaker<>'alice'").fetchone()[0]
    db.close()
    docs = collect_docs(chats)
    assert others > 0 and own > 0
    assert sum(len(d.lines) for d in docs) == own


def test_clone_words_never_load(chats, tmp_path, hs):
    s = ChatStore(chats)
    bots = s.db.execute("SELECT peer_uid FROM conversations WHERE kind='bot'").fetchall()
    assert bots, "synthetic export should have a bot chat"
    for (uid,) in bots:
        s.db.execute("INSERT OR IGNORE INTO clone_accounts VALUES (?)", (uid,))
    s.db.commit()
    s.close()
    r = load(chats, tmp_path / "bank.sqlite", Hindsight(hs.url), "alice")
    import sqlite3
    db = sqlite3.connect(chats)
    n_clone = db.execute("SELECT COUNT(*) FROM messages_v WHERE speaker='clone'").fetchone()[0]
    n_alice = db.execute("SELECT COUNT(*) FROM messages_v WHERE speaker='alice' AND forwarded=0 AND text<>''").fetchone()[0]
    db.close()
    assert n_clone > 0
    sent_lines = sum(len(it["content"].splitlines()) for it in hs.docs.values())
    assert sent_lines == r["sent_messages"] == n_alice  # her lines only; the clone's are left out
    assert any("talking_to:clone" in it["tags"] for it in hs.docs.values())


def test_load_then_rerun_sends_nothing(chats, tmp_path, hs):
    st = tmp_path / "bank.sqlite"
    r1 = load(chats, st, Hindsight(hs.url), "alice")
    assert r1["errors"] == 0 and r1["sent_days"] == r1["days_in_store"] > 0
    assert r1.get("created_bank") and "alice" in hs.banks
    assert len(hs.docs) == r1["days_in_store"]
    n_req = len(hs.requests)
    r2 = load(chats, st, Hindsight(hs.url), "alice")
    assert r2["sent_days"] == 0 and r2["unchanged_days"] == r1["days_in_store"]
    assert len(hs.requests) == n_req  # nothing at all was sent
    assert status(st)["banks"]["alice"]["days"] == r1["days_in_store"]


def test_new_messages_send_only_new_or_changed_days(chats, tmp_path, hs):
    st = tmp_path / "bank.sqlite"
    load(chats, st, Hindsight(hs.url), "alice")
    write_export(tmp_path / "export2", extend_export(make_export()))
    s = ChatStore(chats)
    import_telegram(s, tmp_path / "export2", Rules())
    s.close()
    r = load(chats, st, Hindsight(hs.url), "alice")
    assert 0 < r["sent_days"] == r["new_days"] + r["changed_days"] < r["days_in_store"]


def test_items_carry_layer_time_and_contact_ids(chats, tmp_path, hs):
    load(chats, tmp_path / "bank.sqlite", Hindsight(hs.url), "alice")
    items = list(hs.docs.values())
    assert all("layer:alice" in it["tags"] for it in items)
    assert all(it["timestamp"].endswith("+00:00") for it in items)
    private = [it for it in items if "chat:direct" in it["tags"]]
    assert private and all(any(t.startswith("talking_to:PERSON_") for t in it["tags"]) for it in private)


def test_dry_run_sends_nothing(chats, tmp_path, hs):
    r = load(chats, tmp_path / "bank.sqlite", None, "alice", dry_run=True)
    assert r["new_days"] > 0 and r["sent_days"] == 0 and hs.requests == []


def test_http_error_is_counted_and_day_retried_next_time(chats, tmp_path):
    f = FakeHindsight(fail_codes=[500])
    try:
        st = tmp_path / "bank.sqlite"
        r1 = load(chats, st, Hindsight(f.url), "alice", batch=1000)
        assert r1["errors"] == 1 and r1["http_errors"] == {"500": 1} and r1["sent_days"] == 0
        r2 = load(chats, st, Hindsight(f.url), "alice", batch=1000)
        assert r2["errors"] == 0 and r2["sent_days"] == r1["days_in_store"]
    finally:
        f.close()


def test_unreachable_hindsight_is_a_clear_error(chats, tmp_path):
    r = load(chats, tmp_path / "bank.sqlite", Hindsight("http://127.0.0.1:9", timeout=2), "alice")
    assert r["errors"] == 1 and "cannot reach Hindsight" in r["error"]
