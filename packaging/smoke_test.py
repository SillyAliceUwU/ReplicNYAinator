"""End-to-end check of the built ReplicNYAinator.exe, run by the Windows workflow.

Starts the .exe in an empty folder, reads the page, imports a synthetic Telegram
export through the UI's own API, switches demo mode on and off, builds the demo
mind map, and checks the store landed next to the .exe. Fake data only.
"""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from replicnyainator.plugins.chats.synthetic import write_export

PORT = 8790


def call(path, body=None, token=""):
    req = urllib.request.Request(
        f"http://127.0.0.1:{PORT}{path}",
        data=None if body is None else json.dumps(body).encode(),
        headers={"X-Token": token, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def main(exe: str) -> int:
    home = Path(tempfile.mkdtemp(prefix="replic-smoke-"))
    shutil.copy(exe, home)
    write_export(home / "fake-export")
    proc = subprocess.Popen([str(home / Path(exe).name), "--no-browser", "--port", str(PORT)], cwd=tempfile.gettempdir())
    try:
        for _ in range(90):
            try:
                page = call("/").decode()
                break
            except OSError:
                time.sleep(1)
        else:
            raise SystemExit("the .exe never started serving")
        token = re.search(r'const TOKEN = "([^"]+)"', page).group(1)
        res = json.loads(call("/api/import", {"path": str(home / "fake-export")}, token))
        assert res["counts"]["messages_new"] > 0, res
        stats = json.loads(call("/api/stats", token=token))
        assert stats["messages_total"] == res["counts"]["messages_new"], stats
        assert (home / "data" / "chats.sqlite").is_file(), "store not next to the .exe"
        assert json.loads(call("/api/check-path", {"path": str(home / "fake-export")}, token))["ok"]
        assert json.loads(call("/api/circle-ideas", token=token)), "no circle ideas"
        assert json.loads(call("/api/topics/find", {}, token))["groups"] >= 1, "no topic circles"
        assert json.loads(call("/api/mode", {"demo": True}, token))["demo"]
        assert json.loads(call("/api/stats", token=token))["messages_by_clone"] > 0
        assert not json.loads(call("/api/mode", {"demo": False}, token))["demo"]
        mm = json.loads(call("/api/mindmap/demo", {}, token))
        assert mm["stats"]["memories"] > 0, mm
        print("smoke test ok:", res["counts"]["messages_new"], "messages imported,", mm["stats"]["areas"], "map areas")
        return 0
    finally:
        proc.kill()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
