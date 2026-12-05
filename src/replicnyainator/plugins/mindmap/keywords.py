"""Naming areas by their most typical words (class-based TF-IDF, as in BERTopic).

An area's name is the words that are frequent inside it and rare in its sibling
areas. No LLM involved. Works for English, Russian and Hebrew, since the tokenizer
is plain Unicode words.
"""

from __future__ import annotations

import math
import re
from collections import Counter

_WORD = re.compile(r"[^\W\d_]{3,}", re.UNICODE)

STOPWORDS = set(
    # English
    "the and for are but not you all any can had her was one our out day get has him his how man new now old see "
    "two way who boy did its let put say she too use that with have this will your from they know want been good "
    "much some time very when come here just like long make many over such take than them well were what then also "
    "into about after again before being could would should there their these those which while where other only "
    "said says thing things really maybe because still even back went got going me my i am is it of to in on at by "
    "an as be do if or so up we he no".split()
    # Russian
    + "что это как так все она они его для был была были быть или если уже еще ещё мне меня тебя тебе нас вас "
    "когда там тут где вот только может очень даже чтобы потом себя него неё ней них без над под при про через "
    "который которая которые этот эта эти тот того том".split()
    # Hebrew
    + "של את על עם זה זאת לא כן אני אתה את הוא היא הם הן אנחנו גם רק כל מה מי איך כמו אבל אם כי יש אין היה "
    "הייתה היו להיות שלי שלך שלו שלה עוד כבר אז פה שם".split()
)


def tokenize(text: str) -> list[str]:
    return [w for w in (m.group(0).lower() for m in _WORD.finditer(text or "")) if w not in STOPWORDS]


def sibling_keywords(term_counts: list[Counter], top: int = 3) -> list[list[str]]:
    """For a set of sibling areas, return each one's most distinctive words."""
    if not term_counts:
        return []
    total = Counter()
    for c in term_counts:
        total.update(c)
    sizes = [max(1, sum(c.values())) for c in term_counts]
    mean_size = sum(sizes) / len(sizes)
    out = []
    for c, size in zip(term_counts, sizes):
        scored = [
            (count / size * math.log(1 + mean_size / total[w]), w)
            for w, count in c.items()
            if count >= 2 or len(c) < 10
        ]
        scored.sort(reverse=True)
        out.append([w for _, w in scored[:top]])
    return out
