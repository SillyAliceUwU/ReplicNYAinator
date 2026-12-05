"""Building mind areas: overlapping, dynamic-depth groups of memories, with links.

How it works:
1. Start with one root area holding every memory.
2. An area splits only while it is too big or too mixed (dynamic depth): over
   ``max_leaf`` memories, below ``coherence`` (mean cosine to its centre), and
   only if the split makes its parts clearly tighter (``min_gain``), so noise
   is not cut into fake sub-areas.
3. Splits use k-means on the memory vectors. A memory also joins a second child
   when it is almost as close to that child's centre as to its own (overlap).
4. Each area is named by its most distinctive words among its siblings and its
   most frequent entities.
5. Areas at the same depth are linked by a mix of centre similarity, shared
   memories and shared entities, keeping the strongest few links per area.

Nothing here calls an LLM. Every setting is in ``BuildSettings``.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass, field

import numpy as np

from .data import Bank
from .keywords import sibling_keywords, tokenize


@dataclass
class BuildSettings:
    max_leaf: int = 40  # an area this small never splits
    coherence: float = 0.80  # an area this tight never splits
    max_depth: int = 8
    max_branch: int = 8  # most children per split
    min_gain: float = 0.04  # keep a split only if it raises coherence at least this much
    overlap_margin: float = 0.02  # join a 2nd child if within this cosine of the best
    overlap_min_sim: float = 0.35  # ...and at least this similar to it
    max_parents: int = 2  # most children one memory can join per split
    links_per_area: int = 3
    link_min_weight: float = 0.25
    seed: int = 0


@dataclass
class Area:
    id: str
    parent: str | None
    depth: int
    members: np.ndarray
    centroid: np.ndarray
    coherence: float
    overlap: int = 0  # members that also sit in a sibling
    children: list[str] = field(default_factory=list)
    keywords: list[str] = field(default_factory=list)
    entities: list[tuple[str, int]] = field(default_factory=list)
    label: str = ""


def _centroid(x: np.ndarray) -> tuple[np.ndarray, float]:
    c = x.mean(axis=0)
    norm = np.linalg.norm(c)
    c = c / norm if norm else c
    return c.astype(np.float32), float((x @ c).mean()) if len(x) else 0.0


def _kmeans(x: np.ndarray, k: int, seed: int) -> np.ndarray:
    from sklearn.cluster import KMeans, MiniBatchKMeans

    if len(x) > 20000:
        model = MiniBatchKMeans(n_clusters=k, random_state=seed, n_init=3, batch_size=4096)
    else:
        model = KMeans(n_clusters=k, random_state=seed, n_init=4)
    return model.fit_predict(x)


class MindAreaBuilder:
    def __init__(self, bank: Bank, settings: BuildSettings | None = None):
        self.bank = bank
        self.s = settings or BuildSettings()
        self.areas: dict[str, Area] = {}
        self._counter = 0

    def _new_area(self, parent: str | None, depth: int, members: np.ndarray) -> Area:
        centroid, coherence = _centroid(self.bank.vectors[members])
        area = Area(f"a{self._counter}", parent, depth, members, centroid, coherence)
        self._counter += 1
        self.areas[area.id] = area
        if parent:
            self.areas[parent].children.append(area.id)
        return area

    def _should_split(self, area: Area) -> bool:
        s = self.s
        return len(area.members) > s.max_leaf and area.coherence < s.coherence and area.depth < s.max_depth

    def _split(self, area: Area) -> list[Area]:
        s = self.s
        members = area.members
        x = self.bank.vectors[members]
        n = len(members)
        k = int(np.clip(round(np.sqrt(n / s.max_leaf)) + 1, 2, s.max_branch))
        labels = _kmeans(x, k, s.seed)
        if len(set(labels.tolist())) < 2:
            return []
        centres = np.stack([_centroid(x[labels == j])[0] for j in range(k) if (labels == j).any()])
        sims = x @ centres.T  # (n, k')
        best = sims.max(axis=1, keepdims=True)
        joins = (sims >= best - s.overlap_margin) & (sims >= s.overlap_min_sim)
        joins[np.arange(n), sims.argmax(axis=1)] = True
        # keep at most max_parents children per memory, the closest ones
        if s.max_parents < joins.shape[1]:
            order = np.argsort(-sims, axis=1)[:, s.max_parents:]
            np.put_along_axis(joins, order, False, axis=1)
        multi = joins.sum(axis=1) > 1
        children = []
        for j in range(joins.shape[1]):
            child_members = members[joins[:, j]]
            if len(child_members) == 0 or len(child_members) == n:
                continue
            child = self._new_area(area.id, area.depth + 1, child_members)
            child.overlap = int((joins[:, j] & multi).sum())
            children.append(child)
        gain = sum(c.coherence * len(c.members) for c in children) / sum(len(c.members) for c in children) - area.coherence
        if len(children) < 2 or gain < s.min_gain:  # a split that changes nothing or only cuts noise
            for c in children:
                del self.areas[c.id]
            area.children.clear()
            return []
        return children

    def build(self) -> "MindMap":
        root = self._new_area(None, 0, np.arange(len(self.bank), dtype=np.int64))
        queue = [root]
        while queue:
            area = queue.pop()
            if self._should_split(area):
                queue.extend(self._split(area))
        self._name_areas()
        links = self._link_areas()
        return MindMap(self.bank, self.areas, links, self.s)

    def _name_areas(self) -> None:
        bank = self.bank
        tokens = [tokenize(t) for t in bank.texts]

        def entity_counts(area: Area) -> Counter:
            c = Counter()
            for i in area.members:
                c.update(bank.memory_entities[i] if bank.memory_entities else [])
            return c

        for area in self.areas.values():
            ec = entity_counts(area)
            area.entities = [(bank.entity_names[e], n) for e, n in ec.most_common(3)]
        # siblings are named against each other
        groups: dict[str | None, list[Area]] = {}
        for area in self.areas.values():
            groups.setdefault(area.parent, []).append(area)
        for siblings in groups.values():
            counts = []
            for area in siblings:
                c = Counter()
                for i in area.members:
                    c.update(tokens[i])
                counts.append(c)
            for area, words in zip(siblings, sibling_keywords(counts)):
                area.keywords = words
        for area in self.areas.values():
            if area.parent is None:
                area.label = "All memories"
                continue
            words = area.keywords[:3]
            people = [name for name, _ in area.entities[:1]]
            area.label = " · ".join(words + people) or area.id

    def _link_areas(self) -> list[dict]:
        s = self.s
        by_depth: dict[int, list[Area]] = {}
        for area in self.areas.values():
            if area.depth > 0:
                by_depth.setdefault(area.depth, []).append(area)
        links = []
        for areas in by_depth.values():
            if len(areas) < 2:
                continue
            centres = np.stack([a.centroid for a in areas])
            member_sets = [set(a.members.tolist()) for a in areas]
            entity_sets = [{name for name, _ in a.entities} for a in areas]
            k = min(10, len(areas) - 1)
            seen = set()
            for start in range(0, len(areas), 1000):
                block = centres[start:start + 1000] @ centres.T
                for row, sims in enumerate(block):
                    i = start + row
                    sims[i] = -1
                    cand = np.argpartition(-sims, k - 1)[:k] if k < len(sims) else np.arange(len(sims))
                    scored = []
                    for j in cand:
                        if j == i:
                            continue
                        mi, mj = member_sets[i], member_sets[j]
                        shared = len(mi & mj)
                        mem_j = shared / max(1, min(len(mi), len(mj)))
                        ei, ej = entity_sets[i], entity_sets[j]
                        ent_j = len(ei & ej) / max(1, len(ei | ej))
                        w = 0.5 * max(0.0, float(sims[j])) + 0.3 * mem_j + 0.2 * ent_j
                        scored.append((w, int(j), shared))
                    scored.sort(reverse=True)
                    for w, j, shared in scored[: s.links_per_area]:
                        key = (min(i, j), max(i, j))
                        if w >= s.link_min_weight and key not in seen:
                            seen.add(key)
                            links.append({"a": areas[i].id, "b": areas[j].id, "w": round(w, 3), "shared": shared})
        return links


@dataclass
class MindMap:
    bank: Bank
    areas: dict[str, Area]
    links: list[dict]
    settings: BuildSettings

    def stats(self) -> dict:
        depths = Counter(a.depth for a in self.areas.values())
        leaves = [a for a in self.areas.values() if not a.children]
        memberships = Counter()
        for a in leaves:
            memberships.update(a.members.tolist())
        return {
            "memories": len(self.bank),
            "areas": len(self.areas),
            "leaf_areas": len(leaves),
            "max_depth": max(depths),
            "areas_per_depth": dict(sorted(depths.items())),
            "memories_in_2plus_leaves": sum(1 for v in memberships.values() if v > 1),
            "links": len(self.links),
        }

    def to_json(self, include_text: bool = True) -> dict:
        bank = self.bank
        leaf_of: dict[int, list[str]] = {}
        areas = []
        for a in self.areas.values():
            item = {
                "id": a.id,
                "parent": a.parent,
                "depth": a.depth,
                "size": int(len(a.members)),
                "label": a.label,
                "keywords": a.keywords,
                "entities": a.entities,
                "coherence": round(a.coherence, 3),
                "overlap": a.overlap,
                "children": a.children,
            }
            if not a.children:
                item["memories"] = a.members.tolist()
                for i in a.members.tolist():
                    leaf_of.setdefault(i, []).append(a.id)
            areas.append(item)
        memories = [
            {
                "text": bank.texts[i] if include_text else "",
                "date": bank.dates[i],
                "kind": bank.fact_types[i],
                "areas": leaf_of.get(i, []),
            }
            for i in range(len(bank))
        ]
        return {
            "meta": {"bank": bank.manifest.get("bank_id"), "settings": asdict(self.settings), "stats": self.stats()},
            "areas": areas,
            "links": self.links,
            "memories": memories,
        }
