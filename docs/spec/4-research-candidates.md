# Research candidates

Every candidate method, model and tool found in the research is part of the plan (decision D-38): each is either raced in a benchmark or tried as an option, and the measured result decides. A winner becomes a requirement; a loser stays recorded with its score. About 90 sources are listed with links in the reference list kept in both repositories.

## Memory, search and grouping

| Candidate | What it would do here | How it is tested | Feeds |
| --- | --- | --- | --- |
| CAM (constructivist agentic memory) | Overlapping, hierarchical areas that grow from the best matches; the current default design | Baseline for the area comparison | Mind areas |
| RAPTOR | A tree of summaries over clusters | Raced against CAM on an old bank and the merged bank: coherence, overlap, zoom-search answer quality, build time | Mind areas |
| Leiden community detection | Areas from the graph of which entities appear together | Same race | Mind areas |
| HDBSCAN | Areas from the density of meaning vectors | Same race | Mind areas |
| HippoRAG (personalised PageRank) | Many hops in one graph pass instead of step by step | Recall quality and latency against spreading activation at 1M and 10M memories | Multi-step recall |
| HNSW, IVF with RaBitQ, DiskANN | Three vector index families | Disk, write speed, latency and quality at 1M, 10M, 60M | Storage |
| Stored, computed, hybrid links | Where links live | Same benchmark | Storage |
| LoCoMo, LongMemEval, PersonaMem-v2 | Public long-memory and persona test sets | Run beside the owner's own question set | Evals |

## Thinking and learning

| Candidate | What it would do here | How it is tested | Feeds |
| --- | --- | --- | --- |
| Adaptive-RAG, DRAGIN, Self-RAG | Signals for the learned budget and the "one more round?" gate | Budget model trained with and without these signals; scored on the evals | Thinking budget |
| Adaptive Computation Time, PonderNet | Theory for a learned stopping point | Background for the gate's training objective | Thinking budget |
| LLM-JEPA predictor | Predicts the meaning of the next thought or of a consequence; one vector search replaces many pair reads | Raced against the tree and decision-model cascade on confirmed cause links | Causality, thought flow |
| State-space model of mood | Learns how the owner's state moves over time | Forecast error on her own message history | Mood, damping |
| SLEEP, "Language models need sleep" | Nightly updates that add small components with little forgetting | Compared with plain nightly LoRA on the voice evals | Nightly routine |
| DPO, ORPO | Preference training away from generic assistant phrasing | Voice evals before and after | Voice |
| Small distilled memory specialists | Small local models for "what to write" and "how to search", copied from a larger teacher | Recall quality against the hand-built pipeline | Intake, search |
| Engram-style n-gram layers, Qwen4 Flash | Future main models | Full eval suite re-run on release | Main model |

## Checking and privacy

| Candidate | What it would do here | How it is tested | Feeds |
| --- | --- | --- | --- |
| Kev-4B, JEV-9B, a Qwen turned decision model | The checker stage | Speed and accuracy on a test set of the owner's corrections | Checkers |
| One multi-task model vs several small ones | Whether one reader for all checks beats specialists | Accuracy and speed per check | Checkers |
| Natasha (Russian), a Hebrew name finder | Redaction in Russian and Hebrew | Share of planted names found in synthetic chats | Ingest |
| signal-export, Glyd | Second Signal exporter; lossless archive compression | Tried on the owner's machine | Ingest, archive |

## Photos

| Candidate | What it would do here | How it is tested | Feeds |
| --- | --- | --- | --- |
| EmbeddingGemma 2 vs jina-embeddings-v5-omni small | One meaning space for text and images | Owner's three-language text and photo questions; the winner is locked (D- 34) | Embedding |
| AuraFace v1 (chosen), InsightFace buffalo_l | Face grouping | Chosen for its open licence (D-35) | Faces |

| Candidate What it would do here How it is tested Feeds RAM++, Places365 Everyday object and Tag precision on a Photo tags scene tags sample the owner checks SAM 3, Grounding DINO, Find named objects Precision and speed Photo tags YOLOE such as a particular on her named objects pet PP-OCRv6 with a Hebrew Text in photos and Character accuracy OCR model, Surya, vision-screenshots in three languages, language OCR counts only GeoCLIP Place guess for Stored only as a low- Places photos without confidence guess location data Main model's image input Structured photo Depends on whether Captions fields and captions the model accepts images Immich Reference photo Not raced; design Photos pipeline; later an reference (D-37) intake option for other users Background only The pairwise causal discovery benchmark (why cause-finding is a pipeline), Causalista 4B (ruled out: it works on tables, not prose), hippocampal indexing theory and the hub-and-spoke model of semantic memory (brain models behind pointers-to-sources and top-level areas), and Conway's self-memory system (the skeleton of the onboarding template). Future: action imitation Twin-2K-500, Deep Personalization (Coco), General User Models, one-shot authorship scoring, Centaur, ContextEcho and ActivityWatch inform the action-imitation plan and its tests. That plan is recorded but not started. |
| --- |
|  |

| Candidate | What it would do here | How it is tested | Feeds |
| --- | --- | --- | --- |
| RAM++, Places365 | Everyday object and scene tags | Tag precision on a sample the owner checks | Photo tags |
| SAM 3, Grounding DINO, YOLOE | Find named objects such as a particular pet | Precision and speed on her named objects | Photo tags |
| PP-OCRv6 with a Hebrew model, Surya, vision-language OCR | Text in photos and screenshots | Character accuracy in three languages, counts only | OCR |
| GeoCLIP | Place guess for photos without location data | Stored only as a low-confidence guess | Places |
| Main model's image input | Structured photo fields and captions | Depends on whether the model accepts images | Captions |
| Immich | Reference photo pipeline; later an intake option for other users | Not raced; design reference (D-37) | Photos |
