"""PYQ Lens API. Serves the built frontend at "/" when it exists."""

from __future__ import annotations

import base64
import binascii
import re
import secrets
import threading
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from collections import OrderedDict

from sqlalchemy import event, func, select
from sqlalchemy.orm import Session, lazyload

from . import analysis
from .config import FRONTEND_DIST, MAX_PAGES, MAX_UPLOAD_MB
from .db import Figure, Paper, Question, SessionLocal, Subject, init_db
from .figures import MARKER_RE as FIG_MARKER
from .extract import ExtractError, extract_file, extract_pdf_page, ocr_available, ocr_engine, open_pdf, pdf_page_preview
from .pages import drop_overlap_duplicates, group_pages, order_pages
from .splitter import split_questions
from .wordfix import build_vocab, fix_spacing, looks_run_together



@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="PYQ Lens", version="0.1.0", lifespan=lifespan)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ------------------------------------------------------------------ schemas


class SubjectIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    code: str = Field(default="", max_length=50)
    syllabus: str = Field(default="", max_length=50_000)


class SubjectPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    code: str | None = Field(default=None, max_length=50)
    syllabus: str | None = Field(default=None, max_length=50_000)


class PaperPatch(BaseModel):
    year: int | None = Field(default=None, ge=1950, le=2100)
    label: str | None = Field(default=None, max_length=120)


class QuestionIn(BaseModel):
    number: str = Field(default="", max_length=30)
    text: str = Field(min_length=1, max_length=10_000)
    marks: float | None = Field(default=None, ge=0, le=200)


class QuestionPatch(BaseModel):
    number: str | None = Field(default=None, max_length=30)
    text: str | None = Field(default=None, min_length=1, max_length=10_000)
    marks: float | None = Field(default=None, ge=0, le=200)


def _subject_dict(s: Subject, paper_count: int = 0, question_count: int = 0) -> dict:
    return {
        "id": s.id, "name": s.name, "code": s.code, "syllabus": s.syllabus,
        "paper_count": paper_count, "question_count": question_count,
    }


def _paper_dict(p: Paper, question_count: int) -> dict:
    return {
        "id": p.id, "subject_id": p.subject_id, "year": p.year, "label": p.label,
        "filename": p.filename, "page_count": p.page_count, "ocr_used": p.ocr_used,
        "question_count": question_count,
    }


def _question_dict(q: Question) -> dict:
    return {
        "id": q.id, "paper_id": q.paper_id, "position": q.position, "number": q.number,
        "text": q.text, "context": q.context, "marks": q.marks, "section": q.section,
        "figures": [f.id for f in q.figures],
    }


def _get(db: Session, model, obj_id: int, shallow: bool = False):
    """Fetch one row by id. `shallow` skips loading the subject's
    papers/questions (one round trip instead of four)."""
    statement = select(model).where(model.id == obj_id)
    if shallow and model is Subject:
        statement = statement.options(lazyload(Subject.papers))
    obj = db.scalar(statement)
    if obj is None:
        raise HTTPException(404, f"{model.__name__} not found")
    return obj


# ------------------------------------------------------------------ routes


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "ocr": ocr_available(), "ocr_engine": ocr_engine()}


@app.get("/api/subjects")
def list_subjects(db: Session = Depends(get_db)) -> list[dict]:
    statement = select(Subject.id)
    subjects = db.scalars(
        select(Subject).where(Subject.id.in_(statement)).options(lazyload(Subject.papers)).order_by(Subject.name)
    ).all()
    paper_counts = dict(db.execute(
        select(Paper.subject_id, func.count(Paper.id)).where(Paper.subject_id.in_(statement)).group_by(Paper.subject_id)
    ).all())
    q_counts = dict(
        db.execute(
            select(Paper.subject_id, func.count(Question.id)).join(Question)
            .where(Paper.subject_id.in_(statement)).group_by(Paper.subject_id)
        ).all()
    )
    return [_subject_dict(s, paper_counts.get(s.id, 0), q_counts.get(s.id, 0)) for s in subjects]


@app.post("/api/subjects", status_code=201)
def create_subject(body: SubjectIn, db: Session = Depends(get_db)) -> dict:
    s = Subject(name=body.name.strip(), code=body.code.strip(), syllabus=body.syllabus)
    db.add(s)
    db.commit()
    return _subject_dict(s)


@app.get("/api/subjects/{subject_id}")
def get_subject(subject_id: int, db: Session = Depends(get_db)) -> dict:
    s = _get(db, Subject, subject_id)
    return _subject_dict(s, len(s.papers), sum(len(p.questions) for p in s.papers))


@app.patch("/api/subjects/{subject_id}")
def update_subject(subject_id: int, body: SubjectPatch, db: Session = Depends(get_db)) -> dict:
    s = _get(db, Subject, subject_id)
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(s, key, value.strip() if key != "syllabus" else value)
    db.commit()
    return _subject_dict(s, len(s.papers), sum(len(p.questions) for p in s.papers))


@app.delete("/api/subjects/{subject_id}", status_code=204, response_class=Response, response_model=None)
def delete_subject(subject_id: int, db: Session = Depends(get_db)) -> None:
    db.delete(_get(db, Subject, subject_id))
    db.commit()


@app.get("/api/subjects/{subject_id}/papers")
def list_papers(subject_id: int, db: Session = Depends(get_db)) -> list[dict]:
    s = _get(db, Subject, subject_id)
    return [_paper_dict(p, len(p.questions)) for p in sorted(s.papers, key=lambda p: (p.year, p.label))]


@app.post("/api/subjects/{subject_id}/papers", status_code=201)
async def upload_paper(
    subject_id: int,
    year: int = Form(..., ge=1950, le=2100),
    label: str = Form(""),
    text: str = Form(""),
    file: UploadFile | None = File(None),
    files: list[UploadFile] | None = File(None),
    db: Session = Depends(get_db),
) -> dict:
    """Add one paper. Send a single `file`, several `files` that are the pages of
    one paper (e.g. phone photos, read in the order sent), or pasted `text`."""
    subject = _get(db, Subject, subject_id)
    warnings: list[str] = []
    uploads = [f for f in ([file] if file else []) + (files or []) if f is not None and f.filename]
    if len(uploads) > MAX_PAGES:
        raise HTTPException(413, f"Too many files for one paper (max {MAX_PAGES}).")

    filename, pages, ocr_used = "", 0, False
    vocab: set[str] | None = None
    figures: dict[str, bytes] = {}
    if uploads:
        texts: list[str] = []
        for up in uploads:
            data = await up.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
            if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
                raise HTTPException(413, f"{up.filename} is larger than {MAX_UPLOAD_MB} MB.")
            try:
                # OCR is slow and CPU-bound; keep it off the event loop.
                extracted = await run_in_threadpool(extract_file, up.filename, data)
            except ExtractError as exc:
                raise HTTPException(422, f"{up.filename}: {exc}" if len(uploads) > 1 else str(exc)) from exc
            page_text = extracted.text
            if extracted.ocr_used:
                if vocab is None:
                    # Words OCR may have run together are split using the syllabus
                    # and the subject's earlier questions as the vocabulary.
                    vocab = build_vocab(subject.syllabus, *(q.text for p in subject.papers for q in p.questions))
                page_text = fix_spacing(page_text, vocab)
            texts.append(page_text)
            figures.update({f.id: f.jpeg for f in extracted.figures})
            pages += extracted.pages
            ocr_used = ocr_used or extracted.ocr_used
            warnings += extracted.warnings
        texts, reordered = order_pages(texts)
        if reordered:
            warnings.append("The pages were put in question-number order (they were uploaded out of order).")
        raw = "\n".join(texts)
        filename = uploads[0].filename if len(uploads) == 1 else f"{uploads[0].filename} (+{len(uploads) - 1} more)"
    elif text.strip():
        raw = text
    else:
        raise HTTPException(422, "Upload a file or paste the paper's text.")

    return _create_paper(db, subject_id, year, label, raw, filename, pages, ocr_used, warnings, figures)


def _create_paper(
    db: Session, subject_id: int, year: int, label: str, raw: str,
    filename: str, pages: int, ocr_used: bool, warnings: list[str],
    figures: dict[str, bytes] | None = None,
) -> dict:
    parsed = split_questions(raw)
    parsed, dropped = drop_overlap_duplicates(parsed)
    if dropped:
        warnings.append(
            f"{dropped} question(s) appeared twice, probably because photos overlap, and were counted once."
        )
    if not parsed:
        warnings.append(
            "No numbered questions were found. Check that the paper uses numbering like "
            "'Q1', '1.' or '1)', or add the questions by hand."
        )

    paper = Paper(
        subject_id=subject_id, year=year, label=label.strip() or str(year),
        filename=filename[:255], page_count=pages, ocr_used=ocr_used,
    )
    figures = figures or {}
    used: set[str] = set()
    questions = []
    for i, q in enumerate(parsed):
        # Each [[FIG id]] marker becomes a stored image on the question it ended
        # up in (a figure in a shared stem goes to the first part only).
        ids = [f for f in FIG_MARKER.findall(f"{q.context} {q.text}") if f in figures and f not in used]
        used.update(ids)
        row = Question(
            position=i, number=q.number, text=_strip_markers(q.text), context=_strip_markers(q.context),
            marks=q.marks, section=q.section,
        )
        row.figures = [Figure(data=figures[f]) for f in ids]
        questions.append(row)
    paper.questions = questions
    db.add(paper)
    db.commit()
    return {**_paper_dict(paper, len(parsed)), "warnings": warnings}


def _strip_markers(text: str) -> str:
    return re.sub(r"\s{2,}", " ", FIG_MARKER.sub(" ", text or "")).strip()


def _decode_figures(items: dict[str, str]) -> dict[str, bytes]:
    out = {}
    for fid, src in items.items():
        if not re.fullmatch(r"[0-9a-f]{12}", fid) or not isinstance(src, str):
            continue
        b64 = src.split(",", 1)[1] if src.startswith("data:") else src
        try:
            data = base64.b64decode(b64, validate=True)
        except (binascii.Error, ValueError):
            continue
        if data[:3] == b"\xff\xd8\xff" and len(data) <= 600_000:  # JPEG only, as made by /read
            out[fid] = data
    return out


# ------------------------------------------------- batch: photos of several papers
#
# 1. POST /read  once per photo (so the UI can show progress and no single
#    request runs long enough to hit a free host's timeout),
# 2. POST /group with all the texts: suggests which photos form which paper,
# 3. POST /papers/from-pages once per paper the user confirms.


MAX_PDF_PAGES = MAX_PAGES * 5  # a PDF can hold several papers


class GroupIn(BaseModel):
    texts: list[str] = Field(min_length=1, max_length=MAX_PDF_PAGES * 2)
    # Which PDF each page came from (its token from /pdf), or null for a photo.
    sources: list[str | None] = Field(default_factory=list, max_length=MAX_PDF_PAGES * 2)


class PagesIn(BaseModel):
    year: int = Field(ge=1950, le=2100)
    label: str = Field(default="", max_length=120)
    texts: list[str] = Field(min_length=1, max_length=MAX_PAGES)
    filenames: list[str] = Field(default_factory=list, max_length=MAX_PAGES)
    ocr_used: bool = False
    # id -> data URL of the figures /read returned for these pages
    figures: dict[str, str] = Field(default_factory=dict, max_length=MAX_PAGES * 6)


@app.post("/api/subjects/{subject_id}/read")
async def read_page(subject_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)) -> dict:
    """Read one photo / PDF / text file and return its text without saving anything."""
    subject = _get(db, Subject, subject_id, shallow=True)  # 404 for an unknown subject
    data = await file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"{file.filename} is larger than {MAX_UPLOAD_MB} MB.")
    try:
        extracted = await run_in_threadpool(extract_file, file.filename or "upload", data)
    except ExtractError as exc:
        raise HTTPException(422, str(exc)) from exc
    return _page_result(db, subject_id, extracted)


def _page_result(db: Session, subject_id: int, extracted) -> dict:
    text = extracted.text
    if extracted.ocr_used and looks_run_together(text):
        # Only text that lost its spaces needs the subject's words as a
        # vocabulary; loading every question costs several database trips.
        full = _get(db, Subject, subject_id)
        vocab = build_vocab(full.syllabus, *(q.text for p in full.papers for q in p.questions))
        text = fix_spacing(text, vocab)
    return {
        "text": text, "pages": extracted.pages, "ocr_used": extracted.ocr_used, "warnings": extracted.warnings,
        "figures": [
            {"id": f.id, "src": "data:image/jpeg;base64," + base64.b64encode(f.jpeg).decode()}
            for f in extracted.figures
        ],
    }


@app.post("/api/group")
def group(body: GroupIn) -> dict:
    """Suggest which page texts belong to which paper (nothing is saved)."""
    return group_pages(body.texts, body.sources)


# PDFs that may hold several papers are read like a pile of photos: /pdf keeps
# the file in memory and returns a preview of each page, then /pdf/{token}/{n}
# reads one page at a time so the screen can show progress.
_PDFS: "OrderedDict[str, tuple[float, bytes]]" = OrderedDict()
_PDFS_LOCK = threading.Lock()
_PDF_KEEP, _PDF_TTL = 8, 2 * 3600


def _pdf_bytes(token: str) -> bytes:
    with _PDFS_LOCK:
        now = time.time()
        for key in [k for k, (t, _) in _PDFS.items() if now - t > _PDF_TTL]:
            del _PDFS[key]
        if token not in _PDFS:
            raise HTTPException(404, "This PDF is no longer open. Add it again.")
        _PDFS.move_to_end(token)
        return _PDFS[token][1]


def _pdf_previews(data: bytes) -> list[str]:
    doc = open_pdf(data)
    try:
        if doc.page_count > MAX_PDF_PAGES:
            raise ExtractError(f"This PDF has {doc.page_count} pages; the most is {MAX_PDF_PAGES}.")
        if doc.page_count == 0:
            raise ExtractError("This PDF has no pages.")
        return ["data:image/jpeg;base64," + base64.b64encode(pdf_page_preview(page)).decode() for page in doc]
    finally:
        doc.close()


@app.post("/api/subjects/{subject_id}/pdf")
async def open_pdf_pages(subject_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)) -> dict:
    """Keep a PDF for page-by-page reading and return a preview of each page."""
    _get(db, Subject, subject_id, shallow=True)
    data = await file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"{file.filename} is larger than {MAX_UPLOAD_MB} MB.")
    try:
        previews = await run_in_threadpool(_pdf_previews, data)
    except ExtractError as exc:
        raise HTTPException(422, f"{file.filename}: {exc}") from exc
    token = secrets.token_hex(8)
    with _PDFS_LOCK:
        _PDFS[token] = (time.time(), data)
        while len(_PDFS) > _PDF_KEEP:
            _PDFS.popitem(last=False)
    return {"token": token, "pages": previews}


@app.post("/api/subjects/{subject_id}/pdf/{token}/{page}")
async def read_pdf_page(subject_id: int, token: str, page: int, db: Session = Depends(get_db)) -> dict:
    """Read one page (0-based) of a PDF opened with /pdf, without saving anything."""
    _get(db, Subject, subject_id, shallow=True)
    data = _pdf_bytes(token)
    try:
        extracted = await run_in_threadpool(extract_pdf_page, data, page)
    except ExtractError as exc:
        raise HTTPException(422, str(exc)) from exc
    return _page_result(db, subject_id, extracted)


@app.post("/api/subjects/{subject_id}/papers/from-pages", status_code=201)
def create_from_pages(subject_id: int, body: PagesIn, db: Session = Depends(get_db)) -> dict:
    """Save one paper from page texts already read with /read, in the order given."""
    _get(db, Subject, subject_id)
    names = [n for n in body.filenames if n]
    filename = names[0] if len(names) == 1 else (f"{names[0]} (+{len(names) - 1} more)" if names else "")
    return _create_paper(
        db, subject_id, body.year, body.label, "\n".join(body.texts), filename, len(body.texts), body.ocr_used, [],
        _decode_figures(body.figures),
    )


@app.get("/api/figures/{figure_id}")
def get_figure(figure_id: int, db: Session = Depends(get_db)) -> Response:
    fig = _get(db, Figure, figure_id)
    return Response(fig.data, media_type=fig.mime, headers={"Cache-Control": "private, no-store"})


@app.patch("/api/papers/{paper_id}")
def update_paper(paper_id: int, body: PaperPatch, db: Session = Depends(get_db)) -> dict:
    p = _get(db, Paper, paper_id)
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(p, key, value)
    db.commit()
    return _paper_dict(p, len(p.questions))


@app.delete("/api/papers/{paper_id}", status_code=204, response_class=Response, response_model=None)
def delete_paper(paper_id: int, db: Session = Depends(get_db)) -> None:
    db.delete(_get(db, Paper, paper_id))
    db.commit()


@app.get("/api/papers/{paper_id}/questions")
def list_questions(paper_id: int, db: Session = Depends(get_db)) -> list[dict]:
    return [_question_dict(q) for q in _get(db, Paper, paper_id).questions]


@app.post("/api/papers/{paper_id}/questions", status_code=201)
def add_question(paper_id: int, body: QuestionIn, db: Session = Depends(get_db)) -> dict:
    p = _get(db, Paper, paper_id)
    q = Question(
        position=max((x.position for x in p.questions), default=-1) + 1,
        number=body.number, text=body.text.strip(), marks=body.marks,
    )
    p.questions.append(q)
    db.commit()
    return _question_dict(q)


@app.patch("/api/questions/{question_id}")
def update_question(question_id: int, body: QuestionPatch, db: Session = Depends(get_db)) -> dict:
    q = _get(db, Question, question_id)
    data = body.model_dump(exclude_unset=True)
    for key, value in data.items():
        if key == "text" and value is not None:
            value = value.strip()
        setattr(q, key, value)
    db.commit()
    return _question_dict(q)


@app.delete("/api/questions/{question_id}", status_code=204, response_class=Response, response_model=None)
def delete_question(question_id: int, db: Session = Depends(get_db)) -> None:
    db.delete(_get(db, Question, question_id))
    db.commit()


@app.get("/api/subjects/{subject_id}/analysis")
def subject_analysis(subject_id: int, db: Session = Depends(get_db)) -> dict:
    subject = _get(db, Subject, subject_id, shallow=True)  # 404 for an unknown subject
    cached = _ANALYSIS_CACHE.get(subject_id)
    if cached is not None and subject.syllabus == cached["subject"]["syllabus"]:
        _ANALYSIS_CACHE.move_to_end(subject_id)
        return cached
    s = _get(db, Subject, subject_id)
    papers = [analysis.P(p.id, p.year, p.label) for p in s.papers]
    questions = [
        analysis.Q(q.id, q.paper_id, q.number, q.text, q.context, q.marks, q.section, [f.id for f in q.figures])
        for p in s.papers for q in p.questions
    ]
    result = analysis.analyze(papers, questions, s.syllabus)
    result["subject"] = _subject_dict(s, len(papers), len(questions))
    result["generated_at"] = datetime.now(timezone.utc).isoformat()
    _ANALYSIS_CACHE[subject_id] = result
    while len(_ANALYSIS_CACHE) > 300:
        _ANALYSIS_CACHE.popitem(last=False)
    return result


# Analysis results, per subject, until any of its papers/questions/figures or
# the subject itself changes. Recomputing means loading every question and
# re-running TF-IDF on a 0.1-CPU server; serving a cached result is instant.
#
# The cache lives in this process's memory and is cleared by the session
# events below, which only see this process's writes. Run ONE worker (the
# default `uvicorn app.main:app`, as in the Dockerfiles): with `--workers N`
# a change made through one worker would leave the others serving stale
# analysis.
_ANALYSIS_CACHE: "OrderedDict[int, dict]" = OrderedDict()


def _subject_of(obj) -> int | None:
    try:
        if isinstance(obj, Subject):
            return obj.id
        if isinstance(obj, Paper):
            return obj.subject_id
        if isinstance(obj, Question):
            return obj.paper.subject_id if obj.paper is not None else None
        if isinstance(obj, Figure):
            return obj.question.paper.subject_id if obj.question is not None else None
    except Exception:  # detached / half-built objects: safer to drop everything
        return -1
    return None


@event.listens_for(SessionLocal, "before_flush")
def _note_changed_subjects(session, _context, _instances) -> None:
    touched = session.info.setdefault("touched_subjects", set())
    for obj in (*session.new, *session.dirty, *session.deleted):
        touched.add(_subject_of(obj))


@event.listens_for(SessionLocal, "after_commit")
def _drop_stale_analysis(session) -> None:
    touched = session.info.pop("touched_subjects", set())
    if -1 in touched:
        _ANALYSIS_CACHE.clear()
        return
    for sid in touched:
        if sid is not None:
            _ANALYSIS_CACHE.pop(sid, None)


# ------------------------------------------------------------- frontend

if FRONTEND_DIST.is_dir():
    (FRONTEND_DIST / "assets").mkdir(exist_ok=True)
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(404)
        candidate = (FRONTEND_DIST / path).resolve()
        if path and candidate.is_file() and FRONTEND_DIST.resolve() in candidate.parents:
            return FileResponse(candidate)
        # index.html must never be cached, or browsers keep loading an old build.
        return FileResponse(FRONTEND_DIST / "index.html", headers={"Cache-Control": "no-cache"})
