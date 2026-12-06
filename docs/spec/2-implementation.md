# Implementation plan

This tab specifies how the system is built: what code exists, how it is organised, how data moves through it, how it is tested, and what has to be true before each milestone counts as done. Everything is designed to be built in small, separately testable pieces, and no piece is considered done without automated tests.

## What exists today

*Updated 6 December 2026.* The replica's repository holds a working core and four plugins (map, chat ingest, bank loader, agent-framework setup), a local web interface and a double-click Windows program, with automated tests on synthetic data that run on every pull request. The original 5 December inventory of the core and map follows; the parts added since are listed after it.

**Added 5 to 6 December:**

| Part | What it does | State |
| --- | --- | --- |
| Chat ingest (`replic chats`) | Imports Telegram desktop exports into one normalised local store (about 60,000 messages a second, standard library only). Channels are never imported and chats the owner never wrote in are skipped (D-42); bot chats are kept, and bots she marks as her replicas speak as the replica (D-43). Every person gets a permanent pseudonymous contact id; merges keep old ids resolving; re-imports add only new messages. | Written, tested; real run pending (issue #14) |
| Circle and topic suggestions | Proposes circles of people (closeness tiers, family words in three languages, group membership) and topic circles (word statistics plus clustering, or the owner's local model server); she approves or skips in groups. | Written, tested |
| Bank loader (`replic bank load`) | Sends only the owner's own messages to the main bank, one document per chat per day, tagged with the `alice` layer and the contact id she was talking to; replica words are never sent. | Written, tested |
| Agent-framework setup (`replic hermes`) | Writes the framework's memory settings (recall only the owner's layer, retain into the replica layer), a starter persona, and checks every connection. | Written, tested |
| Local interface | Tabs for import, chats, bots, people, excluded chats and the mind map, a demo mode with fake chats, and a map "Tune the look" panel; packaged as a Windows program built on every change. | Written |

Original inventory (5 December):

| Part | What it does | State |
| --- | --- | --- |
| Core: plugin interface | Defines a plugin as an object with a name, a description and a function that registers its command-line commands. Plugins are found automatically through Python's standard entry-point mechanism, so a plugin can live in its own package and repository. | Written, tested |
| Core: replic command | One command-line program; each installed plugin adds its own subcommands. | Written, tested |
| Map plugin: exporter | Connects to an existing memory-software database in read-only mode and writes one bank to a local folder: memories, meaning vectors, entities and a manifest that holds counts only. | Written, tested against a database of the same shape |
| Map plugin: area builder | Builds mind areas without any language model: starts from one area holding every memory and splits an area (k-means clustering on the vectors) only while it is too large, too mixed, and clearly tighter when split, so depth differs per region. A memory close to two sub-areas joins both. Areas are named by their most distinctive words compared with their siblings, plus their most frequent entity, and linked to neighbours by centre similarity, shared memories and shared entities. Every setting is a command-line option. | Written, tested on synthetic data |
| Map plugin: viewer | Writes one self-contained HTML file with a zoomable 2D map, a side panel of area links, and a word search that highlights matching areas. It works offline, from disk. | Written |
| Synthetic data | Generates realistic fake memories in English, Russian and Hebrew for tests and demos, so no real data is needed during development. | Written |
| Privacy rule | A file in the repository instructs the AI assistant never to open banks, exports, maps, chats or diaries; real-data folders are excluded from version control. | In place |

**Existing memory banks.** Four banks from earlier use of the memory software are on the owner's computer, all in its embedded PostgreSQL 18 format and written by version 0.8.2 or later: the main bank, last used in late October (43 MB); the bank the agent framework wrote to until May (76 MB); a July backup (182 MB, the largest, and the first one the map prototype reads); and an August backup that turned out to hold no data. Banks inside the Linux subsystem (WSL) have not been checked yet. Only folder sizes were inspected; memory counts need each bank started read-only. The owner's fork of the memory software is a checkout of version 0.9.0. All usable banks are merged into one new bank in phase 3, with the originals left untouched.

The tests check, among other things, that every memory reaches a leaf area, that depth is dynamic and overlap bounded, that links only join areas at the same depth, that keyword extraction handles all three languages, and that the exporter reads a database shaped like the memory software's.

The storage engine repository holds the shared design files only; its first code step is the benchmark baseline described below.

## Repositories, languages and the plugin interface

| Repository | Contents | Language | Rule |
| --- | --- | --- | --- |
| ReplicNYAinator | Replica core, plugins, adapters | Python 3.11+, packaged with hatchling | Each plugin can later move to its own repository |
| LocalLake | Storage engine, plugged into the memory software as an extension | Python on LanceDB (whose engine is Rust) | Own repository, no monorepo |
| Silly_hindsight | Fork of the memory software | Python | Kept as a clean mirror of the original; changes on branches |

Python is the core language because the agent framework, the memory software, the training libraries and nearly all model tooling are Python. Rust is reserved for the hot paths that need it: parsing millions of chat messages and redaction.

### Plugin interface

The current interface is deliberately minimal and already in use:

```python
class Plugin(Protocol):
    name: str
    description: str
    def register_cli(self, subparsers) -> None: ...

# discovered through the "replicnyainator.plugins" entry-point group
```

Proposed extensions, added as the first plugin needing each one appears, so the interface never grows ahead of real use:

| Hook | Called when | First user |
| --- | --- | --- |
| on_message(message, context) | A message arrives from the agent framework | Thinking loop |
| before_reply(draft) → allow or block | A reply is about to be sent | Leak guard |
| nightly_jobs() → list of jobs with lane and time budget | The nightly scheduler plans the night | Correction routine, checkers |
| evals() → list of test sets and scorers | The test suite runs | Eval plugin |
| settings() → tunable values with ranges | The self-improvement agent looks for dials | Tuner |

### Adapter to the agent framework

Plugins never import the agent framework. A single adapter translates between the framework's events (incoming chat message, scheduled job, tool call) and the hooks above. A different framework would need only a new adapter. One required framework setting: the memory plugin's automatic retention of full conversation turns is switched off, or routed through replica tagging, so the replica's own replies are never stored as the owner's memories.

## Modules

Each module is a plugin with one job, its own tests, and its own synthetic test data. Only the core and the map exist today; each other module gets its repository when work on it starts.

| Module | Input | Output | Main dependencies | Starts with |
| --- | --- | --- | --- | --- |
| Map | A bank export | Mind-area tree, area links, offline HTML map; later a 3D view of thinking | numpy, scikit-learn, d3; later three.js | Phase 2 (exists) |
| Ingest | Raw platform exports in an inbox folder | One normalised message table, pseudonymised; counts and errors report | Rust parsers (chatpack as a base), GLiNER-PII and Russian and Hebrew name finders | Phase 4 |
| Merge | Several old banks | One new bank with duplicates merged, conflicts end-dated, originals untouched | Memory software API, checkers | Phase 4 |
| Checkers | Candidate pairs or items with features | Probabilities for each fixed question (duplicate, contradiction, cause, privacy, leak) | LightGBM, a 4B decision model in llama.cpp | Phase 4 |
| Nightly | The day's new memories and corrections | Scheduled jobs in three lanes within a time budget; interview questions | Checkers, map, forge | Phase 4 |
| Mind (thinking loop) | A cue and the current state | Thought chain, mood update, reply draft | Memory software recall, model server | Phase 5 |
| State | Messages and their timing | Mental-state vectors, daily summaries, the replica's mood | Emotion classifier, state-space model | Phase 5 |
| Era | A cutoff date and a mode | Recall restricted to the cutoff, plus labelled future news in growing mode | Memory software with date-cutoff recall | Phase 5 |
| Photos | The synced photo folder and chat media | Photo items, tags with provenance, face groups (private layer) | Embedding model, AuraFace, taggers, OCR | After phase 3 |
| Forge | Normalised messages and memories | Training sets (supervised pairs, preference pairs, plain corpus) | Python, Unsloth | Phase 5 |
| Eval | Held-out data and question sets | Scores per version, kept forever | All of the above | Phase 5, before the first training run |
| Diary | The owner's note folder and the replica's own | Diary memories, weekly summaries, review notes, the replica's diary | File access to the vault | Phase 6 |
| Tuner | Eval scores and settings | Versioned settings changes with rollback | Eval | Phase 6 |
| Trace | Activity tracker, vault history, chat timing | Action events | ActivityWatch local API | Future |

## Runtime flow

One incoming message passes through nine steps. Steps 2, 6 and 8 are fast decision-model calls; only steps 5 and 7 use the main model.

[Diagram: Runtime flow · one message, 9 steps, 2 loops (diagram not exported)]

The owner's message is stored as her memory at step 2; everything the replica produces is stored at step 9 as replica output, never as hers. The same loop runs without an incoming message for overnight thinking and for era selves, with a date cutoff applied to every search.

## Interface (decided 6 December 2026)

The desktop program becomes one native window (pywebview over the existing local web server) with screens built in Svelte; one design-token file feeds every colour and size. The look is "NYA TV": screens are channels picked on a remote control, with the owner's cat-eared TV-head mascot, dark and light themes, a collapsible sidebar, and a plain vs "SUPER NYA" text switch in Settings (SUPER NYA by default). One review-queue component serves every "the program proposes, the owner approves" task (circles, merges, redaction). The replica's chat screen will animate the memories each reply recalls, which needs recall results with hop depth, parent link and layer per memory. The memory map uses Canvas 2D first, WebGL at scale, and a 3D view of thinking later. Issues #24 (shell) and #25 (review queue) are the first steps.

## Data contracts

Modules exchange data only through the formats below, all in open, documented formats (JSON lines, Parquet or Lance tables, NumPy arrays), so any module can be rewritten without touching the others. The memory record itself is specified in the Memory record tab.

### Normalised message table

| Column | Type | Notes |
| --- | --- | --- |
| message_key | text | Platform + conversation + message number; makes re-imports add only new messages |
| platform | enum | telegram, whatsapp, discord, signal, vk, instagram, ai_chat, replica |
| conversation | id | Pseudonymous conversation id |
| sent_at | time, with time zone |  |
| speaker | id | owner, or a pseudonymous person id |
| reply_to | message_key | When the platform records it |
| text | text | After cleaning; other people's text is context only |
| media | list of file hashes | Pointers to attachments |
| redaction_version | text | Which redaction rules produced the row |

A private copy with real names lives only in the locked private layer (D-50).

### Action event table (Future)

Time, actor (owner or replica), action from a fixed list of about 20 (start, finish, postpone, abandon, plan, reply, start a conversation, go quiet, create, organise, read, rest, go out, and so on), object (project, mind area or pseudonymous person), duration, and context (mood, time of day, device).

### Settings versions

Every tunable value lives in one settings file. Each change by a person or by the tuner writes a new numbered version with the reason, the author, and the test scores before and after. Any version can be restored with one command, and the nightly run reverts a change automatically if scores fall.

### Development metrics folder

The system writes logs, errors and aggregate scores, never memory text, into one folder. This is the only data the AI development assistant reads.

## Storage integration

The memory software already has a documented seam for replacing its storage: an extension interface that owns every memory table, loaded by one setting.

```
HINDSIGHT_API_MEMORIES_EXTENSION=locallake.store:LocalLakeMemories
HINDSIGHT_API_MEMORIES_DATA_DIR=D:/hindsight-lake
```

The interface has about 200 methods, 29 of them required (insert and delete, unified recall, scans and counts, tags, consolidation bookkeeping, entities, graph reads, invalidate and restore). The storage engine implements them on LanceDB, so the memory software's own code stays unchanged.

| Mechanism | How it works locally | Guarantee |
| --- | --- | --- |
| One folder per bank | Banks never share files | No leakage between banks or people |
| Write | Each retain becomes one immutable log file, created only if absent, flushed to disk before it is acknowledged | No acknowledged write is lost; two writers can never take the same slot |
| Index publish | Background indexer builds a new index segment, then swaps a small manifest file atomically | Readers see the old index or the new one, never half of each |
| Compaction | Segments merge in tiers about 10× apart | Indexing cost follows new data, not total size |
| Backpressure | Writes pause when unindexed data grows too large | Memory use stays bounded |
| Caching | Index files are memory-mapped; the operating system caches them | Hot data comes from RAM |

The replica needs two additions on top of the stock search: multi-step recall with a learned depth (seed ids and scores in, activated memories out, with threshold, fade, cap, safety ceiling, fatigue penalties, date cutoff and mood bias as parameters) and spelling-tolerant keyword search in three languages.

## Model serving

One model server runs on the computer (Glyd by default since D-48: a lossless-compressed inference engine with an OpenAI-compatible interface; llama.cpp remains the fallback) and every component calls it, so no model is loaded twice.

| Model | Placement | Notes |
| --- | --- | --- |
| Main model, Qwen4 35B-A3B | Expert weights in system memory, attention and cache on the graphics card | About 3B parameters active per word keeps chat speed usable |
| Voice adapters | Loaded once, chosen per request | One per era if needed; no second model in memory |
| Decision model, about 4B | Graphics card, beside the main model | Scores answers without generating text |
| Embedding model | Graphics card or processor, int4 under 0.6 GB for one candidate | Locked after the benchmark |
| Decision trees | Processor, all cores | Millions of cases per second |

The nightly scheduler runs three lanes so they do not fight over graphics memory: checkers on the graphics card, counting analyses on the processor at the same time, and the main model on the graphics card only after the checkers finish. Training runs (Unsloth, LoRA or QLoRA) take the graphics card alone, when nothing else is scheduled. Overnight work is sized to the hardware rather than fixed: the scheduler starts as many checker and analysis workers in parallel as the processor and memory allow, and the first full night measures real throughput (pairs checked per night), which then sets how many nights a backlog needs (Proposed). Reply path (Proposed). Chat replies use the model server twice with the same loaded model. The agent call, with the framework's system prompt and tools, decides what to recall and whether to answer. The voice call sends a plain document in the owner's own format (dated diary lines and a chat log, no instructions and no chat template) to the raw completion endpoint with the era's adapter, and stops at the next speaker line. No second model is loaded, and the voice training data uses the same raw format.

## Testing

| Level | What it checks | How |
| --- | --- | --- |
| Unit tests | Each function and plugin behaves as specified | pytest on synthetic data in all three languages; run on every change |
| Contract tests | The storage engine is a drop-in replacement | The memory software's own test suites run with the storage engine configured |
| Crash tests | No acknowledged write is lost, no half-visible index | Processes killed at every step, thousands of random runs, plus property-based tests |
| Benchmarks | Speed, disk use and answer quality at 1M, 10M and 60M memories | Fixed question set from the old banks, synthetic memories for size |
| Evals | Imitation quality per version | Style distance, judge test, fact check, thought-flow match; scores kept forever |
| Regression set | Nothing learned is silently unlearned | Every correction the owner makes is kept as a permanent test case |
| Privacy checks | Redaction and the leak guard work | Synthetic chats with planted names, numbers and private details; the activity-capture censor has its own set of tricky screens |

The AI assistant writes and runs tests on synthetic data only. Tests that need real data are run by the owner, and print counts and pass or fail, never contents.

## Development workflow

Every change is made on a branch and merged through a pull request that the owner reviews. Design decisions are appended to a decision log with the owner's own words; requirements are numbered and never renumbered after use. The two memory projects and the replica keep each other current through written handoff files, updated at fixed points (after a few commits, before long jobs, before stopping). All research sources are kept in one reference list, identical in both repositories, each marked used, candidate or background.

## Milestones and acceptance criteria

**Build milestones (since 6 December).** Work is organised as six milestones, each a walking-skeleton step tracked on GitHub: M1 walking skeleton (chat export, fresh bank, the agent framework recalls, the replica answers on Telegram; done when ten test questions are answered from her memories; code done, her real-data run pending), M2 first score (eval plugin, skeleton vs generic persona), M3 companion (daily interview, WhatsApp, redaction, map on a real old bank plus map polish), M4 memory at scale (checkers, bank merge, storage engine), M5 thinking replica (thought loop, mood, era cutoff, nightly routine), M6 voice (training-data forge, overnight voice adapter). The storage-engine milestones below run as a parallel track.

A milestone counts as done only when its criteria are met by measurement. Targets marked Proposed will be fixed once the baseline numbers exist.

| Milestone | Done when |
| --- | --- |
| Memory map | The owner runs the map on a real old bank; the tests pass; the build finishes within minutes on her machine |
| Storage baseline | Speed and quality of the stock database are recorded at 10k, 100k and 1M memories |
| Storage engine, correct | The memory software's test suites pass with the storage engine in place |
| Storage engine, indexed | Retrieval benchmarks (BEIR, LoCoMo) within 1% of the baseline; faster than the stock database from 100k memories up |
| Storage engine, safe | No acknowledged write lost and no half-visible index across thousands of random crash runs |
| Storage engine, scaled | Slowest-1% search time grows no faster than about the square root of bank size, up to the disk budget |
| Embedding choice | One model wins on the owner's three-language text and photo questions; locked |
| Ingest | Every platform parses with zero unexplained failures; Proposed: at least 99% of planted names removed from synthetic chats |
| Bank merge | Originals untouched; Proposed: at least 98% of merges correct on a sample of 200 the owner checks |
| Companion | Daily interview runs for two weeks; answers are retained with the right fields; the replica's own replies never appear as her memories |
| Thinking replica | Beats a plain search-and-answer baseline and a generic persona on the evals; the judge test moves toward 50% |
| Voice | A trained adapter improves style distance and the judge test over the untrained model without lowering the fact check |
