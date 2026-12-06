# ReplicNYAinator

The Clone making project's harness core: a fully local digital replica of Alice,
built on Hermes Agent, with plugins that live in their own modules.

Design notes: https://claude.ai/artifact/D49TPLWXyFwuDpmtTcNdt5
Shared handoff with LocalLake: `docs/orbit/` in SillyAliceUwU/LocalLake.

## Layout

- `src/replicnyainator/plugin.py`: the plugin interface. Plugins register through the
  `replicnyainator.plugins` entry-point group, so each one can later move to its own repo.
- `src/replicnyainator/cli.py`: the `replic` command, one subcommand per plugin.
- `src/replicnyainator/plugins/chats/`: chat export ingest into one normalized store.
- `src/replicnyainator/plugins/bank/`: loads your own chat messages into a Hindsight bank.
- `src/replicnyainator/plugins/hermes/`: sets up Hermes Agent as the clone and checks the connections.
- `docs/m1-setup.md`: step by step, from chat export to talking with the clone (M1).
- `src/replicnyainator/plugins/mindmap/`: the first plugin, the mind-area map. It lives here
  until its interface settles, then moves to its own repo.

## Start here: the window (no commands needed)

**Easiest:** download `ReplicNYAinator.exe` from the
[ui-latest release](https://github.com/SillyAliceUwU/ReplicNYAinator/releases/tag/ui-latest), put it
in this folder and double-click it. Nothing to install; it uses `data/`, `maps/` and `exports/`
next to itself, so it shares the store with the commands below. A new build appears there after
every change to `main` (`.github/workflows/windows-exe.yml`). Windows may warn that the app is
unsigned: "More info", then "Run anyway". Temporary: once the UI lives inside the main harness
program, the .exe, its workflow and `start-ui.bat` are removed.

Or, on Windows, double-click **`start-ui.bat`** in this folder. The first run installs what it
needs (a few minutes); after that it opens in seconds. It opens a page in your browser at
`http://127.0.0.1:8765/`, which only this PC can reach:

- **Import / Chats / Bots / People / Excluded:** bring in chat exports and sort them.
- **Mind map:** build the demo map, or paste the address of a Hindsight database, list its
  banks and build a map of one with a click. Maps open in a new tab and stay in `maps/`.

Close the black window to stop it. On another system, run
`uv run --extra mindmap --extra export replic chats ui`.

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

## Chat ingest (Telegram first)

`replic chats` turns chat exports into one normalized SQLite store, `data/chats.sqlite`, that
every later phase reads (dataset forge, Hindsight retain). Nothing leaves your PC, and every
command prints counts and ids only, never message text or names.

**What is kept** (`plugins/chats/rules.py`):

- Channels are never imported, not even one you post in, and there is no flag to change that.
  A channel's post shown inside a group is dropped too.
- A chat you never wrote in is skipped whole. Forwards don't count as writing.
- Bot chats you wrote in are kept (`--skip-bots` drops them). A bot's messages are never
  yours: the bot is its own speaker. Mark your clone bots with
  `replic chats bots clone "Bot name"`: their messages then speak as `clone`, so your replies
  to the clone become training data and the clone's words never become your memories.
- Forwarded messages keep only the fact of the forward; their text is dropped
  (`--keep-forward-text` keeps it).
- In groups, other people's messages are kept only as context: the 20 before each of yours
  and replies to you (`--group-context N`, 0 keeps the whole group).
- Groups and supergroups you left are imported by the same rules.
- `replic chats exclude telegram:ID` drops a chat for good; later imports skip it.

**Who is who:** every person gets a pseudonymous id (`PERSON_0001`; you are `alice`). Ids are
stored in the same file, never reused, and stay the same on every re-import. The same person on
two platforms (or two Telegram accounts) is linked with
`replic chats contacts merge KEEP OTHER`; the other id keeps resolving to the kept one, so ids
already handed to Hindsight or a dataset stay valid. Circles are a second layer:
`replic chats contacts circle PERSON_0003 family`. Each message records `speaker` and
`talking_to` (in direct chats the other person; in groups whoever was replied to).

**Re-imports** only add new messages (keyed by chat id + message id); an edited message gets
its new text. A newer full export can simply be imported on top.

### The UI

`uv run replic chats ui` opens a page in your browser (it runs only on your own PC, at
`127.0.0.1`, and nothing is sent anywhere). Tabs: **Import** (pick the export folder, count
first, then import, with every setting), **Chats** (what was kept, with an Exclude button),
**Bots** (mark which bots are your clones), **People** (circle ideas to approve in groups or one click per person, including 🔮 topic circles grouped by what you talk about, optionally using your local model, names next to their ids, circles,
merging two ids of the same person) and **Excluded**. Names and chat titles show there because
it is your screen; the command line still prints counts only. `replic chats ui --demo` opens it
on a fake export to try things safely.

### Run it on your Telegram export (on your PC)

1. Telegram Desktop: Settings, Advanced, Export Telegram data. Tick *Account information*,
   *Personal chats*, *Bot chats*, *Private groups* and *Public groups*; untick both channel boxes and all
   media; format *Machine-readable JSON*. Leave "Only my messages" off so replies to you keep
   their context.
2. In this repo: `uv venv` then `uv pip install -e .`
3. Count first, writes nothing:
   `uv run replic chats import telegram "PATH\TO\DataExport_..." --dry-run`
4. Import: the same command without `--dry-run`. Then `uv run replic chats stats`.

`replic chats demo` runs the whole thing on a synthetic export. `data/`, `inbox/` and
`*.sqlite` are git-ignored.

## Tests

`pytest` runs everything on synthetic data. Set `REPLIC_TEST_DSN` to a scratch Postgres URL
to also test the exporter against a Hindsight-shaped database.

## Licenses

d3 v7.9.2 is bundled in `plugins/mindmap/vendor/` under the ISC license (`d3.LICENSE`).

## Loading your chats into a Hindsight bank (M1)

After a chat import, send your own messages to a fresh bank (Hindsight must be running):

```
replic bank load --dry-run            # counts only, sends nothing
replic bank load --bank alice         # send; re-runs send only new or changed days
replic bank status                    # what has been loaded
```

One Hindsight document per chat per day, holding only your own messages: other people's
words stay out, and words of bots you marked as your clones are never loaded. Every memory
is tagged `layer:alice` and, in one-to-one chats, `talking_to:PERSON_nnnn`. Set
`HINDSIGHT_URL` (default `http://localhost:8888`) and `HINDSIGHT_API_KEY` if your server
needs them. The command prints counts and errors only.
