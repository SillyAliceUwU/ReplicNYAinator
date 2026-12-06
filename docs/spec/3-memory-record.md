# Memory record reference

A memory carries about 40 fields in ten groups. The stock memory software already supplies the first few; the rest are this project's requirements (R-n, decided) or proposals. Nothing in this record is ever deleted: fields are added or end-dated, and every change is versioned. Status key: Stock = provided by the unmodified memory software today. Decided = a requirement agreed with the owner. Proposed = a design suggestion, final once a benchmark or review confirms it.

## Fields on every memory

### Identity and content

| Field | Type | Meaning | Status |
| --- | --- | --- | --- |
| memory_id | id | Unique, permanent identifier | Stock |
| bank | id | The owner's single bank; each person gets their own | Decided (R-1, R-7) |
| layer | enum | `alice` (her memories), `clone` (the replica's thoughts, replies and growing-era notes, detachable) or `private` (locked, own key, readable only in private mode). Links cross layers; recall filters by layer, default `alice` | Decided (D-47, D-50, R-27) |
| period | label | Named timeline period resolvable by occurred time (for a period that differs from her current self); used as a learned recall feature, not only a filter | Decided (D-49) |
| text | text | The memory as a short first-person statement | Stock |
| fact_type | enum | World fact, experience, or observation (a belief consolidated from many memories) | Stock |
| kind | enum | Events, facts, emotional, relational, habits and skills, self-image. Changes how it is recalled, corrected and retold | Decided (R-11) |
| language | enum | English, Russian or Hebrew; mixed allowed | Proposed |
| embedding | vector | Meaning vector from the chosen multimodal model; 768 or 256 numbers, set by benchmark | Decided (R-26f) |
| importance | 0 to 1 | Score from the intake gate ("how worth remembering"); steers ranking only | Proposed |

### Source and confidence

| Field | Type | Meaning | Status |
| --- | --- | --- | --- |
| sources | list | Every raw message span or file it came from (platform, conversation, message ids, character range); several after duplicates merge | Decided (R-9) |
| extraction_confidence | 0 to 1 | How sure the extraction was; low values trigger a re-read of the source | Decided (R-9) |
| extracted_by | text | Model and settings version that produced it, so weak batches can be re-extracted | Proposed |
| derived | enum | none, caption, transcript, OCR; derived text is never the owner's memory | Decided (R- 26c) |
| document, chunk | ids | Link to the stored document and passage | Stock |

### People and entities

| Field | Type | Meaning | Status |
| --- | --- | --- | --- |
| speaker | enum or id | Owner, replica, or a pseudonymous person | Decided (R-8) |
| talking_to | id | Pseudonymous id of the conversation partner; feeds per-person speech style, never a search filter | Decided (R-8) |
| entities | list of ids | People, places, objects, topics, each with a path label such as Person:Dana:school | Stock, extended (R-14) |
| ambiguous | flag | Set when a mention could not be tied to one entity; retried nightly, then asked | Decided (R-15) |
| tags | list | Free labels for filtering within a bank | Stock |

### Time

| Field | Type | Meaning | Status |
| --- | --- | --- | --- |
| occurred_start, occurred_end | time | When it happened | Stock |
| mentioned_at | time | When it was said or written | Stock |
| valid_until | time | When a newer fact superseded it; the old fact stays as history | Decided (R- 10) |
| time_source | enum | For photos: camera clock, chat message, or file date; weaker sources flagged | Decided (R- 26b) |

### Affect (fast fields on the memory itself)

| Field | Type | Meaning | Status |
| --- | --- | --- | --- |
| valence, arousal, dominance | 1 byte each | Pleasant to unpleasant, calm to activated, in control to overwhelmed | Decided (R- 12) |
| top_emotions | 3 × 2 bytes | The three strongest of the 27 named emotions below, each as code and intensity, so search can bias by specific feelings, not only by the three axes | Proposed |
| state_ref | pointer | Link to the full mental-state vectors of its source messages (below) | Proposed |
| owner_reaction | record | For photos: the owner's own valence, arousal, dominance, liking and words, kept apart from the replica's predicted reaction | Idea (R-26l) |

### Privacy routing

| Field | Type | Meaning | Status |
| --- | --- | --- | --- |
| private_pointer | pointer | Link to the fuller version in the private layer; resolves only in private mode. Since D-50 the private memory sits in the same bank, so this is an ordinary link to a locked memory: everyday recall can pass through it without reading it | Decided (R-3, D-50) |
| routing_class | enum | Why it was routed: ordinary, someone else's private detail, screenshot text, sensitive photo | Proposed |

### Replica output (bleed protection)

| Field | Type | Meaning | Status |
| --- | --- | --- | --- |
| speaker = replica | enum | Marks every thought, reply, caption and diary entry of the replica; never returned as the owner's memory | Decided (R-13) |
| era | date | For an era self's notes: the cutoff it spoke from | Decided (R-4, R- 13) |
| chain_id, step | id, number | The thought chain and position it belongs to, so a chain can be replayed | Proposed |
| sealed_hash | hash | For shadow-diary entries: proof the prediction was written before the owner's real entry | Future |

### Learning and organisation

| Field | Type | Meaning | Status |
| --- | --- | --- | --- |
| areas | list of ids | Mind areas it belongs to; many per memory | Decided (R- 25) |
| reach | number | Learned value: how far search may continue through this memory | Decided (R- 19) |
| recall_count, last_recalled | number, time | Usage statistics for learning link weights; never used to hide a memory | Proposed |

### Corrections and influence

| Field | Type | Meaning | Status |
| --- | --- | --- | --- |
| confirmed_by_owner | flag | The owner confirmed or corrected it; outranks every automatic value | Decided (R- 26k) |
| versions | list | Every earlier wording and value, with who changed it and why | Proposed |
| contradicts | list of ids | Open or settled contradictions with other memories | Proposed |
| borrowed_from | pointer | For a habit, plan or idea the owner adopted from the replica's diary: the source entry, and later whether it stuck | Future |

## The mental-state vector

Every message the owner wrote gets a mental-state vector: 48 values of one byte each (0 to 255), estimated from the text and its timing. It is stored on the replica's side, keyed by message, and joined to memories through their sources. Ten million messages need about 480 MB. The layers are decided (D-27); the exact byte layout below is proposed and may change after the first estimator is tested. The vector models the owner's patterns so the replica can think and react the way she does. It is not a diagnostic instrument, and any sensitive context the owner chooses to add is held only in the private layer.

| Bytes | Layer | Values | Research basis |
| --- | --- | --- | --- |
| 0 to 2 | Core affect | Valence (pleasant to unpleasant), arousal (calm to activated), dominance (in control to overwhelmed) | Valence-arousal-dominance model of emotion (Russell and Mehrabian) |
| 3 to 29 | Named emotions | Intensity of each of the 27 emotions listed below | GoEmotions taxonomy (Demszky et al., 2020), built from 58,000 labelled comments |
| 30 | Neutral | How emotionally neutral the message is | GoEmotions neutral label |
| 31 to 37 | Cognitive and energy state | Focus versus scatter, rumination, fatigue, motivation, social openness, irritability, detachment | Language-and-mood research; to be validated against the owner's own corrections |
| 38 to 43 | Text markers | Rate of first-person "I", rate of absolutist words ("always", "never"), hour-of-day bucket, reply-delay bucket, message length against her own norm, topic narrowing | Markers linked to mental states in computational language studies |
| 44 | Confidence | How sure the estimator is about this message |  |
| 45 | Estimator version | Which model produced the vector, so old vectors can be recomputed |  |
| 46 to 47 | Reserved | For layers added later without changing the format |  |

### The 27 named emotions

| Group | Emotions |
| --- | --- |
| Positive | admiration, amusement, approval, caring, desire, excitement, gratitude, joy, love, optimism, pride, relief |
| Negative | anger, annoyance, disappointment, disapproval, disgust, embarrassment, fear, grief, nervousness, remorse, sadness |
| Ambiguous | confusion, curiosity, realization, surprise |

### How the vector is used

Mood state: the replica's own running mood is a vector of the same shape. It moves with what is said, with its own thoughts, and with emotional memories that surface, and drifts back toward a learned baseline. Memories never drift; only mood does. Mood-biased recall: the current mood raises the rank of memories with matching affect and emotions, as mood-congruent memory does in people. Thinking budget: the whole vector is an input to the learned budget model, alongside message weight, sender, chat pace, likely activity, time of day and first-search confidence. Trajectories and damping: a state-space model (a model of a hidden state that changes over time and is seen only through signals) learns how her state usually moves, how long a low lasts, and how quickly she recovers; the replica's damping copies that recovery speed. Daily summaries: one compact summary per day (mean and spread of each value) supports long-range views such as seasonal rhythms and aftermath profiles.

## Other records

### Photo, audio and video items

A photo is a memory of kind photo and carries every field above, plus:

| Field | Meaning | Status |
| --- | --- | --- |
| content_hash | SHA-256 of the file; finds a moved file again | Decided (R-26) |
| perceptual_hash | Fingerprint of how it looks; merges resized and recompressed copies | Decided (R-26a) |
| path | Where the original sits on the owner's disk; pixels are never copied | Decided (R-26) |
| taken_at, time_source | Camera time, else chat time, else file time | Decided (R-26b) |
| place | Named place and city label; exact coordinates only in the private layer | Proposed (R-26e) |
| caption | Short description written by a local vision model; marked derived | Decided (R-26c) |
| tags | Each with label_source (which of the ten tools), confidence and confirmed_by_owner | Decided (R-26k) |
| person links | Pseudonymous person ids, only for face groups the owner confirmed | Decided (R-26d) |
| face vectors, face clusters | 512-number face fingerprints and unnamed groups: private layer only | Decided (R-26d, D-35) |

Voice memos add a transcript (derived) and the audio file pointer; videos add key frames, treated as photos, and their audio.

### Links

| Field | Meaning | Status |
| --- | --- | --- |
| from, to | The two memory ids | Stock |
| type | Cause, meaning, time, shared entity, source | Stock, extended |
| cause kind | Stated, pattern, or inferred | Decided (R-17) |
| confidence, evidence | Score and the ids of the memories that support it | Decided (R-17) |

| Field Meaning Status storage Stored on the memory (cause, source, partner) or Decided (R-18) computed at search time (meaning, time), as the benchmark decides Entities Field Meaning Status entity_id Permanent id; two people with one name always Decided (R- get two ids 15) path label Type:Name:Qualifier, indexed at every level Decided (R- 14) template Sub-groups created automatically (for example, Decided (R- every person gets Friendship, Projects, Places) 16) co-occurrence How often entities appear together; used for Stock counts grouping and for resolving ambiguous mentions Learned weights Stored only for links the replica's thinking has actually used, so their number stays small. Each entry holds the link, its weight, the last update, and the settings version that produced it. Weights are updated nightly and versioned so any night can be rolled back. A weight can steer search away from a memory but never below the point where a direct question still finds it. |
| --- |
|  |

| Field | Meaning | Status |
| --- | --- | --- |
| storage | Stored on the memory (cause, source, partner) or computed at search time (meaning, time), as the benchmark decides | Decided (R-18) |
| entity_id | Permanent id; two people with one name always get two ids | Decided (R- 15) |
| path label | Type:Name:Qualifier, indexed at every level | Decided (R- 14) |
| template | Sub-groups created automatically (for example, every person gets Friendship, Projects, Places) | Decided (R- 16) |
| co-occurrence counts | How often entities appear together; used for grouping and for resolving ambiguous mentions | Stock |
