# Clone making: full handoff (6 Dec 2026)

A self-contained handoff so a new Claude account can carry on with no earlier context.
Written 6 Dec 2026, 17:30 Asia/Jerusalem (Alice's time zone). This repo is **public**: this
file holds design and status only, never personal data.

---

## 0. Ready-to-paste starter prompt (for the new account)

> I'm Alice (GitHub SillyAliceUwU). We're building "Clone making": a fully local digital
> replica of me. Read `docs/HANDOFF.md` in SillyAliceUwU/ReplicNYAinator first, then
> `docs/orbit/` (HANDOFF.md, CLONE.md, LAKE.md, DECISIONS.md, PROTOCOL.md) in
> SillyAliceUwU/LocalLake, and the repo's `CLAUDE.md`. Follow the working style and privacy
> rules in the handoff exactly. Then tell me in a few lines where things stand and what you
> suggest next. Before building anything from my review notes, brainstorm options with me
> and show a small demo per idea. Explain any technical term in plain words and give me a
> glossary row for it (Term, Field, plain meaning, where it came up).

For the deep version of everything below, read `docs/spec/` (the full project spec).
Save sections 1, 2 and 3 of this file in the new account's project memory or project
instructions so every new chat starts with them.

---

## 1. Goal and vision

- A **Lain-inspired digital replica of Alice**: it starts as a private companion that fills
  itself with her memories, talks like her and thinks like her. Long term it might persist
  online (that goal is struck from the outside spec for now; don't push it).
- **Fully local**: models, memory and data stay on her PC. Overnight training is fine
  ("like sleeping").
- Built as **one harness** (ReplicNYAinator) with plugins, on top of **Hermes Agent**
  (Nous Research: Telegram, tools, Hindsight memory built in). Memory = **Hindsight**
  (vectorize-io, Postgres + pgvector, retain/recall/reflect, banks). A sibling project,
  **LocalLake**, builds a faster storage engine for Hindsight (LanceDB, up to ~1B memories).
- The harness should later work for other people too (one standard onboarding preset,
  each person deviates from it).
- Memory is the durable asset: **nothing is ever forgotten** (no decay, ever).

## 2. How Alice works (follow this)

- **Brainstorm before building.** Her review notes are "a call for brainstorming", not
  tickets. Offer options, ask her to pick, then build.
- **A demo per idea**, not just text: small clickable demo pages with fake data and a
  "Solo" button per idea, so she can compare. Her picks then go into the real thing.
- **She reviews behaviour, not code.** One "try it" round per milestone with a double-click
  `.exe`. She uses GitHub Desktop, not the git CLI. She prefers a UI for anything she does
  herself.
- **Proposals to approve, never manual entry**: the app suggests (circles, merges,
  redaction), she approves or skips; skips are remembered.
- **Glossary habit**: she wants to learn. Explain every science/tech term in plain words and
  give a glossary row: Term, Field, plain meaning, where it came up. Her glossary was a
  claude.ai artifact the new account can't edit, so list new terms at the end of replies.
- **Threads may merge their own PRs** in ReplicNYAinator (standing permission, 5 Dec); she
  prefers not to merge herself. "I'm letting you run free" = autonomy for reversible work.
- When she gets "way too lazy" about something, you may tell her no.
- Style: casual, playful ("nya", ">:3", kaomoji welcome). The app should look **SUPER NYA**.
- Short, plain replies. Lead with the result. She's often short on usage: be token-efficient.
- Languages in her data: English, Russian, Hebrew. App interface: English only.
- Her trademark: a character with a **TV for a head**, a big almond-shaped pointy cat eye on
  the screen, cat ears. Outfit: red beret with a green stem, patchwork rainbow jacket,
  black-white striped shirt, purple striped tie, spiky choker, yellow shorts, rainbow arm
  warmers and striped knee socks, red/purple boots.

## 3. Privacy rules (hard)

- Claude never reads, prints or commits memory contents: Hindsight banks, `exports/`,
  `maps/`, `data/`, `inbox/`, chat exports, diary files, the private layer. Work from code,
  configs, logs, aggregate scores and synthetic data. Tools that touch real data print
  **counts and errors only**. (Repo `CLAUDE.md` says the same.)
- D-44/D-45 loosened this for **her own** memories (benchmarks, quality questions,
  debugging) but **other people's personal data is never shown, quoted or sent** anywhere;
  only pseudonymized ids and counts. When in doubt, follow the stricter `CLAUDE.md`.
- Claude never looks at her photos.
- ReplicNYAinator is **public**; LocalLake is private. Only code and design go in repos.
  Her data and trained clone stay on her PC. In repos, refer to a sensitive stretch of her
  past only as "a period that differs from her current self".
- No health or private-life details in repos, docs or shared specs.

## 4. Where things live

| Place | What |
| --- | --- |
| `SillyAliceUwU/ReplicNYAinator` (public) | Harness core + plugins, Python, `replic` CLI, local web UI, Windows exe |
| `SillyAliceUwU/LocalLake` (private), `docs/orbit/` | Shared design between both projects: `CLONE.md` (Clone's requirements R-1..R-27, open items, parked ideas), `LAKE.md` (LocalLake's plan per requirement, Phase 0 benchmarks), `DECISIONS.md` (D-1..D-50, append-only, her words), `HANDOFF.md` (one section per project), `PROTOCOL.md` (sync pass) |
| `docs/used-references/README.md` in both repos | All research sources (D-32). Currently differ between repos: re-sync |
| `docs/spec/` (this repo) | The full 4-tab project spec (Overview, Implementation, Memory record, Research candidates), written for outside developers; audited and brought up to D-50 on 6 Dec |
| `docs/m1-setup.md` (this repo) | Steps from Telegram export to talking with the clone |
| Her PC (Windows + WSL) | Hindsight, Hermes (paired with Telegram), llama.cpp, `data/chats.sqlite`, old banks (Windows `~\hindsight_backups\instances\hindsight` = July 2026 backup; more in WSL `~/.pg0/instances`, list unknown) |
| Her fork of Hindsight | `Silly_hindsight` (needs a fork sync before LocalLake Phase 2) |

The old claude.ai artifacts (plan docs, demos, spec) belong to the old account. Their
substance is inlined below; demo sources were never committed.

**Orbit protocol** (keep doing it): at thread start read LocalLake `docs/orbit/`; after ~3
commits, before long jobs, before stopping or on request, rewrite the "Clone making"
section of `HANDOFF.md` (max ~15 lines), update `CLONE.md` and append `DECISIONS.md` rows
(her words + why). Commit only orbit files, message `orbit: ...`, push to LocalLake main.

## 5. Hardware and models

- RTX 5060 Ti 16 GB VRAM, Ryzen CPU, 96 GB DDR5-6000, 2 TB Gen5 NVMe.
- One middle-ground model, no two-brain setup. Main model: **Qwen4 35B-A3B** (MoE, experts
  in RAM); Qwen4 Flash awaited; wants the longest context possible.
- **D-48: Glyd** (lossless-compressed inference engine, OpenAI-compatible) is the primary
  inference engine, replacing llama.cpp as default; models picked by benchmark race.
- Checker stage = small decision models (Kev-4B / JEV-9B class) that score fixed answers.
- Embeddings: EmbeddingGemma 2 vs jina-v5-omni small, benchmark decides (D-34). Faces:
  AuraFace v1 (D-35).
- Voice/mannerism cloning comes last.

## 6. Architecture

**Memory model**
- One main bank `alice` (D-9). Era selves are date-cutoff views made on demand, in two
  modes: frozen, or growing with a future-news stream and their own reaction layer (D-18).
  Era council = era selves talking to each other.
- **Layers inside `alice`**: `alice` (her memories), `clone` (clone's thoughts and replies,
  detachable, never her memories, D-47), `private` (locked, encrypted with its own key,
  readable only by a private process and a dedicated private Telegram bot; links cross
  freely, D-50; replaces the old separate `alice-world` bank).
- Mind areas: automatic + preconfigured overlapping, zoomable layers with links between
  areas; dynamic depth, templates usable at any layer (D-11).
- Same-named entities stay separate ids (D-13). Spelling-tolerant dedupe, contradiction
  and causality checks (D-28). Learned Hebbian weights only steer recall direction/depth.
- Thinking budget and hop depth are **learned, never fixed numbers** (D-19, D-30). Never
  write hop counts into specs.
- Per-person speech style with stable contact ids, plus a circle layer (D-8, D-40).
- Periods that differ from her current self: timeline label, weight learned per context,
  still shape the present through causal links (D-49).
- Mood/mental-state layer as wide as possible, stored compactly (a ~48-byte vector incl. 27
  GoEmotions labels proposed); damping mirrors how she escapes loops herself (D-27).
- Nightly correction routine + self-improvement agent with rollback history (D-22).
- Photos (R-26..R-26k, D-33..D-37): one item per picture (copies merged by perceptual
  hash), labels from many sources with confidence and `confirmed_by_alice`, face groups only
  in the private layer and linked to people only on her confirmation; intake = her
  Syncthing photo folder; own pipeline first, Immich later as an option.

**Reply path**
- Hermes does agent work (Telegram, tools, recall). **Clean-context replies** (D-39): the
  reply itself comes from a raw document in her own format (dated diary lines + chat log,
  no system prompt or chat template) sent to the model server's raw `/completion`.

**Code (ReplicNYAinator, Python 3, uv, hatchling)**
- `src/replicnyainator/plugin.py` plugin interface; plugins register via entry-point group
  `replicnyainator.plugins` and stay importable alone (may move to own repos later).
- `cli.py` = `replic` command. Plugins: `chats`, `bank`, `hermes`, `mindmap`.
- `chats` (stdlib, ~60k msgs/s): Telegram Desktop JSON export into `data/chats.sqlite`.
  Rules: channels never imported (D-42); chats she never wrote in skipped; forwards dropped;
  groups keep 20 messages before each of hers + replies to her; bot chats kept, bots marked
  as her clones speak as `clone` (D-43). Contacts `PERSON_nnnn` (never reused; merges alias),
  circles table, idempotent re-imports. Circle ideas (`circles.py`) and topic circles
  (`topics.py`, TF-IDF + k-means or her local llama-server embeddings). Local UI
  `replic chats ui` (127.0.0.1 + token) with tabs Import/Chats/Bots/People/Excluded/Mind map,
  demo mode with fake chats, NYA look.
- `bank`: `replic bank load` sends only her own messages to bank `alice`, one document per
  chat per day (`chat:<conv>:<day>`), tags `layer:alice`, `talking_to:PERSON_nnnn`.
- `hermes`: `replic hermes config/persona/check`; recall filtered to `layer:alice`, retain
  tagged `layer:clone`.
- `mindmap`: 2D zoomable map of a bank; "Tune the look" tab (PR #28) with every polish idea,
  localStorage key `replic-map-look`, "Copy my setup" button.
- `ReplicNYAinator.exe` built by `.github/workflows/windows-exe.yml` onto release
  `ui-latest`; `start-ui.bat` alternative. Both are temporary: remove when the UI moves into
  the main harness window.
- Tests: `pytest` on synthetic data, CI on every PR (`tests.yml`). PR template exists.

**Planned UI (decided 6 Dec)**: pywebview (WebView2) native window over the local web
server; Svelte + TS built by Vite on GitHub (no Node on her PC); one `ui/tokens.json`. Look:
**"NYA TV"**: channels picked on a remote, CRT screen, sticker cards with hard offset
shadows, her TV-head mascot (cat-slit eye follows the cursor), dark + light, collapsible
sidebar, nya font, paw cursor, funny tooltips, colourful tab icons. A plain vs SUPER NYA
text toggle in Settings, default SUPER NYA. Remote sections: Bring in / Sort / Remember / Be
/ Make, plus Photos, Night shift, Timeline, Banks, Forge, Private. Clone tab gets a live
"triggered memories" window (her ideas: growing blob web; whole map with pulses; pulse
dropping through layers) and thinking stats (maybe merged with Scores). One review-queue
component (keys J/K/A/N/X, Undo toasts). She wants several bolder "passes" away from
typical AI UI; the hand-drawn SVG character looked clunky. Map: Canvas 2D in M3, WebGL in
M4, three.js thinking view in M5.

## 7. Milestones and status (GitHub milestones 1-6)

| Milestone | Done when | Status |
| --- | --- | --- |
| **M1 Walking skeleton**: Telegram export, fresh bank, Hermes recalls, clone replies on Telegram | Alice asks 10 questions on Telegram and replies use her memories | Code done (PRs #26, #27). **Open: #14 real import, #15 10-question check (both hers, `needs-alice`); #24 UI shell, #25 review queue (`ui`)** |
| M2 First score: eval plugin (held-out chats, style distance, judge test, fact check) | Score for skeleton vs generic persona | Not started |
| M3 Companion: daily interview, WhatsApp importer, redaction, map on a real old bank + polish | Two weeks of daily answers retained right; clone output never stored as hers | Map polish #16-#21 open, waiting for her "Copy my setup" paste |
| M4 Memory at scale: checkers, bank merge, LocalLake engine | Old banks merged, originals untouched; ≥98% of 200 sampled merges correct | Not started; can switch to LocalLake after its Phase 2 gate |
| M5 Thinking replica: thought loop, mood, era cutoff, nightly routine | Beats M2 baseline and generic persona | Not started |
| M6 Voice: training-data forge, voice adapter trained overnight | Better style + judge scores, no fact drop | Not started |

Build rules: every code thread starts from a GitHub issue; at most two code threads at once
in ReplicNYAinator, one plugin folder each; shared core files (`cli.py`, `plugin.py`,
`app.py`, `pyproject.toml`, workflows) have one owner at a time. Labels: `needs-alice`,
`ui`, `plugin:*`. Open PR #2 (old used-references sync into a merged branch) is stale:
close or redo.

**LocalLake status**: Phase 0 benchmarks partly run (2K bank: recall 0.10 s p50); full
100K run and model race were started on her PC, results not back. Phase 1 first slice in
LocalLake PR #1 (17 tests), waiting on her review. Next: Phase 1 milestones 1.2-1.5
(entities, consolidation, curation, freshness reads).

## 8. Next steps

1. **Alice**: run the Telegram import (#14, counts only), fill the bank (`docs/m1-setup.md`),
   then ask the clone 10 questions (#15). Help her if a step fails; she runs Hermes in WSL.
2. **Alice**: open a map in the exe, "Tune the look", press **Copy my setup**, paste it.
   Then a PR makes her picks the defaults and closes #16-#21.
3. **Claude**: #24 UI shell, then #25 review queue (one owner of shared core files).
4. **Claude, orbit**: LocalLake asks still open: update `CLONE.md` for D-50 (R-2, R-3,
   R-26d, R-26i, D-36 routing and the private bot still say `alice-world`, now the `private`
   layer of `alice`); answer whether the private-key process fits Hermes and whether a period
   table vs `period:` tag matters; re-sync `docs/used-references/README.md` between repos.
   Also update the stale "Clone making" section of orbit `HANDOFF.md`.
5. After M1: M2 eval plugin; then next importers (WhatsApp, Discord, Signal, VK, Instagram),
   redaction, dataset forge.

## 9. Open questions

- O-3 daily memory volume: measured by the importer after backfill.
- O-5 onboarding standard preset: needs its own planning session (earlier presets missed
  her vision; draft idea: life domains grid).
- O-8 which old banks exist in WSL.
- Which of her three "triggered memories" animations to build (brainstorm + demo first).
- Whether thinking stats live on the Clone tab or merge with Scores.
- Mind-area split of the main bank: undecided until LocalLake lands.
- Public online presence: undecided; adaptive defence (I-2) only designed if it happens.

## 10. Parked ideas (don't build yet)

- I-1 screenshot activity capture into censored briefs in the private layer.
- I-2 adaptive "immune system" defence for an online replica.
- I-3 elicitation exercises via daily survey or Telegram buttons: why-chains, laddering,
  Twenty Statements, repertory grid, sentence completion, word association, word-cue recall,
  experience sampling, day reconstruction, think-aloud, dilemmas, counterfactuals, emotion
  check-ins, predict-me rounds (D-41).
- Action-based imitation (D-31): clone keeps its own Obsidian diary, compared with hers;
  shadow entries, trace plugin, agency ladder rungs 0-5. Far-out: build nothing yet.
- Obsidian diary side-agent; live chat bridges (mautrix) instead of exports; image-reaction
  game in the private bot; Glyd for archive backups; nightly re-import of chat archives.

## 11. All decisions (full text with her words in LocalLake `docs/orbit/DECISIONS.md`)

D-1 build LocalLake on LanceDB · D-2 1B memory ceiling · D-3 LocalLake own repo, Hindsight
fork stays clean · D-4 memories split into banks · D-5 shared orbit handoff · D-6/7 replaced
· D-8 no speaker filter, track speech per person · D-9 one all-bank, era selves = cutoff
views · D-10 benchmark layouts · D-11 mind areas auto + configured, linked, zoom search ·
D-12 no forgetting · D-13 same-name entities separate · D-14/16 private store (now D-50) ·
D-15 order: 2D map, bank merge, 3D thinking · D-17 own repos, core + plugins · D-18 era
selves frozen or growing · D-19 hops/iterations vary per reply · D-20 EN/RU/HE everywhere ·
D-21 decision-model checkers taught by her corrections · D-22 nightly correction +
self-improvement with rollback · D-23 Claude dev-only (refined by D-44/45) · D-24 private
Telegram bot, kept forever · D-25 standard onboarding preset, per-person deviation · D-26
plan photos before schema · D-27 wide mood layer, compact, her own damping · D-28 merge old
banks into new bank, spelling-tolerant · D-29 sync pass · D-30 budget and hops learned ·
D-31 clone's own diary · D-32 used-references in both repos · D-33 photo plan · D-34
embedding by benchmark · D-35 AuraFace · D-36 screenshot OCR private only · D-37 own photo
pipeline, Syncthing intake · D-38 every candidate in specs with a test · D-39 clean-context
replies · D-40 per-person style + circles · D-41 elicitation exercises · D-42 never import
channels or chats she never wrote in · D-43 bot chats kept, clone bots speak as clone · D-44
Claude may use her own memories, never other people's data · D-45 questions about others ok
if pseudonymized · D-46 replaced · D-47 clone output = detachable layer in `alice` · D-48
Glyd primary inference · D-49 differing periods, learned weight · D-50 private = locked
layer inside `alice`.
