# Used references

Research, models and tools gathered by the Clone making and LocalLake projects. The same file
lives in LocalLake (`docs/used-references/`) and ReplicNYAinator (`docs/used-references/`); the
orbit sync pass keeps both copies equal. Add every new source here when it is found, with what it
is for and where it is used (R-n in `docs/orbit/CLONE.md`, D-n in `docs/orbit/DECISIONS.md`).

Status: **used** = part of the design · **candidate** = to compare or try · **background** = explains an idea.

_Last updated 2026-12-06 03:20 by LocalLake (Glyd is now an inference engine)._

## Memory systems and retrieval
| Source | What it is | Used for | Status |
| --- | --- | --- | --- |
| [Hindsight](https://github.com/vectorize-io/hindsight) (vectorize-io) | Agent memory: retain, recall, reflect; Postgres + pgvector | The memory layer; forked as Silly_hindsight | used |
| Memlake | Large-scale memory store design | Model for LocalLake (D-1) | used |
| [LanceDB](https://lancedb.com) | Embedded vector database, IVF + RaBitQ, tantivy keyword search | LocalLake storage (D-1), R-24 | used |
| [CAM: a constructivist view of agentic memory](https://arxiv.org/abs/2510.05520) (2025) | Memory grows into overlapping, hierarchical structures; retrieval grows out from best matches | Mind areas (R-25), "CAM-style grow" search | used |
| RAPTOR ([arXiv 2401.18059](https://arxiv.org/abs/2401.18059)) | Recursive tree of clustered summaries for retrieval | Building mind areas, comparison | candidate |
| [Episodes plus structure](https://aclanthology.org/2026.findings-aacl.218/) (Gupta et al., AACL 2026 Findings) | Raw episodic memories next to structured facts, plus consolidation | Keep raw archive and facts (R-23) | used |
| [Small distilled memory specialists](https://arxiv.org/abs/2611.30230) (Nov 2026) | 3B memory-writing and 3B retrieval policies distilled from a frontier model beat RL-trained ones | Learned retrieval policy (how far and where to search, D-19); teacher labelling | used |
| HippoRAG ([arXiv 2405.14831](https://arxiv.org/abs/2405.14831)) | Hippocampus-inspired retrieval: personalized PageRank over a knowledge graph, multi-hop in one step | Multi-hop recall (R-20), comparison | candidate |
| Adaptive-RAG ([arXiv 2403.14403](https://arxiv.org/abs/2403.14403)) | A small classifier picks no / single / multi-step retrieval per question | Learned hop and iteration budget (D-19) | candidate |
| DRAGIN ([arXiv 2403.10081](https://arxiv.org/abs/2403.10081)) | Retrieves again only when the model's uncertainty says it needs to | "Think one more round?" gate (D-19) | candidate |
| Self-RAG ([arXiv 2310.11511](https://arxiv.org/abs/2310.11511)) | Model decides when to retrieve and critiques its own retrievals | Thinking gate (D-19) | background |
| [Memory security papers](https://github.com/MemTensor/agent-memory-security-papers) (EMNLP 2026 survey list) | Memory poisoning and leaks in agent memory | Leak guard, poison check in the retain gate | used |
| LoCoMo, LongMemEval, PersonaMem-v2 | Long-memory and persona benchmarks | Eval question sets (R-24) | candidate |
| [AMB, Agent Memory Benchmark](https://github.com/vectorize-io/agent-memory-benchmark) | Hindsight's benchmark runner: datasets, answer model and judge (Gemini), scoring | Phase 0 quality baseline (R-24), `bench/phase0/run_quality.sh` | used |
| [PrecisionMemBench](https://github.com/tenurehq/precisionmembench) | Checks exactly which memories recall must and must not return; no judge needed | Phase 0 quality baseline (R-24) | used |

## Thinking, budgets and association
| Source | What it is | Used for | Status |
| --- | --- | --- | --- |
| Spreading activation (Collins and Loftus, 1975, Psychological Review) | Activation flows from a cue to linked concepts, fading with distance | Thought chains, R-20 | used |
| Hebbian learning (Hebb, 1949) | "Cells that fire together wire together" | Learned link weights and per-memory reach; never forgetting (D-12, R-19) | used |
| Adaptive Computation Time ([arXiv 1603.08983](https://arxiv.org/abs/1603.08983)) | A network learns how many steps to spend per input | Learned thinking budget (D-19) | background |
| PonderNet ([arXiv 2107.05407](https://arxiv.org/abs/2107.05407)) | Learns when to stop thinking, with a halting probability per step | Learned "enough?" gate (D-19) | background |
| Markov chains of topic transitions | Counting how often thought moves from one area to another | Learning how Alice's mind flows; eval | used |
| [LLM-JEPA](https://arxiv.org/abs/2509.14252) (ICLR 2026) | Joint-embedding predictive objective for language models | Next-thought and consequence predictor | candidate |

## Checkers, causality and decision models
| Source | What it is | Used for | Status |
| --- | --- | --- | --- |
| [Hugging Face decision models](https://huggingface.co/blog/decision) (Nov 2026): Kev-4B (GGUF), JEV-9B, 26B; Unsloth LoRA recipe | Models that score fixed answers (yes/no, choice, score) without generating text | Checker stage and many gates (D-21), budget scoring | used |
| [Benchmarking LLMs for pairwise causal discovery](https://arxiv.org/abs/2601.15479) (Jan 2026) | Best open model finds causal links in text about 50% of the time | Why causality needs a pipeline, not one LLM | background |
| [Causalista 4B](https://huggingface.co/coppead/causalista-4b) | Causal model for data tables | Ruled out (not prose) | background |
| Gradient-boosted trees (e.g. LightGBM) | Fast tabular models | First cascade stage, budget prediction | used |
| Multi-task learning, natural language inference | One reader with several heads; contradiction detection | One checker for cause, contradiction, same-fact, tags | used |
| Active learning, self-training, policy distillation | Ask only unsure cases; learn from confident ones; copy a slower teacher | Teaching the decision model with little tinkering | used |

## Mind areas and grouping
| Source | What it is | Used for | Status |
| --- | --- | --- | --- |
| Leiden community detection (Traag et al., 2019) | Graph clustering | Building areas from entities, comparison | candidate |
| HDBSCAN | Density clustering | Building areas from vectors, comparison | candidate |
| c-TF-IDF (BERTopic) | Keywords per cluster | Naming areas in the map prototype | used |
| Hippocampal indexing theory (Teyler and DiScenna, 1986) | Hippocampus stores pointers to cortical patterns | Memories point to sources (R-3, R-9) | background |
| Hub-and-spoke model of semantic memory (Patterson et al., 2007) | A central hub ties together features stored elsewhere | Top-level areas | background |
| Conway's self-memory system (Conway and Pleydell-Pearce, 2000) | Life periods, general events, event-specific knowledge | Onboarding standard preset (D-25) | candidate |
| [d3 v7](https://d3js.org) (ISC) | Visualization library, vendored offline | 2D zoom map | used |

## Mood and mental state
| Source | What it is | Used for | Status |
| --- | --- | --- | --- |
| Valence, arousal, dominance (VAD) model | Three axes of core affect | Affect fields (R-12) | used |
| GoEmotions (Demszky et al., 2020) | 27-emotion taxonomy | Emotion layer | used |
| Mood-congruent memory | Mood makes matching memories easier to recall | Mood-biased recall (R-12, R-20) | used |
| State-space models | Model how a state moves over time | Predicting mood trajectories, damping (D-27) | candidate |

## Models, training and embeddings
| Source | What it is | Used for | Status |
| --- | --- | --- | --- |
| [Hermes Agent](https://github.com/NousResearch/hermes-agent) (Nous Research) | Agent harness with Telegram, tools, Hindsight | Base harness | used |
| Qwen4 35B-A3B in llama.cpp | Main model, experts in system RAM | Main LLM | used |
| Engram-style n-gram memory layers | Lookup tables embedded in the model | Possible future model | background |
| Unsloth | LoRA and QLoRA training | Voice LoRAs, decision-model LoRA | used |
| [SLEEP](https://research.google/blog/the-sleep-framework-a-new-way-for-llms-to-retain-knowledge-in-continual-learning/) (Google Research, Oct 2026) | Offline "sleep" phase moves the day into small experts, almost no forgetting | Nightly LoRA updates | candidate |
| [Language models need sleep](https://neurips.cc/virtual/2026/poster/154950) (NeurIPS 2026) | Offline sleep phases improve later answers | Nightly routine | background |
| [Structured persona extraction](https://arxiv.org/abs/2608.20344) | Compact learned persona beats full transcript at predicting choices | Distilled self-models in prompts | used |
| [TwinVoice](https://aclanthology.org/2026.findings-acl.981/) (ACL 2026 Findings) | Digital-twin benchmark: opinion, memory, reasoning, word choice, tone, style | Eval checklist | used |
| [EmbeddingGemma 2](https://arxiv.org/pdf/2610.37364) (Google, Oct 2026) | 744M embedding model for text, images, audio, video; Apache 2.0; 768 dims, Matryoshka to 128; int4 under 0.6 GB | Embedding comparison (R-24, R-26f), proposed default | candidate |
| [jina-embeddings-v5-omni](https://jina.ai/news/jina-embeddings-v5-omni-multimodal-embeddings-for-text-image-audio-and-video) (May 2026) | Multimodal embeddings, also PDFs; small 1024 dims, nano 768; CC BY-NC 4.0 | Embedding comparison (R-26f) | candidate |
| BAAI/bge-small-en-v1.5 | Hindsight's default embedding model | Baseline | background |
| markitdown | Converts documents to text | File ingestion (R-26) | used |

## Photos and images
| Source | What it is | Used for | Status |
| --- | --- | --- | --- |
| [Immich](https://immich.app/blog/v3.3.0-release) (v3.3, Oct 2026) | Self-hosted photo server: copy detection, face groups with naming, CLIP search, PP-OCRv6 OCR, GeoNames reverse geocoding | Reference pipeline; possible photo intake (O-7) | candidate |
| [AuraFace v1](https://mixpeek.com/models/auraface-v1.md) | Face recognition, 512 dims, Apache 2.0; a bit weaker than buffalo_l | Face groups (R-26d), proposed default | candidate |
| [InsightFace buffalo_l](https://www.insightface.ai/solutions/face-recognition-licensing) | Most-used face pack; weights for non-commercial research only | Face model comparison (R-26d) | candidate |
| [Recognize Anything / RAM++](https://github.com/xinyu1205/recognize-anything) | Image tagger with thousands of everyday tags, open-set | Fixed-vocabulary tags (R-26k.3) | candidate |
| Places365 | Scene classifier (365 scene types) | Scene tags (R-26k.3) | candidate |
| [SAM 3](https://github.com/facebookresearch/sam3) (Meta, ICLR 2026) | Segment anything by a concept prompt | Find named objects in photos (R-26k.4, R-26e) | candidate |
| Grounding DINO, YOLOE | Open-vocabulary object detectors | Same, faster alternatives | candidate |
| [PP-OCRv6](https://immich.app/blog/v3.3.0-release) + [Hebrew fine-tune](https://huggingface.co/trysem/translator-ppocr-rec) | OCR; Hebrew needs the fine-tune (Apache 2.0, lightly tested) | Text in photos and screenshots (R-26k.5) | candidate |
| [Open OCR model roundup](https://huggingface.co/blog/ocr-open-models) (Hugging Face, Oct 2025) | PaddleOCR-VL, dots.ocr, DeepSeek-OCR, Qwen3-VL compared | OCR alternatives to test on EN/RU/HE | background |
| Surya OCR | Multilingual OCR with layout | OCR alternative | candidate |
| [GeoCLIP](https://github.com/VicenteVivan/geo-clip) (NeurIPS 2023) | Guesses where a photo was taken from its pixels | Place guesses for photos without GPS (R-26k.8) | candidate |
| Qwen3.5 / 3.6 35B-A3B vision (llama.cpp mmproj) | The main model family takes images through a projector file | Structured photo tags and captions (R-26c, R-26k.6), if Qwen4 keeps it | candidate |
| Perceptual hashing (pHash, dHash) | Fingerprint that stays the same after resizing or recompression | Merging copies (R-26a) | used |
| [iNews](https://arxiv.org/abs/2503.03335) (2025) | Dataset of personal emotional reactions (VAD, emotion, relevance) to image+text posts, with annotator profiles | Image reaction idea (R-26l): profile + own labels help, accuracy modest | background |
| [Personalized visual emotion by prompt tuning](https://arxiv.org/abs/2509.04480) (2025) | Per-user prompts for a vision model from ~260 labelled images each | Image reaction idea (R-26l), prompt-only stage | candidate |
| GeoNames / offline reverse geocoding | Coordinates to city and country without internet | Place labels (R-26e) | used |

## Privacy and data
| Source | What it is | Used for | Status |
| --- | --- | --- | --- |
| GLiNER-PII | Local named-entity model for personal data (English) | Redaction; Russian and Hebrew models still to pick | used |
| [Glyd](https://github.com/surya-koritala/Glyd) | Rust LLM inference engine with lossless (and lossy) weight compression, MoE experts in RAM/NVMe, OpenAI-compatible server with GPU-constrained JSON; also still ships a lossless file and record compressor | Model race entry: Qwen4 on Glyd for Hindsight extraction (Alice, 2026-12-06); raw archive and backups | candidate |

## From the harness plan (chat sources, training, models)
| Source | What it is | Used for | Status |
| --- | --- | --- | --- |
| [Hindsight is 20/20](https://arxiv.org/abs/2512.12818) | The Hindsight paper | Baseline design for the fork and LocalLake | used |
| [Hermes Hindsight plugin](https://gitcode.com/ChrisBob/hermes-agent/tree/main/plugins/memory/hindsight) | How Hermes talks to Hindsight | Hermes adapter | used |
| [I trained an LLM on 75k of my own messages](https://dev.to/niclydon/i-trained-an-llm-on-75k-of-my-own-messages-so-it-would-stop-writing-like-a-chatbot-1dpi) | Personal-message finetune write-up | Voice LoRA recipe and pitfalls | used |
| [DPO](https://arxiv.org/abs/2305.18290) and [ORPO](https://arxiv.org/abs/2403.07691) | Preference tuning | Push the voice away from assistant-speak | candidate |
| [Which open-source model to fine-tune in 2026](https://www.ertas.ai/blog/best-open-source-model-fine-tune-2026) | Model comparison article | Picking the voice base | background |
| [Engram](https://arxiv.org/abs/2601.07372) | Hashed n-gram lookup layer in LLMs | Why Qwen4-class models fit 96 GB RAM | background |
| [Qwen3.8-Flash-Next / Qwen4 preview](https://www.fonearena.com/blog/490674/qwen3-8-flash-features.html) | Model release article | Main model family | used |
| [Natasha](https://github.com/natasha/natasha) | Russian NLP toolkit | Russian redaction | candidate |
| [DiscordChatExporter](https://bellingcat.gitbook.io/toolkit/more/all-tools/discord-chat-exporter.md) | Discord exporter | Chat ingest | used |
| [sigtop](https://github.com/tbvdm/sigtop), [signal-export](https://github.com/carderne/signal-export) | Signal exporters | Chat ingest | used |
| [chatpack export guide](https://docs.rs/crate/chatpack/latest/source/docs/EXPORT_GUIDE.md) | Export steps per platform | Chat ingest | used |
| [Telegram Data Export Schema](https://core.telegram.org/import-export) | Official schema of Telegram Desktop's JSON export: chat types, message fields, service messages | `replic chats` Telegram importer (PR #3) | used |
| [GoEmotions](https://arxiv.org/abs/2005.00547) | 27-emotion dataset | Emotion layer | used |
| Laddering theory (Reynolds and Gutman, 1988, Journal of Advertising Research) | Means-end chains: asking "why is that important?" until reaching values | Why-chain elicitation exercises in the forge (D-41) | candidate |

Overview with how each source applies (will / might / could): [Research map sheet](https://claude.ai/artifact/2QX5XWySKuQdgQLnL79rHP).

## Action-based imitation (clone diary, action traces, agentic self)
Explored in the Clone making thread "Explore action-based self imitation" (D-31). Design: [Action-based imitation doc](https://claude.ai/artifact/E2BFB3wVRAudjxpJiCffzp).

| Source | What it is | Used for | Status |
| --- | --- | --- | --- |
| [Generative agent simulations of 1,000 people](https://arxiv.org/abs/2411.10109) (Park et al., 2024) | Interview-built agents matched survey answers 69-75%; people matched themselves 79.5% two weeks later | Scoring the clone against Alice's own consistency (test-retest ceiling) | used |
| [Twin-2K-500](https://arxiv.org/abs/2505.17479) (2025) | Dataset of 2,000+ people x 500+ questions for digital twins | Benchmark design, test-retest | background |
| [Digital twins as funhouse mirrors](https://arxiv.org/abs/2509.19088) (2025) | Five distortions of LLM twins: low variety, stereotyping, representation bias, "nice" bias, hyper-rationality | Failure checks in the action evals | used |
| [IBA-Bench](https://arxiv.org/abs/2608.02171) (2026) | Knowledge-to-action gap: agents know preferences but don't act on them; Hermes Agent scored 58-63 | Scoring "saying" and "doing" separately | used |
| [Deep Personalization (Coco)](https://arxiv.org/abs/2611.13457) (2026) | Local proactive agent (Qwen-3.5-35B-A3B) learns a user from desktop observation and thumbs up/down, by prompt evolution or LoRA | Suggest rung of the agency ladder; local feasibility | candidate |
| [General User Models (GUM)](https://arxiv.org/abs/2505.10831) (2025) | Confidence-rated propositions about a user from observation, revised over time; open source | Habit propositions (procedural / self-concept memories) | candidate |
| [Point of Order](https://arxiv.org/abs/2511.17813) (2025) | Action tags (15-30) per turn make simulated people act, not only talk, like the real ones | Small fixed action tagset for traces | used |
| [PsyDyBench](https://arxiv.org/abs/2610.04246) (2026) | LLM personas flatten within-person day-to-day dynamics (~0.05 vs human 0.20-0.70) | Flat-dynamics check | used |
| [One-shot style transfer authorship verification](https://arxiv.org/abs/2510.13302) (2025) | Same-author score from how much one text helps a model predict another | Writing-style score between the two diaries | candidate |
| [Centaur](https://www.nature.com/articles/s41586-025-09215-4) (Binz et al., Nature 2025) | LLM fine-tuned on many psychology experiments predicts human choices | Background for trained choice prediction | background |
| [ContextEcho](https://arxiv.org/abs/2605.24279) (2026) | Benchmark for persona drift in long agent sessions | Drift check on long clone runs | candidate |
| Behaviour cloning / imitation learning | Learning a policy from (situation, action) pairs of a demonstrator | Action predictor trained on her past, backtested with era cutoffs | used |
| [ActivityWatch](https://activitywatch.net) | Open-source local activity tracker (apps, sites, AFK) with a local API | Trace plugin (no screenshots, messenger titles dropped) | candidate |
| [Hermes Agent docs](https://hermes-agent.nousresearch.com/docs) | Skills learned from experience, cron, trajectory export | Clone acting; skills kept only if they match her habits | used |
