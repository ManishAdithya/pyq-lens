"""Find the patterns across a subject's past papers.

Two ways to group questions into topics:

* syllabus mode - the subject has a syllabus; each question is matched to
  the closest syllabus topic (TF-IDF cosine + keyword hits).
* auto mode     - no syllabus; questions are clustered and each cluster is
  named after its most distinctive words.

Then, per topic: how often it appears, how many marks it carries, whether it
is rising or fading, which questions repeat almost word for word, and which
"regular" topics were missing from the latest paper (likely due next).
"""

from __future__ import annotations


import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

import numpy as np
from sklearn.cluster import AgglomerativeClustering
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .config import EMBEDDINGS

# Plain English function words. (Not sklearn's list: it drops "system",
# "call", "top", "full", "empty", "first", "last" - real terms in CS subjects.)
ENGLISH_STOP_WORDS = set(
    """a about above after again against all also am an and any are as at be because been
    before being below both but by can could did do does doing down during each either etc
    few for from further had has have having he her here hers him his how however i if in
    into is it its itself just may me might more most must my no nor not now of off on once
    only or other our ours out over own same she should so some such than that the their
    theirs them then there these they this those through thus to too under until up upon us
    very via was we were what when where which while who whom why will with within without
    would you your yours""".split()
)

# Words that say *how* to answer, not *what* the question is about.
EXAM_WORDS = {
    "explain", "describe", "discuss", "define", "write", "short", "note", "notes", "brief",
    "briefly", "detail", "detailed", "suitable", "example", "examples", "neat", "sketch",
    "diagram", "diagrams", "illustrate", "elaborate", "give", "following", "mention",
    "justify", "answer", "marks", "mark", "question", "questions", "significance",
    "importance", "various", "different", "using", "use", "used", "help", "need", "explain",
    "compare", "differentiate", "distinguish", "difference", "between", "find", "calculate",
    "compute", "determine", "derive", "prove", "show", "obtain", "evaluate", "consider",
    "assume", "given", "draw", "outline", "enumerate", "analyse", "analyze", "classify",
    "identify", "advantages", "disadvantages", "merits", "demerits", "basic", "main", "role",
    "co", "bl", "part", "unit", "section", "respect", "related", "relevant", "write",
    # Deliberately NOT here, because they are real subject terms: process, state,
    # list, design, working (set), method, type, application.
}
STOP_WORDS = list(ENGLISH_STOP_WORDS | EXAM_WORDS)

_MACHINES = r"(dfa|nfa|pda|automat\w*|turing|machine|grammar|cfg|regular expressions?|circuit|counter|flip-?flops?|state diagram|transition diagram|parser|parsing table)"
QUESTION_TYPES: list[tuple[str, re.Pattern]] = [
    ("Code", re.compile(r"\b(write\s+(a\s+)?(c|c\+\+|java|python|program|code|function|query|script)|program|pseudo\s*code|algorithm\s+to|sql)\b", re.I)),
    # Theory of computation / digital logic / compilers style tasks.
    ("Construct", re.compile(rf"\b(design|construct|build|draw|give|write)\b[^.]{{0,40}}\b{_MACHINES}", re.I)),
    ("Convert", re.compile(r"\b(convert|transform)\b[^.]{0,60}\b(to|into)\b", re.I)),
    ("Minimise", re.compile(r"\b(minimi[sz]e|minimi[sz]ation|simplify)\b", re.I)),
    ("Proof", re.compile(r"\b(prove|show that|pumping lemma|is not regular|is undecidable)\b", re.I)),
    ("Numerical", re.compile(r"\b(calculate|compute|find|determine|evaluate|solve|how many|what is the value|numerical)\b|\d+\s*(ms|kb|mb|bytes|%|frames)", re.I)),
    ("Derivation", re.compile(r"\b(derive|prove|show that|deduce|obtain an expression)\b", re.I)),
    ("Comparison", re.compile(r"\b(compare|differentiate|distinguish|difference between|contrast|vs\.?|versus)\b", re.I)),
    ("Diagram", re.compile(r"\b(draw|sketch|block diagram|with (a )?neat (diagram|sketch))\b", re.I)),
    ("Definition", re.compile(r"^(define|what (is|are|do you mean)|state|list|name|mention)\b", re.I)),
    ("Short note", re.compile(r"\bshort notes?\b", re.I)),
    ("Theory", re.compile(r"\b(explain|describe|discuss|elaborate|illustrate|outline|write about|what are)\b", re.I)),
]

UNMAPPED = "Other / unmatched"


# ------------------------------------------------------------- text utils


def _stem(word: str) -> str:
    """Tiny plural/verb stemmer so "deadlocks" and "deadlock" count as one word."""
    if len(word) <= 4:
        return word
    if word.endswith("ies") and len(word) > 5:
        return word[:-3] + "y"
    if word.endswith(("sses", "shes", "ches", "xes")):
        return word[:-2]
    if word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


_TOKEN = re.compile(r"[a-z][a-z0-9\+\#]*")
_STOP_SET = set(STOP_WORDS)


# Labels like p1, q2, co3, t10 carry no topic meaning.
_LABEL_TOKEN = re.compile(r"^[a-z]\d+$")
# Units that show up in numericals: "10 ms", "4 kb".
_UNIT_WORDS = {"ms", "ns", "us", "kb", "mb", "gb", "tb", "sec", "hz", "khz", "mhz", "ghz"}


def tokenize(text: str) -> list[str]:
    return [
        _stem(t)
        for t in _TOKEN.findall(text.lower())
        if len(t) > 1 and t not in _STOP_SET and t not in _UNIT_WORDS and not _LABEL_TOKEN.match(t)
    ]


def _normalize(text: str) -> str:
    return " ".join(tokenize(text))


def classify_type(text: str) -> str:
    for name, pattern in QUESTION_TYPES:
        if pattern.search(text):
            return name
    return "Other"


# ------------------------------------------------------------- syllabus


@dataclass
class Topic:
    name: str
    unit: str = ""
    keywords: list[str] = field(default_factory=list)

    @property
    def document(self) -> str:
        return " ".join([self.name, self.name, *self.keywords])


_UNIT_LINE = re.compile(r"^(#+\s*|(unit|module|chapter)\s*[-:]?\s*([ivx]+|\d+)\b\s*[-:.]?\s*)(.*)$", re.I)


def parse_syllabus(syllabus: str) -> list[Topic]:
    """One topic per line. "Topic: kw1, kw2" adds keywords.

    Lines like "Unit 2: Memory Management" or "# Memory Management" start a
    unit; the unit name itself also counts as a topic when nothing follows it.
    """
    topics: list[Topic] = []
    unit = ""
    unit_has_topics = True
    pending_unit: Topic | None = None
    for raw in syllabus.splitlines():
        line = raw.strip().lstrip("-*•").strip()
        if not line:
            continue
        m = _UNIT_LINE.match(line)
        if m:
            if pending_unit and not unit_has_topics:
                topics.append(pending_unit)
            title = m.group(4).strip() or line
            unit = title.split(":")[0].strip()
            unit_has_topics = False
            name, _, kw = title.partition(":")
            pending_unit = Topic(name.strip(), unit, [k.strip() for k in re.split(r"[,;]", kw) if k.strip()])
            continue
        name, _, kw = line.partition(":")
        keywords = [k.strip() for k in re.split(r"[,;]", kw) if k.strip()]
        # A long comma list with no colon is a list of subtopics.
        if not kw and line.count(",") >= 2:
            for part in line.split(","):
                if part.strip():
                    topics.append(Topic(part.strip(), unit))
        else:
            topics.append(Topic(name.strip(), unit, keywords))
        unit_has_topics = True
    if pending_unit and not unit_has_topics:
        topics.append(pending_unit)
    return [t for t in topics if t.name]


# ------------------------------------------------------------- vectors


def _sbert_vectors(texts: list[str]) -> np.ndarray | None:
    if EMBEDDINGS != "sbert":
        return None
    try:
        from sentence_transformers import SentenceTransformer
    except ImportError:
        return None
    global _SBERT
    try:
        _SBERT  # type: ignore[name-defined]
    except NameError:
        _SBERT = SentenceTransformer("all-MiniLM-L6-v2")
    return np.asarray(_SBERT.encode(texts, normalize_embeddings=True))


def _tfidf(texts: list[str], fit_on: list[str] | None = None):
    vec = TfidfVectorizer(
        tokenizer=tokenize,
        lowercase=False,
        token_pattern=None,
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=1,
    )
    vec.fit(fit_on if fit_on is not None else texts)
    return vec, vec.transform(texts)


# ------------------------------------------------------------- input rows


@dataclass
class Q:
    id: int
    paper_id: int
    number: str
    text: str
    context: str
    marks: float | None
    section: str = ""
    figures: list[int] = field(default_factory=list)

    @property
    def full(self) -> str:
        return f"{self.context} {self.text}".strip()


@dataclass
class P:
    id: int
    year: int
    label: str


# ------------------------------------------------------------- assignment


def assign_syllabus(questions: list[Q], topics: list[Topic]) -> list[str]:
    docs = [t.document for t in topics]
    texts = [q.full for q in questions]
    sbert = _sbert_vectors(docs + texts)
    if sbert is not None:
        sims = sbert[len(docs):] @ sbert[: len(docs)].T
        threshold = 0.25
    else:
        vec, mat = _tfidf(docs + texts)
        sims = cosine_similarity(mat[len(docs):], mat[: len(docs)])
        threshold = 0.06

    # Keyword / topic-name phrase hits are a strong signal TF-IDF can miss
    # when a question uses only one word of a multi-word topic.
    norm_q = [f" {_normalize(t)} " for t in texts]
    for j, topic in enumerate(topics):
        phrases = {_normalize(p) for p in [topic.name, *topic.keywords]}
        phrases = {p for p in phrases if p}
        name_words = set(_normalize(topic.name).split())
        for i, nq in enumerate(norm_q):
            hits = sum(1 for p in phrases if f" {p} " in nq)
            word_hits = sum(1 for w in name_words if f" {w} " in nq)
            sims[i, j] += 0.15 * min(hits, 3) + 0.04 * word_hits

    out = []
    for i in range(len(questions)):
        j = int(np.argmax(sims[i]))
        out.append(topics[j].name if sims[i, j] >= threshold else UNMAPPED)
    return out


def _cluster_label(center: np.ndarray, terms: np.ndarray, used: set[str]) -> str:
    picked: list[str] = []
    top = float(center.max()) if center.size else 0.0
    for idx in np.argsort(center)[::-1]:
        # Only words that are actually typical of the group.
        if center[idx] <= 0 or center[idx] < 0.3 * top:
            break
        term = terms[idx]
        if any(term in p or p in term for p in picked):
            continue
        picked.append(term)
        if len(picked) == 3:
            break
    base = ", ".join(picked) or "misc"
    label, n = base, 2
    while label in used:
        label, n = f"{base} ({n})", n + 1
    used.add(label)
    return label


MISC = "Miscellaneous (one-off questions)"


def assign_auto(questions: list[Q]) -> list[str]:
    """Group questions without a syllabus.

    Average-linkage clustering on cosine distance: questions only join a group
    when they genuinely share vocabulary. Questions that match nothing go to
    a "miscellaneous" bucket instead of being forced into a misleading topic.
    """
    texts = [q.full for q in questions]
    n = len(texts)
    if n < 3:
        return ["All questions"] * n
    vec, mat = _tfidf(texts)
    if mat.shape[1] < 2:
        return ["All questions"] * n
    sbert = _sbert_vectors(texts)
    data = sbert if sbert is not None else mat.toarray()
    threshold = 0.75 if sbert is not None else 0.9
    labels = AgglomerativeClustering(
        n_clusters=None, metric="cosine", linkage="average", distance_threshold=threshold
    ).fit_predict(data)

    terms = vec.get_feature_names_out()
    sizes = Counter(labels.tolist())
    used: set[str] = set()
    names: dict[int, str] = {}
    for c, size in sizes.most_common():
        if size < 2:
            names[c] = MISC
            continue
        members = np.where(labels == c)[0]
        center = np.asarray(mat[members].mean(axis=0)).ravel()
        names[c] = _cluster_label(center, terms, used).strip()
    return [names[int(c)] for c in labels]


# ------------------------------------------------------------- repeats


def find_repeats(questions: list[Q], topics: list[str]) -> list[dict]:
    """Groups of near-identical questions asked in different papers."""
    if len(questions) < 2:
        return []
    texts = [q.text for q in questions]
    sbert = _sbert_vectors(texts)
    if sbert is not None:
        sims = sbert @ sbert.T
        threshold = 0.82
    else:
        _, mat = _tfidf(texts)
        sims = cosine_similarity(mat)
        threshold = 0.55

    parent = list(range(len(questions)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    idx_i, idx_j = np.where(np.triu(sims, k=1) >= threshold)
    for i, j in zip(idx_i.tolist(), idx_j.tolist()):
        if questions[i].paper_id != questions[j].paper_id and len(tokenize(texts[i])) >= 2:
            parent[find(i)] = find(j)

    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(len(questions)):
        groups[find(i)].append(i)

    out = []
    for members in groups.values():
        papers = {questions[i].paper_id for i in members}
        if len(papers) < 2:
            continue
        topic = Counter(topics[i] for i in members).most_common(1)[0][0]
        out.append({"times": len(papers), "topic": topic, "question_ids": [questions[i].id for i in members]})
    out.sort(key=lambda g: (-g["times"], -len(g["question_ids"])))
    return out


# ------------------------------------------------------------- main entry


def _trend(counts: list[int]) -> str:
    """Compare how often the topic shows up in the newer half vs the older half.

    Uses presence per paper, not counts, so one paper with three questions on a
    topic doesn't make it look like a trend.
    """
    if len(counts) < 4 or sum(counts) == 0:
        return "steady"
    half = len(counts) // 2
    older, newer = counts[:half], counts[-half:]
    change = sum(1 for c in newer if c) / len(newer) - sum(1 for c in older if c) / len(older)
    if change >= 0.5:
        return "rising"
    if change <= -0.5:
        return "fading"
    return "steady"


def analyze(papers: list[P], questions: list[Q], syllabus: str) -> dict:
    papers = sorted(papers, key=lambda p: (p.year, p.label, p.id))
    paper_order = {p.id: i for i, p in enumerate(papers)}
    questions = [q for q in questions if q.paper_id in paper_order]
    topics_def = parse_syllabus(syllabus)
    mode = "syllabus" if topics_def else "auto"

    result: dict = {
        "mode": mode,
        "papers": [{"id": p.id, "year": p.year, "label": p.label} for p in papers],
        "paper_count": len(papers),
        "question_count": len(questions),
        "topics": [],
        "units": [],
        "repeats": [],
        "questions": [],
        "types": {},
        "marks_known": 0,
    }
    if not questions:
        return result

    if mode == "syllabus":
        topic_of = assign_syllabus(questions, topics_def)
    else:
        topic_of = assign_auto(questions)
    unit_of_topic = {t.name: t.unit for t in topics_def}

    # Missing marks: assume the paper's typical (median) marks so weighting stays fair.
    known = [q.marks for q in questions if q.marks]
    fallback = float(np.median(known)) if known else 1.0
    marks = [q.marks if q.marks else fallback for q in questions]
    total_marks = sum(marks)
    types = [classify_type(q.text) for q in questions]

    n_papers = len(papers)
    per_topic: dict[str, dict] = {}
    for i, q in enumerate(questions):
        name = topic_of[i]
        t = per_topic.setdefault(
            name,
            {"name": name, "unit": unit_of_topic.get(name, ""), "count": 0, "marks": 0.0,
             "per_paper": [0] * n_papers, "marks_per_paper": [0.0] * n_papers,
             "types": Counter(), "question_ids": []},
        )
        col = paper_order[q.paper_id]
        t["count"] += 1
        t["marks"] += marks[i]
        t["per_paper"][col] += 1
        t["marks_per_paper"][col] += marks[i]
        t["types"][types[i]] += 1
        t["question_ids"].append(q.id)

    # Syllabus topics that never came up are worth showing too.
    for topic in topics_def:
        per_topic.setdefault(
            topic.name,
            {"name": topic.name, "unit": topic.unit, "count": 0, "marks": 0.0,
             "per_paper": [0] * n_papers, "marks_per_paper": [0.0] * n_papers,
             "types": Counter(), "question_ids": []},
        )

    recent = max(1, min(3, n_papers))
    max_share = max((t["marks"] / total_marks for t in per_topic.values()), default=1) or 1
    topics_out = []
    for t in per_topic.values():
        appeared = [i for i, c in enumerate(t["per_paper"]) if c]
        rate = len(appeared) / n_papers
        share = t["marks"] / total_marks if total_marks else 0
        recent_rate = sum(1 for c in t["per_paper"][-recent:] if c) / recent
        priority = 0.45 * rate + 0.35 * (share / max_share) + 0.20 * recent_rate
        last = appeared[-1] if appeared else None
        trend = _trend(t["per_paper"])
        topics_out.append({
            "name": t["name"],
            "unit": t["unit"],
            "count": t["count"],
            "marks": round(t["marks"], 1),
            "marks_share": round(share, 4),
            "papers_appeared": len(appeared),
            "appearance_rate": round(rate, 3),
            "last_seen": papers[last].year if last is not None else None,
            "last_seen_label": papers[last].label if last is not None else None,
            "trend": trend,
            # A regular (>= half the papers) that skipped the latest paper but
            # isn't simply dying out (a fading topic is not "due").
            "due": n_papers >= 3 and rate >= 0.5 and t["per_paper"][-1] == 0 and trend != "fading",
            "priority": round(priority, 4) if t["count"] else 0,
            "per_paper": t["per_paper"],
            "marks_per_paper": [round(m, 1) for m in t["marks_per_paper"]],
            "types": dict(t["types"].most_common()),
            "question_ids": t["question_ids"],
        })
    topics_out.sort(key=lambda t: (t["name"] in (UNMAPPED, MISC), -t["priority"], -t["count"], t["name"]))
    result["topics"] = topics_out

    if topics_def:
        units: dict[str, dict] = {}
        for t in topics_out:
            u = units.setdefault(t["unit"] or "No unit", {"name": t["unit"] or "No unit", "count": 0, "marks": 0.0})
            u["count"] += t["count"]
            u["marks"] += t["marks"]
        result["units"] = sorted(
            ({**u, "marks": round(u["marks"], 1), "marks_share": round(u["marks"] / total_marks, 4)} for u in units.values()),
            key=lambda u: -u["marks"],
        )

    result["repeats"] = find_repeats(questions, topic_of)
    result["types"] = dict(Counter(types).most_common())
    result["marks_known"] = len(known)
    result["questions"] = [
        {"id": q.id, "paper_id": q.paper_id, "number": q.number, "text": q.text,
         "marks": q.marks, "topic": topic_of[i], "type": types[i], "section": q.section,
         "figures": q.figures}
        for i, q in enumerate(questions)
    ]
    return result
