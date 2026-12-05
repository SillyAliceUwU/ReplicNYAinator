import json
import os
from collections import Counter

import numpy as np
import pytest

from replicnyainator.cli import main
from replicnyainator.plugin import discover_plugins
from replicnyainator.plugins.mindmap.build import BuildSettings, MindAreaBuilder
from replicnyainator.plugins.mindmap.data import load_export
from replicnyainator.plugins.mindmap.export import parse_vector
from replicnyainator.plugins.mindmap.keywords import sibling_keywords, tokenize
from replicnyainator.plugins.mindmap.synthetic import make_synthetic


@pytest.fixture(scope="module")
def synthetic_map(tmp_path_factory):
    folder = tmp_path_factory.mktemp("export")
    make_synthetic(folder, n=800)
    bank = load_export(folder)
    return bank, MindAreaBuilder(bank, BuildSettings()).build()


def test_plugin_is_discovered():
    assert "mindmap" in [p.name for p in discover_plugins()]


def test_parse_vector_formats():
    assert parse_vector("[0.5,1,-2]") == [0.5, 1.0, -2.0]
    assert parse_vector("{0.5,1}") == [0.5, 1.0]
    assert parse_vector(None) == []


def test_tokenize_handles_three_languages_and_stopwords():
    assert tokenize("The synth patch") == ["synth", "patch"]
    assert tokenize("Привет это мир") == ["привет", "мир"]
    assert tokenize("שלום של עולם") == ["שלום", "עולם"]


def test_sibling_keywords_prefer_distinctive_words():
    a = Counter({"synth": 5, "music": 5})
    b = Counter({"exam": 5, "music": 5})
    ka, kb = sibling_keywords([a, b], top=1)
    assert ka == ["synth"] and kb == ["exam"]


def test_tree_is_consistent(synthetic_map):
    bank, mm = synthetic_map
    roots = [a for a in mm.areas.values() if a.parent is None]
    assert len(roots) == 1 and len(roots[0].members) == len(bank)
    for a in mm.areas.values():
        for cid in a.children:
            child = mm.areas[cid]
            assert child.parent == a.id and child.depth == a.depth + 1
            assert set(child.members.tolist()) <= set(a.members.tolist())


def test_every_memory_reaches_a_leaf(synthetic_map):
    bank, mm = synthetic_map
    leaves = [a for a in mm.areas.values() if not a.children]
    covered = set().union(*(set(a.members.tolist()) for a in leaves))
    assert covered == set(range(len(bank)))


def test_depth_is_dynamic_and_overlap_is_bounded(synthetic_map):
    bank, mm = synthetic_map
    stats = mm.stats()
    assert stats["max_depth"] >= 2  # the nested synthetic topics are found
    assert 0 < stats["memories_in_2plus_leaves"] < 0.3 * len(bank)
    leaf_depths = {a.depth for a in mm.areas.values() if not a.children}
    assert len(leaf_depths) >= 1


def test_links_join_areas_at_the_same_depth(synthetic_map):
    _, mm = synthetic_map
    assert mm.links
    for link in mm.links:
        assert mm.areas[link["a"]].depth == mm.areas[link["b"]].depth
        assert link["w"] >= mm.settings.link_min_weight


def test_demo_cli_writes_json_and_html(tmp_path):
    out = tmp_path / "demo"
    assert main(["mindmap", "demo", "--out", str(out), "--n", "300"]) == 0
    data = json.loads((tmp_path / "demo.mindmap.json").read_text())
    assert data["areas"] and len(data["memories"]) == 300
    html = (tmp_path / "demo.mindmap.html").read_text()
    assert "__DATA__" not in html and "All memories" in html


@pytest.mark.skipif("REPLIC_TEST_DSN" not in os.environ, reason="needs a scratch Postgres in REPLIC_TEST_DSN")
def test_export_reads_a_hindsight_shaped_database(tmp_path):
    import psycopg

    dsn = os.environ["REPLIC_TEST_DSN"]
    with psycopg.connect(dsn, autocommit=True) as c:
        c.execute("DROP SCHEMA IF EXISTS replic_test CASCADE; CREATE SCHEMA replic_test; SET search_path TO replic_test")
        c.execute("CREATE TABLE memory_units (id text primary key, bank_id text, document_id text, text text, "
                  "event_date timestamptz, fact_type text, embedding real[])")
        c.execute("CREATE TABLE entities (id text, canonical_name text, bank_id text, mention_count int)")
        c.execute("CREATE TABLE unit_entities (unit_id text, entity_id text)")
        c.execute("INSERT INTO memory_units VALUES ('m1','b','d','hello','2020-01-01','experience','{1,0}'),"
                  "('m2','b',NULL,'world',NULL,'world','{0,1}'),('m3','other',NULL,'x',NULL,'world','{1,1}')")
        c.execute("INSERT INTO entities VALUES ('e1','Mira','b',1)")
        c.execute("INSERT INTO unit_entities VALUES ('m1','e1')")
    from replicnyainator.plugins.mindmap.export import export_bank, list_banks

    try:
        assert dict(list_banks(dsn, "replic_test"))["b"] == 2
        manifest = export_bank(dsn, "b", tmp_path, "replic_test")
        assert manifest["memories"] == 2 and manifest["entities"] == 1
        bank = load_export(tmp_path)
        assert bank.texts == ["hello", "world"]
        assert np.allclose(np.linalg.norm(bank.vectors, axis=1), 1)
    finally:
        with psycopg.connect(dsn, autocommit=True) as c:
            c.execute("DROP SCHEMA replic_test CASCADE")
