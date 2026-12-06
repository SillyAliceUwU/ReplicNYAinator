"""A small local web UI for the chat store: ``replic chats ui``.

Runs on 127.0.0.1 only, with a random per-run token on every API call and a Host
check, so no website and no other machine can talk to it. Names and chat titles
show here because this page is on Alice's own screen; nothing is sent anywhere.
"""

from __future__ import annotations

import json
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .ingest import import_telegram
from .rules import Rules
from .store import ChatStore
from .telegram import ExportError

PAGE = Path(__file__).with_name("ui.html")
MAPS_DIR = Path("maps")        # same folders the `replic mindmap` commands use,
EXPORTS_DIR = Path("exports")  # relative to where the UI was started


def mindmap_api(method: str, path: str, body: dict | None = None):
    """The Mind map tab. Kept apart from the chat store; returns ids and counts only."""
    from ..mindmap import ui_api

    if method == "GET" and path == "/api/mindmap/maps":
        return ui_api.list_maps(MAPS_DIR)
    if method == "POST" and path == "/api/mindmap/demo":
        return ui_api.demo(MAPS_DIR)
    if method == "POST" and path == "/api/mindmap/banks":
        return ui_api.banks(body.get("dsn", ""), body.get("schema"))
    if method == "POST" and path == "/api/mindmap/build":
        return ui_api.build_bank(body.get("dsn", ""), body["bank_id"], body.get("schema"),
                                 body.get("name", ""), MAPS_DIR, EXPORTS_DIR)
    raise KeyError(path)


def _rows(store: ChatStore, sql: str, *args) -> list[dict]:
    cur = store.db.execute(sql, args)
    cols = [d[0] for d in cur.description]
    return [dict(zip(cols, r)) for r in cur.fetchall()]


def api_get(store: ChatStore, path: str):
    if path == "/api/stats":
        return store.stats()
    if path == "/api/chats":
        return _rows(store,
            "SELECT c.conv_id, c.kind, c.title, COUNT(m.msg_id) AS messages,"
            " COALESCE(SUM(m.speaker_uid='self' AND m.forwarded=0), 0) AS yours,"
            " MIN(m.ts_unix) AS first_unix, MAX(m.ts_unix) AS last_unix,"
            " CASE WHEN c.peer_uid IN (SELECT platform_uid FROM clone_accounts) THEN 'clone'"
            " ELSE (SELECT r.final_id FROM identities i JOIN contact_resolved r ON r.contact_id=i.contact_id"
            "       WHERE i.platform_uid=c.peer_uid) END AS peer_contact"
            " FROM conversations c LEFT JOIN messages m USING(conv_id) GROUP BY c.conv_id ORDER BY yours DESC")
    if path == "/api/topics/status":
        from .topics import MODEL_KEY, cached_topics

        c = cached_topics(store)
        return {"done": bool(c), "stale": bool(c and c["stale"]), "method": (c or {}).get("method"),
                "groups": len((c or {}).get("ideas", [])), "model_url": store.get_meta(MODEL_KEY) or ""}
    if path == "/api/circle-ideas":
        from .circles import suggest

        return suggest(store)
    if path == "/api/excluded":
        return _rows(store, "SELECT conv_id, added_unix FROM excluded ORDER BY added_unix DESC")
    if path == "/api/contacts":
        rows = _rows(store,
            "SELECT r.final_id AS contact_id, GROUP_CONCAT(DISTINCT i.platform_uid) AS accounts,"
            " (SELECT COUNT(*) FROM messages m JOIN identities i2 ON i2.platform_uid=m.speaker_uid"
            "   JOIN contact_resolved r2 ON r2.contact_id=i2.contact_id WHERE r2.final_id=r.final_id) AS messages,"
            " (SELECT COUNT(*) FROM messages m JOIN identities i3 ON i3.platform_uid=m.talking_to_uid"
            "   JOIN contact_resolved r3 ON r3.contact_id=i3.contact_id"
            "   WHERE r3.final_id=r.final_id AND m.speaker_uid='self') AS yours_to_them,"
            " (SELECT GROUP_CONCAT(circle) FROM circles WHERE contact_id=r.final_id) AS circles"
            " FROM identities i JOIN contact_resolved r ON r.contact_id=i.contact_id"
            " WHERE r.final_id NOT IN ('alice', 'clone') AND i.platform_uid NOT IN (SELECT platform_uid FROM clone_accounts) GROUP BY r.final_id ORDER BY messages DESC")
        for row in rows:
            uids = (row["accounts"] or "").split(",")
            row["names"] = [n for (n,) in store.db.execute(
                "SELECT DISTINCT name FROM identity_names WHERE platform_uid IN (%s)" % ",".join("?" * len(uids)), uids)]
            row["circles"] = (row["circles"] or "").split(",") if row["circles"] else []
        return rows
    raise KeyError(path)


def api_post(store: ChatStore, path: str, body: dict):
    if path == "/api/import":
        rules = Rules(
            min_own=int(body.get("min_own", 1)),
            skip_bots=bool(body.get("skip_bots", False)),
            keep_forward_text=bool(body.get("keep_forward_text", False)),
            group_context=int(body.get("group_context", 20)),
        )
        return import_telegram(store, Path(body["path"].strip().strip('"')), rules,
                               body.get("self_id") or None, bool(body.get("dry_run")))
    if path == "/api/exclude":
        return {"removed": store.exclude(body["conv_id"])}
    if path == "/api/unexclude":
        store.unexclude(body["conv_id"])
        return {"ok": True}
    if path == "/api/bot":
        return {"changed": store.mark_bot(body["bot"], body.get("role"))}
    if path == "/api/circle":
        (store.remove_circle if body.get("remove") else store.add_circle)(body["contact_id"], body["circle"].strip())
        return {"ok": True}
    if path == "/api/merge":
        return {"kept": store.merge(body["keep"], body["other"])}
    if path == "/api/pick-folder":
        return {"path": _pick_folder()}
    if path == "/api/topics/find":
        from .topics import MODEL_KEY, find_topics

        url = (body.get("model_url") or "").strip() or None
        if url and not url.startswith(("http://", "https://")):
            raise ValueError("The local model address starts with http://, e.g. http://127.0.0.1:8080")
        store.set_meta(MODEL_KEY, url or "")
        try:
            return find_topics(store, url)
        except ImportError as e:
            raise ValueError('Topic circles need the mindmap extras: uv pip install -e ".[mindmap]"') from e
        except OSError as e:
            raise ValueError(f"Couldn't reach the local model at {url}: {e}") from e
    if path == "/api/circle-ideas/apply":
        from .circles import apply

        return apply(store, body["circle"], body.get("accept", []), body.get("skip", []), body.get("skip_as"))
    if path == "/api/check-path":
        return check_path(body.get("path", ""))
    raise KeyError(path)


def check_path(raw: str) -> dict:
    """Is this a Telegram JSON export? Says what was found, never what is inside."""
    raw = (raw or "").strip().strip('"')
    if not raw:
        return {"ok": False, "say": ""}
    p = Path(raw)
    if not p.exists():
        return {"ok": False, "say": "That folder doesn't exist (yet?)."}
    if p.is_dir() and not (p / "result.json").is_file():
        if any(p.glob("*.html")):
            return {"ok": False, "say": "This export is HTML. Export again with format 'Machine-readable JSON'."}
        return {"ok": False, "say": "No result.json in this folder. Pick the DataExport_... folder Telegram made."}
    f = p / "result.json" if p.is_dir() else p
    if f.name != "result.json":
        return {"ok": False, "say": "Pick the export folder (the one with result.json in it)."}
    return {"ok": True, "say": f"Found result.json ({f.stat().st_size / 1e6:.1f} MB). Ready!"}


def _pick_folder() -> str | None:
    """Open the system folder dialog on this PC, if tkinter is available."""
    try:
        import tkinter
        from tkinter import filedialog
    except ImportError:
        return None
    root = tkinter.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        return filedialog.askdirectory(title="Pick the Telegram export folder") or None
    finally:
        root.destroy()


def make_handler(db: Path, token: str, port: int):
    allowed_hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    lock = threading.Lock()
    state = {"db": Path(db), "real_db": Path(db), "demo": None}

    def set_demo(on: bool) -> dict:
        """Switch to a throwaway store filled from a fake export, or back to the real one."""
        if on and state["demo"] is None:
            import tempfile

            from .synthetic import write_export

            tmp = Path(tempfile.mkdtemp(prefix="replic-demo-"))
            write_export(tmp / "fake-export")
            store = ChatStore(tmp / "chats.sqlite")
            try:
                import_telegram(store, tmp / "fake-export", Rules())
                store.mark_bot("Fake Bot", "clone")
            finally:
                store.close()
            state["demo"], state["db"] = tmp, tmp / "chats.sqlite"
        elif not on:
            state["demo"], state["db"] = None, state["real_db"]
        return mode()

    def mode() -> dict:
        return {"demo": state["demo"] is not None, "store": str(state["db"].resolve()),
                "fake_export": str(state["demo"] / "fake-export") if state["demo"] else None}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):  # keep the terminal quiet (no paths, no titles)
            pass

        def _send(self, code: int, payload, ctype="application/json"):
            data = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", f"{ctype}; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def _guard(self, need_token: bool) -> bool:
            if self.headers.get("Host") not in allowed_hosts:
                self._send(403, {"error": "bad host"})
                return False
            if need_token and not secrets.compare_digest(self.headers.get("X-Token", ""), token):
                self._send(403, {"error": "bad token"})
                return False
            return True

        def _run_plain(self, fn):
            try:
                self._send(200, fn())
            except (KeyError, ValueError) as e:
                self._send(400, {"error": str(e)})
            except Exception as e:  # noqa: BLE001
                self._send(500, {"error": f"{type(e).__name__}: {e}"})

        def _run(self, fn):
            try:
                with lock:
                    store = ChatStore(state["db"])
                    try:
                        self._send(200, fn(store))
                    finally:
                        store.close()
            except (ExportError, KeyError, ValueError) as e:
                self._send(400, {"error": str(e)})
            except Exception as e:  # noqa: BLE001
                self._send(500, {"error": f"{type(e).__name__}: {e}"})

        def do_GET(self):
            path = self.path.split("?")[0]
            if path == "/":
                if self._guard(False):
                    self._send(200, PAGE.read_text(encoding="utf-8").replace("__TOKEN__", token).encode(), "text/html")
                return
            if path.startswith("/map/"):
                # opened in a new tab, which can't send the header, so the token rides in the query
                from urllib.parse import parse_qs, urlparse
                q = parse_qs(urlparse(self.path).query)
                if self._guard(False) and secrets.compare_digest((q.get("t") or [""])[0], token):
                    from ..mindmap import ui_api
                    try:
                        self._send(200, ui_api.map_file(MAPS_DIR, path[5:]).read_bytes(), "text/html")
                    except (KeyError, ValueError):
                        self._send(404, {"error": "no such map"})
                elif self.headers.get("Host") in allowed_hosts:
                    self._send(403, {"error": "bad token"})
                return
            if self._guard(True):
                if path == "/api/mode":
                    self._run_plain(mode)
                elif path.startswith("/api/mindmap/"):
                    self._run_plain(lambda: mindmap_api("GET", path))
                else:
                    self._run(lambda s: api_get(s, path))

        def do_POST(self):
            if not self._guard(True):
                return
            n = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
            except json.JSONDecodeError:
                self._send(400, {"error": "bad json"})
                return
            if self.path == "/api/mode":
                with lock:
                    self._run_plain(lambda: set_demo(bool(body.get("demo"))))
            elif self.path.startswith("/api/mindmap/"):
                self._run_plain(lambda: mindmap_api("POST", self.path, body))
            else:
                self._run(lambda s: api_post(s, self.path, body))

    return Handler


def serve(db: Path, port: int = 8765, open_browser: bool = True) -> None:
    token = secrets.token_urlsafe(24)
    try:
        server = ThreadingHTTPServer(("127.0.0.1", port), None)
    except OSError:  # port taken (maybe the UI is already open): use any free one
        server = ThreadingHTTPServer(("127.0.0.1", 0), None)
    port = server.server_address[1]
    server.RequestHandlerClass = make_handler(Path(db), token, port)
    url = f"http://127.0.0.1:{port}/"
    print(f"chat store UI at {url}  (Ctrl+C to stop)", flush=True)
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
