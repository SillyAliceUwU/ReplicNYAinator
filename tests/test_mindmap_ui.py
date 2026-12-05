import pytest

pytest.importorskip("sklearn")

from replicnyainator.plugins.mindmap import ui_api


def test_demo_builds_and_lists(tmp_path):
    r = ui_api.demo(tmp_path)
    assert r["name"] == "demo" and r["stats"]["memories"] > 0
    maps = ui_api.list_maps(tmp_path)
    assert [m["name"] for m in maps] == ["demo"]
    assert maps[0]["stats"]["areas"] == r["stats"]["areas"]
    assert ui_api.map_file(tmp_path, "demo").name == "demo.mindmap.html"


@pytest.mark.parametrize("bad", ["../x", "a/b", "", "..", ".hidden", "a" * 65])
def test_map_names_are_checked(tmp_path, bad):
    with pytest.raises((ValueError, KeyError)):
        ui_api.map_file(tmp_path, bad)


def test_banks_needs_a_postgres_address():
    with pytest.raises(ValueError):
        ui_api.banks("hello", None)
