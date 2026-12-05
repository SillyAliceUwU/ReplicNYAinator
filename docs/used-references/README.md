# Used references

Research, models and tools gathered by the Clone making and LocalLake projects. The same file
lives in LocalLake (`docs/used-references/`) and ReplicNYAinator (`docs/used-references/`); the
orbit sync pass keeps both copies equal. Add every new source here when it is found, with what it
is for and where it is used (R-n in `docs/orbit/CLONE.md`, D-n in `docs/orbit/DECISIONS.md`).

Status: **used** = part of the design · **candidate** = to compare or try · **background** = explains an idea.

_Last updated 2026-12-05 by Clone making._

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
| [EmbeddingGemma 2](https://arxiv.org/pdf/2610.37364) | 744M multilingual embedding model for text, images, audio, video | Embedding comparison (R-24, R-26) | candidate |
| [jina-embeddings-v5-omni](https://jina.ai/news/jina-embeddings-v5-omni-multimodal-embeddings-for-text-image-audio-and-video) | Multimodal embeddings, also PDFs; non-commercial licence | Embedding comparison | candidate |
| BAAI/bge-small-en-v1.5 | Hindsight's default embedding model | Baseline | background |
| markitdown | Converts documents to text | File ingestion (R-26) | used |

## Privacy and data
| Source | What it is | Used for | Status |
| --- | --- | --- | --- |
| GLiNER-PII | Local named-entity model for personal data (English) | Redaction; Russian and Hebrew models still to pick | used |
| [Glyd](https://github.com/surya-koritala/Glyd) | Lossless file and record compressor | Raw archive and backups | candidate |
