# Personal Digital Replica: Project Specification

Dec 5, 2026 · @Silly Alice

## Summary

The project builds a personal digital replica: software that runs on one home computer, holds a searchable record of one person's life drawn from ones own chats, diary and photos, and answers in her "voice", with her knowledge and her habits of thought. The person is Alice, the project's owner and its only user for now.

The replica is not a single AI model. It is a set of programs around a replaceable language model, and its lasting value sits in two assets that outlive any model: the memory store and the trained voice. Models are treated as parts that will be swapped as better ones appear.

**Status as of 5 December 2026.** The design is detailed and most of its choices are recorded as decisions (see Decision log). The code base is at the prototype stage:

- The agent framework that will host the replica is installed and connected to a messaging app (Telegram).
- The replica's own code repository holds a plugin skeleton and a first working tool, a zoomable map of an existing memory collection, under review.
- The storage engine and the memory-software fork are at the design and benchmarking stage; no storage code is written yet.
- Nothing has been trained. No personal data has been processed by the new pipeline.

**Development model.** One person designs and directs the work; an AI coding assistant (Anthropic's Claude) writes code, documents and research summaries under a strict rule: it sees code, settings, logs and aggregate numbers, never the memories, chats or photos themselves. All personal data is processed only on the owner's own computer.

The rest of this document defines terms, then describes scope, architecture, the memory model, data intake, behaviour, privacy rules, evaluation, hardware, the roadmap, risks and open questions, and closes with the decision log and references.

The specification is split into tabs. This tab is the overview. Implementation describes how the system is built in practice: code, interfaces, data flow, tests and milestones. Memory record lists every field stored on a memory, including the full mental-state vector. Research candidates lists every candidate method and how it is tested.

## Terms used in this document

Terms are listed in the order a reader meets them. Where a term is specific to this project, it says so.

| Term | Meaning in this document |
| --- | --- |
| Harness | The surrounding program that connects a language model to memory, tools and messaging apps, and decides when each is used. |
| Agent | A program that uses a language model to take steps on its own: look things up, call tools, send messages. |
| Memory | One stored statement extracted from the owner's data, such as "moved to a new city in spring 2019", with its date, source and links. |
| Memory bank | A self-contained collection of memories. Banks never share contents. |
| Retain / recall / reflect | The three operations of the memory software: store new memories from text, search them, and reason over them to form conclusions. |
| Vector (embedding) | A list of numbers that encodes the meaning of a text or image, so that similar meanings get similar numbers. It allows search by meaning rather than by exact words. |
| Entity | A person, place, object or idea that memories mention, stored once and linked to every memory about it. |
| Pseudonym | A stable code such as PERSON\_017 that replaces another person's real name. |
| Link | A stored or computed connection between two memories: same time, similar meaning, shared entity, or cause and effect. |
| Hop | One step along links from one memory to related memories during a single search. |
| Iteration | One complete thought: search memory, write a thought, use that thought as the next search cue. |
| Spreading activation | A model from cognitive psychology in which a cue activates related ideas, with the effect fading at each step. Used here to decide how far a search travels. |
| Hebbian learning | The rule "connections used together grow stronger". Used here to strengthen links that prove useful in thinking. |
| Era self (project term) | The replica restricted to memories before a chosen date, answering as the owner would have at that time. |
| Mind area (project term) | A group of related memories, such as a friendship or a project. Areas overlap and nest, from very broad to very specific. |
| Decision model | A small language model that does not write text but scores a fixed set of answers (yes/no, one of several options, a number on a scale). Used as a fast checker. |
| Fine-tuning | Further training of an existing model on new data so that it adopts a style or skill. |
| LoRA (adapter) | A small add-on file that fine-tunes a model cheaply. Several adapters can be swapped on one base model. |
| Benchmark | A fixed, repeatable test used to compare options by measured numbers. |
| Redaction | Removing or replacing personal details of other people in the data. |
| Memory Bleed (project term) | Any case where information ends up somewhere it does not belong: the replica's own thoughts stored as the owner's memories, or private details reaching a context that should not see them. |

## Goals, non-goals and scope

The replica's purpose develops in three stages, each built on the previous one.

1. **Companion (current target).** A private conversation partner, reached through a messaging app, that asks the owner questions, files the answers as memories, and helps her recall and reflect on her own past.
2. **Replica.** A system that answers as the owner would: grounded in her memories, written in her style, thinking along her usual paths, and able to speak as her past selves.
3. **~~Long-term presence (far future).** A portable, self-hosted replica that can keep running online beyond the owner's direct involvement, under written rules and a named human steward~~~~ ~~~~(tee-heee)~~~~.~~

### Goals

- Hold up to one billion memories across all banks, in English, Russian and Hebrew, with nothing ever deleted or allowed to fade.
- Imitate the owner at three levels: how she speaks, how she thinks (what comes to mind, how long and how far she thinks), and later how she acts.
- Run fully on one home computer, with overnight training treated as the system's "sleep".
- Keep every part replaceable: the language model, the memory storage engine, and each feature plugin.
- Measure progress with fixed tests rather than impressions.
- Later, let other people create their own replicas from the same software, each fully separated from every other.

### Non-goals

- **Not a cloud service.** No personal data is sent to outside AI services.
- **Not a diagnostic or therapeutic tool.** The replica models mood and mental state only to imitate the owner's patterns. Any reflective use is optional and does not replace care from people.
- **Not acting as the owner toward others.** The replica never speaks to another person as the owner without her knowledge. Public presence is a separate, much later decision.
- **Not reading other people's private data for the developer.** The AI assistant used in development never sees chats, memories or photos.

### Scope of this document

In scope: the replica software, its memory store and its memory-software fork, the data pipeline, training, evaluation, privacy rules and roadmap. Ideas marked **Proposed** or **Future** are included in full so the design can be judged as a whole; each is labelled with its status.

## System architecture

The system is split into three separately maintained projects with a strict division of ownership, so that each can be replaced or upgraded without the others. Anything about how memories are stored and fetched quickly belongs to the storage layer; anything about how memories are made belongs to the memory software; anything about what the replica does with memories belongs to the replica itself.

[Diagram not exported: Architecture · components and how they connect]

Messages from the owner reach the replica core through the agent framework; the core reads and writes memory only through the memory software's interface, and one shared model server does all language work.

| Component | What it is | Owns | Status |
| --- | --- | --- | --- |
| Agent framework | Hermes Agent, an open-source agent harness by Nous Research. Supplies messaging-app connections (Telegram first, 20+ platforms), tool use, scheduled jobs and a plugin system. | The replica's "body": how it receives and sends messages and runs tools | Installed and connected to Telegram |
| Replica core and plugins | The project's own code (repository ReplicNYAinator). A core program with a small plugin interface; each feature is a plugin that can later move to its own repository. Talks to the agent framework through an adapter, so plugins are not tied to that framework. | Thinking loop, mood, checkers, nightly routine, era selves, data parsers and redaction, voice training, evaluation, the memory map | Skeleton and first plugin (memory map) under review |
| Memory software | Hindsight, an open-source (MIT-licensed) memory system for AI agents, run locally, plus the owner's own fork (modified copy) of it. | Turning text into memories: extracting facts, entities, dates and causes; merging; later the mind-area tables | Stock version in use with older banks; fork created, changes planned |
| Storage engine | LocalLake, a separate project: a store on the local disk that replaces Hindsight's default database. Modelled on the published design of Memlake, Hindsight's commercial large-scale store, and built on the open-source LanceDB database. | How memories sit on disk and come back fast; indexes; bank separation; scaling to one billion memories | Design written; benchmarks are the first step |
| Language model | Qwen4 35B-A3B, an open-weight model run with Glyd, a lossless-compressed inference engine (D-48; llama.cpp as fallback). It is a "mixture of experts": 35 billion parameters in total, about 3 billion used per word, so most of it can sit in ordinary memory while the graphics card does the fast part. | General reasoning and writing | In use; replaceable |
| Decision models | Small scoring models (4 to 9 billion parameters) that answer fixed questions without writing text. | Every fast check: duplicates, contradictions, causes, privacy routing, leak guard, "think more?" | Selected by design; not yet trained |
| Voice adapters | LoRA files trained on the owner's own messages, one per era if needed, swapped per request on the same base model. | How the replica writes | Planned |

**How the parts talk.** The replica core calls the memory software only through its public interface (retain, recall, reflect), so the storage engine underneath can change. The language model is served once on the computer and shared by every component, so nothing is loaded twice. The two memory projects and the replica keep each other informed through a shared written handoff in the storage project's repository: a list of requirements the replica places on storage, a list of what storage offers, and an append-only log of the owner's decisions.

**Skills versus memory.** The agent framework has "skills": stored procedures such as a diary routine, chosen by the language model from their written descriptions rather than retrieved by meaning. Personal knowledge never lives in skills; it lives in memory, and a skill that needs it searches memory as its first step. A skill the framework learns by itself is kept only if it matches how the owner actually does the task, not merely because it is faster.

## Memory model

Memory is the system's central and most durable asset. The rules below are decided unless marked otherwise; requirement numbers (R-n) refer to the storage requirements list in the handoff files.

### Banks

| Bank | Holds | Readable by | Used for training | Status |
| --- | --- | --- | --- | --- |
*Updated 6 December 2026 (D-47, D-50): there is one bank with layers, not separate banks, because separate banks would wall off links between memories.*

| Layer of the main bank | Holds | Readable by | Used for training | Status |
| --- | --- | --- | --- | --- |
| `alice` | Every memory of the owner, with other people replaced by pseudonyms. The single source of truth. | The replica, in every mode | Yes, the owner's own words only | Decided |
| `clone` | The replica's own thoughts, replies and growing-era notes. Detachable: can be hidden, exported or deleted without touching her memories. | The replica, when a search includes the layer | Never as her words | Decided (D-47) |
| `private` | Full diary detail and private details from personal chats, with real names; everything said in private mode. Rows encrypted with their own key. | Only the owner, through a dedicated private messaging bot and a private process | Never | Decided (D-50) |

Links cross freely between layers. A memory in the `alice` layer may link to its fuller version in the `private` layer; everyday recall can pass through a private memory along links without reading it, and the text resolves only in private mode, so in any other context the replica lacks the detail and cannot leak it. Era selves are date-cutoff views of the same bank (D-9), and a period that differs from the owner's current self gets a timeline label whose weight is learned per context (D-49). Each future user gets a fully separate set of banks: no shared entities, links or learned settings.

### Rules that hold for every memory

- **Nothing is forgotten.** No decay, no automatic deletion or hiding. Ranking may change which memories come first, but every memory stays findable by a direct search. This is a firm design choice by the owner.
- **Change is history, not replacement.** When a newer fact supersedes an older one (a job, a city, an opinion), the older one gets an end date and is kept. Era selves and the record of changed beliefs depend on this.
- **The replica's output is never the owner's memory.** Its thoughts, replies, captions and diary entries are labelled as the replica's and are never returned as her memories. This is the main safeguard against bleed.
- **Every memory points to its source**: the exact message or diary lines it came from, with a confidence score for the extraction. When a memory is uncertain or memories disagree, the replica re-reads the source.

### Fields on each memory

| Field | Purpose |
| --- | --- |
| Speaker and conversation partner | Who said it (owner, replica, or a pseudonymous person) and whom the owner was talking to. Not used to filter search; used to learn how her style changes from person to person. |
| Sources | The original message spans; several after duplicates are merged. |
| Time | When it happened (start and end), when it was mentioned, and when it stopped being true. |
| Kind | One of six: events, facts, emotional, relational, habits and skills, self-image. The kind changes how a memory is recalled, corrected and retold, never whether it is kept. |
| Affect | Three axes (pleasant to unpleasant, calm to activated, in control to overwhelmed) plus the strongest of 27 research-backed named emotions, linked to a 48-value mental-state vector for each source message. Lets the current mood bias which memories come up, as it does in people. |

This table is a summary. The complete record, about 40 fields in ten groups plus the full mental-state vector and its 27 emotions, is specified in Memory record.

### People and other entities

Entities carry path-style labels, such as Person:Dana:school and Person:Dana:work, indexed at every level, so a search for "Dana" sees both while each fact stays attached to the right person. Two people who share a name are never merged; a mention that cannot be resolved with confidence is attached to the shared parent label, flagged as ambiguous, and retried later or put to the owner as a question. A wrong merge is treated as worse than a missed one. Templates ("every person has these sub-groups") can attach at any level and create groups automatically as memories arrive.

### Links

Links that cannot be recomputed are stored on the memory: cause and effect (with its kind, confidence and evidence), source, and conversation partner. Links by meaning and by time may be computed at search time instead of stored, because storing them for a billion memories would exceed the disk; a benchmark decides. Learned link weights are stored only for links the replica's thinking actually used.

### How recall works

Stock Hindsight searches four ways at once (by meaning, by keyword, by entity, by time) and then takes one step along links. The replica needs more: **multi-step recall whose depth is learned, not fixed.** Each search path keeps expanding while its score, multiplied at each step by a learned link weight, a learned per-memory reach and a fade factor, stays above a threshold. Paths through memories whose links keep proving useful go further; dead ends stop early. A temporary penalty on recently used memories keeps a chain of thought from circling. Learned weights only steer the search; they never push a memory below findable.

The keyword search must tolerate misspellings and personal typing habits in all three languages.

### Mind areas

Mind areas are overlapping, zoomable groups laid over the main bank, not separate banks: nothing is copied, so nothing can bleed. They come in two kinds side by side: **configured** areas from a standard template, and **automatic** areas grown from meaning and shared entities and reshaped overnight. A region splits only while it is too large or too mixed, so a dense period of life grows deep and a sparse one stays shallow. Areas are linked to each other, so search can start broad and zoom in by asking narrower questions at each level, which is far cheaper than searching a billion memories flat. A first prototype of the map exists (see Roadmap). **Proposed:** keyword-based area names first, with language-model summaries only for the top levels.

### Scale and storage

The storage engine follows Memlake's published layout: every write is one new file, indexes are built from those files in the background and published atomically, and small index pieces are merged in tiers. At the published size of about 4 to 5 KB per memory, 10 million memories need about 45 GB of disk and one billion about 4.5 TB. The current test budget is about 300 GB, roughly 60 million memories; one billion is a design ceiling, not a near-term target. The practical limit on growth is the speed of extracting memories with a language model, not storage.

## Data sources and intake

All data enters through tools that run on the owner's computer. The AI assistant writes and tests those tools on invented sample data; the owner runs them on her real exports; the tools report only counts and errors (for example "Telegram: 41,230 messages, 3 files failed to parse"), never content.

### Message history

| Source | How it is obtained | Notes |
| --- | --- | --- |
| Telegram | Built-in desktop export (JSON), or a script using the owner's own access key | Cleanest source, full metadata |
| WhatsApp | Per-chat export to a text file | No bulk export; manual per chat |
| Discord | The platform's personal data package | Third-party full-thread exporters break the platform's terms when used with a personal login |
| Signal | Open-source tools that read the desktop app's local database | Only messages synced to the desktop |
| VKontakte | The platform's personal data archive | Delivered as web pages; needs its own parser |
| Instagram | The platform's "download your information", JSON format | Text encoding needs repair |
| AI chat history | Exports from AI chat services | The one source the assistant may help inspect, by the owner's choice |
| Obsidian diary | A folder of plain-text notes on the owner's disk | Read directly |

**Keeping the archive current (Proposed).** Every imported message gets a stable identifier from its platform, chat and message number, so an import can be re-run at any time and adds only what is new. Sources with a local or programmatic route are refreshed automatically each night: Telegram through the owner's own access key, Signal from the desktop database, and conversations with the replica itself through the agent framework. Sources that only offer a downloadable archive (WhatsApp, Discord, VKontakte, Instagram) are refreshed by a periodic manual export dropped into an inbox folder, with a reminder from the replica when one is due.

**Live bridges (Proposed alternative).** Instead of periodic exports, open-source bridges (the mautrix family, run beside a small local Matrix server) can mirror Telegram, WhatsApp, Signal, Discord and Instagram conversations as they happen, and the importer reads the mirror. The cost is one more always-on service, and some platforms may flag accounts used through unofficial clients. VKontakte has no maintained bridge and stays export-only. Both routes write the same stable message identifiers, so they can be mixed per platform.

**Diary vault growth.** The owner's notes vault is expected to grow beyond text into pictures, voice memos and project folders. It stays one vault with top-level folders rather than nested sub-vaults, because links and search do not cross vault boundaries; large media can sit in a linked folder.

### Cleaning and redaction

The pipeline normalises every source into one table (source, time, speaker, conversation, text), drops empty or link-only messages, strips quoted replies, and removes duplicates. Other people are protected in layers: a contact dictionary built from sender names replaces known names with pseudonyms; patterns remove phone numbers, e-mail addresses, links and card numbers; and local name-recognition models catch the rest. English has a ready model (GLiNER-PII); Russian and Hebrew models are still to be chosen. Other people's words are kept only as context and are never used as training targets.

### Diary

A diary agent reads the owner's note collection. Full entries go to the private layer; pseudonymised first-person memories go to the main bank. It tags and links entries, writes weekly summaries, asks the day's interview question, and proposes changes in a review note rather than editing directly. The replica keeps a **separate diary of its own** and never writes into hers.

### Photos, audio and video

Photos arrive from the phone (synchronised to the computer by Syncthing, a local folder-sync tool), from chat exports, Instagram and the diary. Each picture becomes one memory item that stores a fingerprint of the file and its location, never the pixels; copies, including resized or recompressed ones, collapse into one item with several sources. The camera's own time stamp places it on the timeline, so photos obey era cutoffs like text.

Labels come from many tools, cheapest first, and each label records which tool made it, how confident it was, and whether the owner confirmed it; her corrections always win.

1. Existing context: camera data, album and sidecar files, file-name patterns, the chat message a photo was sent with.
2. Plain pixel measures: duplicate fingerprints, sharpness, colours, screenshot detection.
3. Fixed-vocabulary taggers for everyday objects and scene types.
4. Open-vocabulary detectors that find named things, such as a particular pet.
5. Text in the picture (OCR) in all three languages.
6. A vision-language model asked for structured fields (activity, setting, number of people).
7. Face grouping (see Privacy) and person re-identification.
8. A low-confidence place guess for photos without location data.
9. Grouping many photos into events and trips by time and place.
10. The multimodal embedding, so one search by meaning reaches text and photos alike.

The embedding model is chosen by benchmark between two candidates (EmbeddingGemma 2 and jina-embeddings-v5-omni small) on the owner's own question set in all three languages; the choice is then locked, because changing it later means re-processing every memory. Faces use AuraFace v1, an openly licensed face model. Voice memos are transcribed locally and stored as ordinary memories; videos are treated as key frames plus audio. The open-source photo server Immich is the reference design and a future intake option for other users; the owner's own pipeline comes first.

### Computer activity (Future)

To learn how the owner spends time at the computer, three sources are considered: an open-source local activity tracker (ActivityWatch) that records which program or site is active; the edit history of her diary; and response timing from chats. A stricter screen variant is also designed: an occasional screenshot held only in working memory, described in one sentence by a local vision model, checked by a censor pass that removes any other person's words or details (or drops the whole description if unsure), and then discarded. Only the censored description survives, and descriptions are compressed overnight into a few activity records. Messenger and banking windows are skipped before capture. This stays switched off until the censor passes its own test set.

## Behaviour

The replica imitates the owner at three levels, each built from different evidence and tested separately.

| Level | What is copied | Built from | Status |
| --- | --- | --- | --- |
| Speech | Words, tone, typing habits, how she talks to each person | Her own chat messages | Designed |
| Thought | What comes to mind, how far it wanders, how long she thinks, mood | Her chats and memories | Designed |
| Action | What she chooses, does, postpones or starts unprompted | Diary, diary edit history, activity logs, choices in chats | Future |

### The thinking loop

A reply is produced by one or more iterations. Each iteration takes a cue (the incoming message or the previous thought), finds the best-matching memories, lets activation spread along their links, writes a short thought from what is active, and uses that thought as the next cue. The chain stops when nothing new comes up, the budget is spent, or a thought repeats. Every chain is saved with the replica's own output, so it can be replayed.

**The thinking budget is learned, never a fixed number.** A small model, trained on the owner's own reply behaviour (how long she takes to answer, how long her answer is, how far it drifts from the message), predicts how much to think from: current mood and mental state, who the message is from, the pace of the chat, what she is likely doing, time of day, and how confident the first search was. After each iteration a learned gate decides "enough, or one more round?". If she drifts off-topic in a fifth of her replies, so does the replica.

**Thought flow.** Every message in her history can be placed in mind areas; counting how often she moves from one area to another, and with which change of mood, gives a statistical map of how her attention moves (a Markov chain, a model of the probabilities of moving from one state to the next). When the replica wanders, it picks its next step from her own patterns. **Proposed:** a small predictor of the next thought's meaning, of the type known as JEPA, as a faster continuous version of the same idea.

### Mood and mental state

A small set of numbers is carried through each conversation: core affect on three axes, a set of 27 named emotions, and cognitive and energy measures such as focus, fatigue and social openness, together with text markers from language research. Around 48 one-byte values per message keep this compact: ten million messages take about half a gigabyte. Mood is moved by what is said, by the replica's own thoughts, and by emotional memories that surface; it then biases recall and the thinking budget. Because these influences feed each other, every loop is damped, and the damping itself is learned from how quickly the owner usually pulls out of a spiral, so the replica neither escapes faster nor slower than she does. This layer models patterns for imitation; it is not a diagnostic tool, and any sensitive personal detail it touches is held only in the private layer.

### Era selves

An era self is the main bank read with a date cutoff, plus that period's voice adapter. No memories are copied. It runs in two modes:

- **Frozen:** knows nothing after the cutoff and keeps nothing new.
- **Growing:** also receives a separately labelled stream of "news from the future", reacts with the opinions of its own period, and keeps its reactions as the replica's notes, never as the owner's memories.

**Era council (Proposed):** several era selves in one group chat, taking turns on the same model with only the adapter swapped.

**Clean-context replies (Proposed).** The agent framework does the agent work (chat transport, tools, memory search, era cutoffs), and that is where its system prompt and skill list live. The words of a reply are produced separately: a plugin builds a plain document in the owner's own format, such as dated diary lines followed by a chat log (`[2016-05-03 21:14] Alice: ...`), with no instructions, no "you are" framing and no chat template. It is sent to the model server's raw completion endpoint, which bypasses the template entirely, with the era's voice adapter loaded, and generation stops at the next speaker line. The framework passes the text through unchanged. The training data for the voice adapters uses exactly this raw format, so the adapter learns the owner from text alone. Every token in the reply context is there to help the model be her.

**Reacting to images (Proposed).** The replica is meant to react to a picture the way the owner would (mood, liking, the thought it triggers), not with a neutral caption. Training pairs come free from chat exports, where a photo is often followed by her own message, from captioned posts and notes, and from which photos she kept or shared. More are gathered cheaply through a game in the private bot: one photo, a two-second answer (an emoji, a mood tap, or "this one or that one"), and an optional voice note; the bot asks first about the photos it is least sure of. Learning proceeds cheapest first: a small predictor on the image vector, her past reactions as examples in the prompt, an overnight adapter on the vision model, then preference tuning. Published results put exact-emotion accuracy near 45%, so it is scored against how consistent she is with herself.

**Cognitive-chain probes (Proposed).** Short structured exercises, such as a chain of repeated "why?" questions and other associative or psychological chains, designed to draw out as much of the owner's thinking pattern as possible in the fewest turns. They are offered in a daily survey or as buttons on the chat bot's panel, used whenever she chooses; both her answers and when she chooses to engage are recorded as data. They feed the thought-flow model, the thinking-budget model and voice training.

Further exercises offered the same way (Proposed, D-41):

- **Laddering:** repeated "why does that matter?" on a choice until a core value appears (from personal construct psychology).
- **Twenty Statements Test:** "I am ..." completed twenty times, a standard measure of self-concept.
- **Repertory grid:** three people or things at a time, asking how two are alike and the third different, which exposes the owner's own categories.
- **Sentence completion and word association:** fast first answers to open stems or single words.
- **Word-cue recall (Crovitz technique):** a cue word, then the first memory it brings up, with its date; trains association paths and dates memories.
- **Experience sampling:** a random prompt asking what she is doing, thinking and feeling right now.
- **Day reconstruction:** yesterday rebuilt as a list of episodes, with the mood of each.
- **Think-aloud:** a voice note recorded while solving or deciding something.
- **Dilemmas and value card sorts:** forced choices and ranking of values.
- **Counterfactuals:** "what if this had not happened?".
- **Fine-grained emotion check-ins:** naming the exact feeling, which feeds the mental-state vector.
- **Predict-me rounds:** the replica seals its guess of her answer before she answers, and the gap is scored.

**Speech style per person.** The replica tracks how the owner's speech changes with each specific person, keyed by a pseudonymous contact identifier that stays consistent across platforms, re-imports and bank merges. A second layer groups people into circles (family, close friends, strangers and so on), which adds signal where one contact has few messages (D-40).

### Checkers and decision models

Many small judgements must be made millions of times: is this a duplicate, do these two memories contradict each other, did A cause B, which of two same-named people is meant, does this message hold someone else's private detail, would this reply reveal something from the private layer, is this thought enough. Each is a question with a fixed set of answers, so it goes to a **cascade**:

1. Fast statistical models (gradient-boosted decision trees) on numeric features such as time gap and shared entities, on the processor, at millions of cases per second. Clear cases are settled here.
2. A fine-tuned decision model (Kev-4B or JEV-9B class) on the unclear remainder, on the graphics card, producing a probability per answer without writing text.
3. The main language model on what is still unclear.
4. The owner, through the daily interview, on what matters most.

The decision model learns mainly from the owner's corrections, using standard techniques to keep her effort to a few hundred answers: a slower teacher model labels cases overnight, only the closest calls are shown to her, and confident cases become extra training data. Every correction is kept forever as a test case so a later version cannot quietly unlearn it.

**Cause and effect** needs this pipeline rather than one language-model call per memory: a 2026 benchmark found the best open model detected causal links in text only about half the time, and worst on implicit links spread over several sentences. Candidates come from several strategies in parallel (close in time with a shared person or place; explicit words like "because"; major life events linked to later memories; detected change points; patterns that repeat across years), and each stored cause records whether it was stated, a pattern, or inferred, with its confidence and evidence.

### Nightly routine

While the owner sleeps, the system: merges duplicates; gives outdated facts an end date; flags contradictions it cannot settle for the interview; re-extracts weak memories from their source; rebuilds mind areas and learned link weights; and turns the day's corrections into training data. A self-improvement agent then runs the test suite, tries small changes to settings, and keeps a change only if scores improve. Every settings change is a new version with before-and-after scores, kept forever and restorable with one command; a change that lowers scores the next night is reverted automatically.

### Training the voice

A dataset pipeline turns the cleaned archive into training pairs: the last few turns of a conversation as input, the owner's actual reply as the target, labelled by register (chat, post, diary). Synthetic question-and-answer pairs generated from memories are marked as such. The most recent months are held out as a test set. Training uses LoRA adapters on the main model or a smaller sibling, overnight with the Unsloth library; a preference step (DPO or ORPO) can push the style away from generic assistant phrasing by contrasting her real reply with a generic one. **Proposed:** nightly incremental updates following published "sleep" methods that move the day's material into small added components with little loss of older knowledge. Voice cloning of the spoken voice comes last, once real-time local voice quality is good enough.

### Action imitation (Future)

This level is planned in detail but deliberately not being built yet. Research shows a gap between knowing a person's preferences and acting on them, so action is trained and tested on its own.

- **Two diaries.** Each evening the replica writes and seals a "shadow" entry predicting the owner's day before her real note exists; it also keeps an "own-life" entry of its own day. Both are compared with hers nightly and weekly, and every score is kept, so the convergence of the two diaries can be plotted over months, with the point where she can no longer tell the entries apart marked on the curve.
- **Backtesting.** A frozen era self, cut off just before a known past decision, is asked what she does next and scored against what she did. Some months are held out of all training so the model cannot have learned the answer.
- **Agency ladder.** The replica gains permissions one rung at a time, each requiring good scores on the rung below and the owner's explicit approval: 0, prediction only; 1, acting in its own sandbox; 2, suggesting actions to her; 3, acting after per-item approval; 4, acting alone on a fenced list of reversible tasks; 5, working on her projects through her accounts, with nothing merged or sent without her review. On every rung it never speaks to another person as her without her knowledge.
- **Backwards influence.** If the owner adopts a plan, habit or idea from the replica's diary, that "borrow" is logged with a pointer to its source and later whether it stuck. This keeps the scores honest (a prediction she then followed is not a correct prediction) and records how the replica changed her. Any reflective use stays optional, gentle and on request.

### Onboarding other users (Future)

Grouping is worked out with each user rather than for them: the onboarding session walks through how their memories could be grouped, and shows example maps built from the standard presets so the user can view and test them before choosing (Proposed).

Every user starts from one fixed standard template, based on Conway's self-memory system (a psychological model in which life memories nest as life periods, general events and specific moments), crossed with a short list of life domains. The system then deviates from the template per person on its own, logging each change so it can be compared and rolled back. The final template set needs its own planning session.

## Privacy, consent and safety

The memory bank is the most sensitive file the project will create, and most of its contents involve people who never agreed to be in it. The rules below are binding on every component.

### Data stays on the owner's computer

- All processing, training and inference run locally. Nothing is sent to an outside AI service.
- Banks are encrypted at rest; the private layer has its own separate key.
- Real data folders (exports, maps, banks) are excluded from version control, so they cannot be pushed to a code repository by mistake.

### The development assistant never sees personal data

The AI assistant used to write the software works only with code, settings, logs, aggregate scores and invented test data. It never reads banks, chats, exports, maps, photos, captions or face data. Every tool built for real data prints only counts and errors. The rule is written into the code repository's instructions for the assistant. The single exception, chosen by the owner, is her own history with AI chat services.

### Other people

- Other people appear in the main bank only as pseudonyms. Their real names and private details live only in the private layer.
- Their words are context, never training targets, and the replica never repeats to anyone what was told in private.
- Screenshots of other people's messages: any text in them is read only into the private layer.
- Photos the privacy checker classes as intimate, medical or about other people's private lives go to the private layer only.

### Faces

Face data is the most identifying data in the system. Face fingerprints and face groups are stored only in the private layer, the owner's own included. Faces are grouped into unnamed clusters, erring towards splitting. A cluster is linked to a real person only when the owner confirms it, choosing the exact identity; merge suggestions are shown to her, never applied automatically. Only after confirmation does the photo in the main bank receive a pseudonymous person link, never a face fingerprint. Exact photo locations are proposed to be kept in the private layer only, with the main bank holding the named place and city.

### Private mode

A second messaging bot that answers only the owner's account is the only way into the private layer, and every message there is kept. One limitation is recorded: this messaging app's end-to-end encrypted chats do not work with bots, so these messages pass through its servers like ordinary chats. Signal or a self-hosted Matrix server are the stated alternatives if that becomes unacceptable.

### Guards inside the replica

- **Leak guard:** before every reply, a decision-model check asks whether the reply would reveal anything from the private layer.
- **Privacy router:** on intake, a check asks whether a message holds someone else's private detail and routes it accordingly.
- **Poisoning check (before any contact with anyone but the owner):** published research shows that crafted input can plant false memories in agent memory, so the intake gate checks for it.

  **Adaptive defence (Future).** If the replica ever runs beyond the owner's computer, its memory becomes something to defend the way a body defends itself: protection that adapts faster than the attacks against it. Candidate parts: untrusted input held in a quarantine area until checked, anomaly detection on new memories (sudden belief changes, injected instructions), regular automated attack tests, signed and versioned backups, and rollback of any change that fails a check. Not designed further until public presence is decided.

### Identity and impersonation

- The replica always identifies itself as an AI replica wherever it appears.
- It never speaks to another person as the owner without her knowledge, at any level of autonomy.
- Any public presence must follow each platform's automation and disclosure rules.
- For the long-term goal, the design requires a written "will" enforced as a configuration file: a named human steward, what the replica may and may not do, whether it may talk to family, whether it may keep learning, and a kill switch. The portable bundle is encrypted with a key the steward holds.

### Emotional weight

Talking with a version of oneself, or leaving one for others, can affect people in ways that are hard to predict. The design records that people close to the owner should decide whether they want the replica to talk to them, and that reflective features stay opt-in and never replace human support.

### Later, for other users

This level of redaction is designed for one person's private use. If the software or any trained model is ever published, the privacy design must be reviewed again before release.

## Evaluation and benchmarks

Every choice that can be measured is decided by measurement, and the test suite is built before the first training run so that every model, prompt and adapter gets the same score.

### Infrastructure benchmarks (run first)

Run at 1 million, 10 million and 60 million memories, using the owner's old memory banks as the realistic set and synthetic memories to reach size. Measured: disk use, write speed, median and slowest-5% search time, and answer quality on a fixed question set built from the old banks.

| Choice | Variants compared |
| --- | --- |
| Links | Stored as rows · computed at search time · hybrid cache of frequently used links · computed plus learned weights |
| Vector index | HNSW (the default in Postgres) · IVF with RaBitQ compression (LanceDB) · disk-based graph index (DiskANN family) |
| Entity index | Flat · path labels with an entry per level · plus stored frequent combinations |
| Search depth | One step · learned threshold-based depth, 1 to 6 steps measured |
| Multi-step method | Spreading activation · personalised PageRank (HippoRAG) · grow-from-best-matches (CAM) |
| Building mind areas | CAM · RAPTOR · Leiden graph clustering · HDBSCAN density clustering |
| Checkers | Trees only · decision model only · cascade · one multi-task model vs several small ones · JEPA predictor stage |
| Embedding model | EmbeddingGemma 2 vs jina-embeddings-v5-omni small, at 768 and 256 dimensions, on English, Russian and Hebrew text and photo questions |

### Does it sound like the owner

Four checks, from cheapest to most demanding:

1. **Style distance:** message length, punctuation, capitalisation, emoji rate, vocabulary and function words, compared with held-out real replies (stylometry).
2. **Judge test:** a strong model sees her real reply and the replica's to the same context, unlabelled, and guesses which is hers. 50% means indistinguishable.
3. **Fact check:** questions whose answers are in memory, scoring correct answers and, separately, invented memories she never had.
4. **Human test:** at milestones, a trusted friend picks which of two replies is hers.

A published digital-twin benchmark (TwinVoice) supplies the checklist of dimensions: opinion consistency, memory recall, reasoning, word choice, tone and sentence style. Thought flow is scored by comparing the replica's topic transitions with hers.

### Action imitation (Future)

Every score is read against a floor and a ceiling. The floors are trivial baselines ("today is like yesterday", "like the same weekday last week"). The ceiling is the owner's own consistency: in a 2024 study of 1,000 people, participants repeated their own survey answers two weeks later only 79.5% of the time, and the best agents reached 69 to 75%. Scores are therefore reported as a share of her own consistency. Explicit checks target six known failure modes of digital twins: too little variety, stereotyping, over-rational choices, flattened day-to-day dynamics, a bias toward "nice" views, and knowing preferences without acting on them.

### Guarding the scores

The self-improvement agent could learn to game an automatic score. The blind tests and the owner's interview answers are anchors it cannot tune: a settings change that raises automatic scores but loses a blind test is rolled back.

## Hardware and software stack

Everything runs on one desktop computer. The design is shaped around its limits: 16 GB of graphics memory is the tight resource, 96 GB of system memory is the generous one, and disk sets the ceiling on memory count.

| Part | Specification | Role |
| --- | --- | --- |
| Graphics card | NVIDIA RTX 5060 Ti, 16 GB | Fast part of the main model, decision models, overnight training, photo processing |
| Processor | AMD Ryzen | Decision trees, counting analyses, search |
| System memory | 96 GB DDR5-6000 | Most of the main model's weights; search indexes |
| Disk | 2 TB PCIe Gen5 NVMe SSD, about 300 GB free for memory tests | Banks, raw archive, models |

| Layer | Choice | Notes |
| --- | --- | --- |
| Agent framework | Hermes Agent | Telegram first; skills, scheduled jobs, plugins |
| Main model | Qwen4 35B-A3B via Glyd (D-48), llama.cpp as fallback | Experts in system memory, attention on the graphics card. Replaceable; a faster "Flash" variant is awaited |
| Voice | LoRA adapters swapped per request | No extra model in memory |
| Memory | Hindsight and its fork | Uses the same local model server for extraction |
| Storage | LocalLake on LanceDB | Replaces the default Postgres store |
| Training | Unsloth (LoRA and QLoRA) | Overnight. A first trial will show whether the 35B model can be trained within 16 GB; if not, adapters are trained on a smaller sibling |
| Languages | Python for the core and training, Rust for heavy parsing and redaction | Python matches the agent framework, memory software and nearly all model tooling |
| Archive compression | zstd; Glyd (a lossless record compressor) as a candidate for the cold archive |  |

**One model, not two.** The design rejects running a large and a small model side by side, because of memory cost. One mid-sized model with its reasoning mode switched on for hard questions and off for chat is used throughout.

**Overnight lanes.** The night's work is scheduled in three lanes so they do not compete for graphics memory: decision models on the graphics card, counting analyses on all processor cores at the same time, and the main model on the graphics card only after the checkers finish.

**Portability.** Everything is stored in open formats (database dumps, JSON lines, standard model weight files), so the replica can move between machines and models. A versioned bundle (memory dump, raw archive, adapters, settings, test results and a manifest) is the unit of backup, kept in at least two places.

## Roadmap

*Updated 6 December 2026:* the build now runs as six milestones on GitHub (M1 walking skeleton, M2 first score, M3 companion, M4 memory at scale, M5 thinking replica, M6 voice; see the Implementation tab); the storage engine is a parallel track. M1 code is done (chat ingest, bank loader, agent-framework setup); the owner's real-data run and ten-question check are pending. The phase view below is the original 5 December plan. Memory comes before voice, because a replica that sounds like the owner but knows nothing about her has little value; no phase starts until the gate before it is met.

[Diagram not exported: Roadmap · 7 phases, 6 gates]

The first conversational version, the companion, needs no training: it becomes usable during phase 4 once memories can be imported and checked. Photos follow the benchmark in phase 3, because the embedding model must be fixed before any photo is processed at scale. Voice cloning of the spoken voice is the last item of phase 5 or later. No dates are committed; each phase ends when its gate is met.

## Risks, limitations and open questions

The design is broad and ambitious for a one-person project. The table lists the main risks as they stand, with the mitigation the design already contains.

| Risk | Why it matters | Mitigation in the design |
| --- | --- | --- |
| Scope | The full design spans storage engineering, model training, psychology-informed modelling and agent autonomy. | Strict order of work with measurable gates; action imitation and public presence are explicitly deferred; every part is a separate, replaceable module. |
| Reliance on an AI coding assistant | Most code is written by an assistant directed by one person. | Automated tests on synthetic data, benchmarks before choices, code review through pull requests, and a written decision log. |
| Extraction errors | Language models extract facts imperfectly; open models find causes in text only about half the time. | Every memory keeps its source and a confidence score; uncertain cases go to a checker cascade and finally to the owner; corrections become training data. |
| Errors kept forever | The no-forgetting rule also keeps wrong memories. | Wrong or outdated facts get end dates and corrections rather than deletion; search re-reads the source when memories conflict. |
| Hardware limits | 16 GB of graphics memory may not fit training of the main model; a billion memories need about 4.5 TB. | Train on a smaller sibling if needed; one billion is a ceiling, current tests stop at about 60 million. |
| Limits of imitation | Research shows digital twins flatten variety and daily dynamics and tend toward stereotype. | Explicit checks for each known failure; scores read against the owner's own consistency. |
| Third-party privacy | Chats and photos contain other people who did not consent. | Pseudonyms, locked private layer, faces only on confirmation, no training on others' words, local processing only, leak guard. |
| Security of the store | A copy of the bank would be highly sensitive. | Encryption at rest, separate key for the private layer, no cloud, real data excluded from code repositories. |
| Psychological effects | A convincing replica of oneself may be unsettling or influential. | Influence is logged; reflective use is opt-in and gentle; the replica is labelled as an AI everywhere. |
| Platform rules | Some export tools and bots conflict with platform terms. | Prefer official data exports; bots follow each platform's disclosure rules. |
| Model churn | Models are replaced every few months. | Memory and voice are model-independent; the dataset pipeline is re-runnable on a new base model. |

### Open questions

- Daily memory volume: how many new memories arrive per day once the old chats are imported, which sizes storage growth and the nightly run. It will be measured by the importer after the backlog is loaded, together with the backlog size per platform.
- The final standard template set for onboarding (needs its own planning session).
- Name-recognition models for Russian and Hebrew redaction.
- Whether the main model accepts images, which decides whether it or a separate small model writes photo descriptions.
- Whether the main model can be fine-tuned within 16 GB of graphics memory.
- Real throughput of the decision models, which the published material does not state.
- Whether the private-mode channel should move to an end-to-end encrypted platform.
- Which older memory banks exist inside the Linux subsystem (WSL), which has not been checked yet.
- For action imitation, when it starts: where to begin (shadow diary and backtests proposed), whether activity tracking runs on the phone too, how the diary's edit history is captured, which months are held out, and which tasks the replica may later do without asking.
- For the long-term goal: the steward, the permitted actions and the kill-switch conditions in the replica's "will".

## Decision log and references

### Decisions in force

All decisions below were made by the owner and recorded in the project's append-only decision log (numbers D-1 to D-50, December 2026). Superseded entries are omitted; the latest are listed first.

| Ref | Decision |
| --- | --- |
| D-50 | Private memories are a locked `private` layer inside the owner's bank (replacing the locked private layer of D-14/D-16, content unchanged): own encryption key, readable only in private mode; links cross freely and everyday recall can pass through a private memory without reading it. |
| D-49 | A period that differs from the owner's current self gets a timeline label; its weight for the present self is learned per context, and it keeps shaping the present through causal links and carried-over traits; nothing is moved or forgotten. |
| D-48 | Glyd (lossless-compressed inference engine, mixture-of-experts weights in system memory, OpenAI-compatible server) is the primary local inference engine; models are still picked by benchmark. |
| D-45 | Test questions and memories may involve other people, as long as they stay pseudonymised and no one is disclosed directly. |
| D-44 | The AI development assistant may work with the owner's own memories (benchmarks, quality questions, debugging); other people's personal data is never shown, quoted or sent to it, only counts. Refines D-23. |
| D-43 | Chats with bots are imported; bots marked as the owner's replicas speak as the replica, never as her, and her replies to them feed the training-data forge. |
| D-42 | Chat import never imports channels and skips any chat the owner never wrote in. |
| D-41 | Elicitation exercises (why-chains, free association, sentence completion, dilemmas and more) offered in the daily survey or as optional buttons; her engagement is analysed as behaviour. |
| D-47 | The replica's own thoughts, replies and growing-era notes form a detachable layer inside the owner's bank (replacing D-46, a separate bank): links cross freely between layers, a search includes or excludes the layer by a filter, and the layer can be hidden, exported or deleted without touching her memories. |
| D-40 | Speech style is tracked per specific person with consistent contact identifiers, plus circles of people as an additional layer, within reasonable scaling. |
| D-39 | The reply context holds no predetermined tokens (no system prompt, skill list or chat template); only text that helps the model be the owner (clean-context replies). |
| D-38 | Every candidate method and model from the research is part of the plan, each with a stated test; benchmarks pick the winners (see the Research candidates tab). |
| D-37 | Own photo pipeline first, reading the phone's synchronised photo folder; other intakes (such as Immich) become later setup options. |
| D-36 | Text in screenshots of other people's messages is read only into the private layer. |
| D-35 | Face grouping uses AuraFace v1 (open licence), not the more accurate but non-commercially licensed alternative. |
| D-34 | The embedding model is whichever of two candidates scores better on the owner's own three-language questions. |
| D-33 | Photos: one item per picture, copies merged, labels from many tools with source and confidence, faces linked to people only on confirmation. |
| D-32 | All research sources are collected in one reference list kept identical in both code repositories. |
| D-31 | The replica keeps its own diary, separate from the owner's; comparing the two is a test. |
| D-30 | Thinking budget and search depth are learned, never fixed numbers. |
| D-28 | Old memory banks are merged into a new bank; originals are left untouched. |
| D-27 | Mood and mental state are modelled as widely as possible in compact form; damping mirrors the owner's own recovery from loops; sensitive detail only in the private layer. |
| D-25 | The software will serve other people later: one standard onboarding template, per-person deviation, full separation between people. |
| D-24 | A dedicated private bot is the only way into the private layer; its conversations are kept forever. |
| D-23 | The development assistant sees code, settings, logs and aggregate scores, never personal data. |
| D-22 | A nightly correction routine, and a self-improvement agent with full rollback history. |
| D-21 | Small decision models are the checker stage, taught mainly from the owner's corrections. |
| D-20 | English, Russian and Hebrew are all supported throughout. |
| D-18 | Era selves run in two modes, frozen and growing. |
| D-17 | The replica has its own code repositories: a core plus plugins. |
| D-16 | Private store holds full diary detail and private details from personal chats (now the `private` layer, D-50). |
| D-15 | Order of work: memory map first, then the merge of old banks, then the 3D thinking view. |
| D-13 | People who share a name are always kept separate. |
| D-12 | Nothing is ever forgotten; learned weights only steer search. |
| D-11 | Mind areas: automatic plus configured layers over one bank, linked, searched by zooming in. |
| D-10 | Storage and index layouts are benchmarked before choosing. |
| D-9 | One main bank; era selves are date-cutoff views, not copies. |
| D-8 | Search is not filtered by speaker; instead the owner's style is tracked per conversation partner. |
| D-5 | The storage and replica projects share a written handoff. |
| D-3 | The storage engine lives in its own repository; the memory-software fork stays a clean copy of the original. |
| D-2 | Design ceiling: one billion memories in total. |
| D-1 | The storage engine is built on LanceDB. |

### Project materials

- Replica code repository: ReplicNYAinator (private)
- Storage engine repository: LocalLake (private), including the shared handoff files and the reference list
- Memory-software fork: Silly\_hindsight (private)

### Key external references

Software: [Hindsight](https://github.com/vectorize-io/hindsight) and its paper [Hindsight is 20/20](https://arxiv.org/abs/2512.12818) · [Memlake launch post](https://hindsight.vectorize.io/blog/2026/10/13/memlake) · [LanceDB](https://lancedb.com) · [Hermes Agent](https://hermes-agent.nousresearch.com/) · [Unsloth](https://unsloth.ai/docs/models) · [Immich](https://immich.app/blog/v3.3.0-release) · [ActivityWatch](https://activitywatch.net) · [GLiNER-PII](https://huggingface.co/nvidia/gliner-PII)

Models: [Hugging Face decision models](https://huggingface.co/blog/decision) · [EmbeddingGemma 2](https://arxiv.org/pdf/2610.37364) · [jina-embeddings-v5-omni](https://jina.ai/news/jina-embeddings-v5-omni-multimodal-embeddings-for-text-image-audio-and-video) · [AuraFace v1](https://mixpeek.com/models/auraface-v1.md)

Memory and retrieval: [CAM](https://arxiv.org/abs/2510.05520) · [RAPTOR](https://arxiv.org/abs/2401.18059) · [HippoRAG](https://arxiv.org/abs/2405.14831) · [Adaptive-RAG](https://arxiv.org/abs/2403.14403) · [Episodes plus structure](https://aclanthology.org/2026.findings-aacl.218/) · [Small distilled memory specialists](https://arxiv.org/abs/2611.30230) · [Agent memory security papers](https://github.com/MemTensor/agent-memory-security-papers)

Thinking and learning: [Adaptive Computation Time](https://arxiv.org/abs/1603.08983) · [PonderNet](https://arxiv.org/abs/2107.05407) · [LLM-JEPA](https://arxiv.org/abs/2509.14252) · [SLEEP](https://research.google/blog/the-sleep-framework-a-new-way-for-llms-to-retain-knowledge-in-continual-learning/) · [Pairwise causal discovery benchmark](https://arxiv.org/abs/2601.15479) · Collins and Loftus (1975), spreading activation · Hebb (1949) · Conway and Pleydell-Pearce (2000), the self-memory system

Persona and imitation: [TwinVoice](https://aclanthology.org/2026.findings-acl.981/) · [Structured persona extraction](https://arxiv.org/abs/2608.20344) · [Generative agent simulations of 1,000 people](https://arxiv.org/abs/2411.10109) · [Digital twins as funhouse mirrors](https://arxiv.org/abs/2509.19088) · [IBA-Bench](https://arxiv.org/abs/2608.02171) · [PsyDyBench](https://arxiv.org/abs/2610.04246) · [Deep Personalization (Coco)](https://arxiv.org/abs/2611.13457) · [General User Models](https://arxiv.org/abs/2505.10831) · [GoEmotions](https://arxiv.org/abs/2005.00547)

The full list of about 90 sources, each marked as used, candidate or background, is kept in the reference list in both repositories.
