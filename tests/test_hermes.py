"""Hermes setup tests: temp folders and a fake Hindsight / model server only."""

import json

from replicnyainator.cli import main
from replicnyainator.plugin import discover_plugins
from replicnyainator.plugins.hermes.setup import check, hindsight_config, write_file

from test_bank import FakeHindsight


def test_plugin_is_discovered():
    assert "hermes" in [p.name for p in discover_plugins()]


def test_config_keeps_clone_words_out_of_her_layer():
    c = hindsight_config("alice")
    assert c["bank_id"] == "alice" and c["mode"] == "local_external"
    assert c["recall_tags"] == ["layer:alice"]
    assert "layer:clone" in c["retain_tags"] and "layer:alice" not in c["retain_tags"]
    assert c["mirror_builtin_memory"] is False


def test_write_never_clobbers_without_force(tmp_path):
    p = tmp_path / "x" / "config.json"
    assert write_file(p, "a", False)["status"] == "written"
    assert write_file(p, "a", False)["status"] == "unchanged"
    assert write_file(p, "b", False)["status"] == "exists" and p.read_text() == "a"
    r = write_file(p, "b", True)
    assert r["status"] == "written" and p.read_text() == "b"
    assert (tmp_path / "x" / r["backup"].split("/")[-1]).read_text() == "a"


def test_cli_writes_config_and_persona(tmp_path, capsys):
    assert main(["hermes", "config", "--write", "--home", str(tmp_path)]) == 0
    cfg = json.loads((tmp_path / "hindsight" / "config.json").read_text())
    assert cfg["bank_id"] == "alice"
    assert main(["hermes", "persona", "--write", "--home", str(tmp_path)]) == 0
    assert "Alice's clone" in (tmp_path / "SOUL.md").read_text()


def test_check_reports_each_piece(tmp_path):
    hs = FakeHindsight()
    try:
        res = {r["check"]: r["ok"] for r in check(tmp_path, hs.url, "alice", "http://127.0.0.1:9")}
        assert res["Hindsight answers"] is True
        assert res["Bank 'alice' has memories"] is False      # not loaded yet
        assert res["Hermes uses Hindsight memory"] is False   # no config.yaml
        assert res["Model server answers"] is False
        (tmp_path / "config.yaml").write_text("memory:\n  provider: hindsight\n")
        main(["hermes", "config", "--write", "--home", str(tmp_path)])
        main(["hermes", "persona", "--write", "--home", str(tmp_path)])
        hs.banks["alice"] = {}
        res = {r["check"]: r["ok"] for r in check(tmp_path, hs.url, "alice", hs.url)}
        assert res["Hermes uses Hindsight memory"] and res["Hindsight settings for the clone"] and res["Persona file"]
        assert res["Bank 'alice' has memories"]
    finally:
        hs.close()
