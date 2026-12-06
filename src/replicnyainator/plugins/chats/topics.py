"""Topic circles: group people by what Alice's chats with them are about.

Runs on her PC only. Each person gets one "document": the recent messages between
Alice and them (direct chats, replies in groups, their group messages). People whose
documents are about the same things are grouped, and each group is named by its
most typical words. Two ways to compare documents:

- **Built in (default):** character n-gram TF-IDF, which copes with Russian and
  Hebrew word endings without a dictionary. Needs the ``mindmap`` extras
  (scikit-learn), which the .exe includes.
- **Your local model (optional):** if a llama-server (or any OpenAI-compatible
  server on this PC) address is set, documents are compared by meaning with its
  ``/v1/embeddings``, and its ``/v1/chat/completions`` proposes circle names from
  each group's keywords. Only keywords go to the naming call, never messages,
  and nothing leaves the PC unless the address points elsewhere.

Results are cached in the store's ``meta`` table and shown as circle ideas.
"""

from __future__ import annotations

import json
import math
import re
import time
import urllib.request
from collections import Counter, defaultdict

from .store import ChatStore

MIN_CHARS = 200          # people with less text than this are left out
MAX_MSGS = 400           # most recent messages per person used
CACHE_KEY = "topic_ideas"
MODEL_KEY = "local_model_url"
_URL = re.compile(r"https?://\S+|@\w+")


def person_documents(store: ChatStore) -> dict[str, str]:
    """Contact id -> their recent messages with Alice (people only: bots and clones left out)."""
    bots = {r[0] for r in store.db.execute(
        "SELECT r.final_id FROM conversations c JOIN identities i ON i.platform_uid=c.peer_uid"
        " JOIN contact_resolved r ON r.contact_id=i.contact_id WHERE c.kind='bot'")}
    docs: dict[str, list[str]] = defaultdict(list)
    rows = store.db.execute("SELECT speaker, talking_to, text FROM messages_v WHERE text != '' ORDER BY ts_unix DESC")
    for speaker, to, text in rows:
        text = _URL.sub(" ", text)
        for who in {speaker, to}:
            if (who and who.startswith("PERSON_") and who not in bots and len(docs[who]) < MAX_MSGS):
                docs[who].append(text)
    return {cid: "\n".join(msgs) for cid, msgs in docs.items() if sum(map(len, msgs)) >= MIN_CHARS}


def _post(url: str, payload: dict, timeout: float) -> dict:
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def _embed(model_url: str, docs: list[str]):
    import numpy as np

    vecs = []
    for doc in docs:
        lines = doc.split("\n")
        chunks = ["\n".join(lines[i:i + 40])[:4000] for i in range(0, min(len(lines), 320), 40)]
        out = _post(model_url.rstrip("/") + "/v1/embeddings", {"input": chunks, "model": "local"}, 120)
        m = np.array([d["embedding"] for d in out["data"]], dtype=float)
        m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9
        vecs.append(m.mean(axis=0))
    v = np.array(vecs)
    return v / (np.linalg.norm(v, axis=1, keepdims=True) + 1e-9)


def _tfidf(docs: list[str]):
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.preprocessing import normalize

    x = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=60000,
                        sublinear_tf=True, lowercase=True).fit_transform(docs)
    dims = min(100, x.shape[0] - 1, x.shape[1] - 1)
    if dims >= 2:
        x = TruncatedSVD(n_components=dims, random_state=0).fit_transform(x)
    else:
        x = x.toarray()
    return normalize(x)


def _cluster(x):
    from sklearn.cluster import KMeans
    from sklearn.metrics import silhouette_score

    n = len(x)
    best, best_score = None, -1.0
    for k in range(2, min(12, n - 1) + 1):
        labels = KMeans(n_clusters=k, n_init=10, random_state=0).fit_predict(x)
        if len(set(labels)) < 2:
            continue
        score = silhouette_score(x, labels, metric="cosine")
        if score > best_score:
            best, best_score = labels, score
    return best


def _name_with_model(model_url: str, words: list[str]) -> list[str]:
    prompt = ("These keywords come from someone's chats with one group of their contacts: "
              + ", ".join(words)
              + ". Suggest 3 short names (1 to 3 words) for this circle of people, like 'gaming friends' or "
                "'uni classmates'. Answer with only the names, separated by commas.")
    try:
        out = _post(model_url.rstrip("/") + "/v1/chat/completions",
                    {"model": "local", "messages": [{"role": "user", "content": prompt}],
                     "max_tokens": 40, "temperature": 0.3}, 60)
        text = out["choices"][0]["message"]["content"]
    except Exception:  # noqa: BLE001  naming is a nicety; keywords still work
        return []
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    names = [re.sub(r"^[\s\d.)\-*\"']+|[\s\"'.]+$", "", n).lower() for n in re.split(r"[,\n]", text)]
    return [n for n in names if 0 < len(n) <= 30][:3]


def find_topics(store: ChatStore, model_url: str | None = None) -> dict:
    """Recompute topic ideas and cache them. Returns counts only."""
    from ..mindmap.keywords import sibling_keywords, tokenize

    started = time.time()
    docs = person_documents(store)
    ids = sorted(docs)
    result = {"people_with_text": len(ids), "method": "local model" if model_url else "built in", "ideas": []}
    if len(ids) >= 4:
        texts = [docs[i] for i in ids]
        x = _embed(model_url, texts) if model_url else _tfidf(texts)
        labels = _cluster(x)
        groups: dict[int, list[str]] = defaultdict(list)
        for cid, lab in zip(ids, labels if labels is not None else []):
            groups[int(lab)].append(cid)
        groups = {k: v for k, v in groups.items() if len(v) >= 2}
        keys = sorted(groups)
        words = sibling_keywords([Counter(w for cid in groups[k] for w in tokenize(docs[cid])) for k in keys], top=6)
        for k, top in zip(keys, words):
            if not top:
                continue
            named = _name_with_model(model_url, top) if model_url else []
            circle = named[0] if named else " & ".join(top[:2])
            variants = list(dict.fromkeys(named + [" & ".join(top[:2])] + top[:4] + ["online friends", "school", "work"]))
            result["ideas"].append({
                "circle": circle, "kind": "topic", "variants": variants,
                "reason": "You talk with them about: " + ", ".join(top),
                "member_ids": groups[k],
            })
    result["seconds"] = round(time.time() - started, 1)
    msgs = store.db.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    store.set_meta(CACHE_KEY, json.dumps({"messages": msgs, "ideas": result["ideas"], "method": result["method"]}))
    store.commit()
    return {k: v for k, v in result.items() if k != "ideas"} | {"groups": len(result["ideas"])}


def cached_topics(store: ChatStore) -> dict | None:
    raw = store.get_meta(CACHE_KEY)
    if not raw:
        return None
    data = json.loads(raw)
    msgs = store.db.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    data["stale"] = data.get("messages") != msgs
    return data
