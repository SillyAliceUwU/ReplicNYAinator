# ReplicNYAinator

The Clone making project's harness core: a fully local digital replica of Alice,
built on Hermes Agent, with plugins that live in their own modules.

Design notes: https://claude.ai/artifact/D49TPLWXyFwuDpmtTcNdt5
Shared handoff with LocalLake: `docs/orbit/` in SillyAliceUwU/LocalLake.

## Layout

- `src/replicnyainator/plugin.py`: the plugin interface. Plugins register through the
  `replicnyainator.plugins` entry-point group, so each one can later move to its own repo.
- `src/replicnyainator/cli.py`: the `replic` command, one subcommand per plugin.
- `src/replicnyainator/plugins/mindmap/`: the first plugin, the mind-area map. It lives here
  until its interface settles, then moves to its own repo.

## Mind-area map (proof of concept)

Builds overlapping, zoomable groups of memories ("mind areas") from a Hindsight bank and
draws them as a 2D map you can zoom into. No LLM is involved, and nothing leaves your PC:
the map is one HTML file with everything inlined, so it opens from disk with no network.

- Areas split only while they are big, loose, and clearly tighter when split, so depth
  differs per region.
- A memory that sits between two areas joins both (overlap).
- Areas are named by their most distinctive words among their siblings, plus their most
  frequent entity.
- Areas at the same depth are linked by centre similarity, shared memories and shared
  entities. Links show as lines between the circles you are looking at, and as a list in the
  side panel.
- The search box highlights every area that holds a memory with those words.

### Try it on fake memories

```bash
uv venv && uv pip install -e ".[mindmap,export,dev]"
replic mindmap demo --out maps/demo
# open maps/demo.mindmap.html
```

### Run it on a real bank (on your PC)

1. Start the pg0 instance that holds the bank, the same way Hindsight starts it, and note its
   Postgres connection URL. A copy of the backup folder is the safest choice; the export is
   read-only either way.
2. List banks (prints ids and counts only):
   `replic mindmap banks --dsn "postgresql://USER@localhost:PORT/DBNAME"`
3. Export one bank: `replic mindmap export --dsn "..." --bank BANK_ID --out exports/july`
4. Build the map: `replic mindmap build --input exports/july --out maps/july`
5. Open `maps/july.mindmap.html`.

`exports/` and `maps/` hold real memories and are git-ignored. Every build setting
(`--max-leaf`, `--coherence`, `--min-gain`, `--overlap-margin`, `--links-per-area`, ...) can be
changed on the command line; `replic mindmap build --help` lists them.

### Tests

`pytest` runs everything on synthetic data. Set `REPLIC_TEST_DSN` to a scratch Postgres URL
to also test the exporter against a Hindsight-shaped database.

## Licenses

d3 v7.9.2 is bundled in `plugins/mindmap/vendor/` under the ISC license (`d3.LICENSE`).
