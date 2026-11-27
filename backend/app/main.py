"""PYQ Lens API. Serves the built frontend at "/" when it exists."""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import analysis
from .config import CORS_ORIGINS, FRONTEND_DIST, MAX_UPLOAD_MB, UPLOAD_KEY
from .db import Paper, Question, SessionLocal, Subject, init_db
from .extract import ExtractError, extract_file, ocr_available
from .splitter import split_questions



@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title="PYQ Lens", version="0.1.0", lifespan=lifespan)
if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware, allow_origins=CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"]
    )


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def require_key(x_upload_key: str | None = Header(default=None)) -> None:
    if UPLOAD_KEY and x_upload_key != UPLOAD_KEY:
        raise HTTPException(401, "This action needs the upload key.")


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
    }


def _get(db: Session, model, obj_id: int):
    obj = db.get(model, obj_id)
    if obj is None:
        raise HTTPException(404, f"{model.__name__} not found")
    return obj


# ------------------------------------------------------------------ routes


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "ocr": ocr_available(), "upload_key_required": bool(UPLOAD_KEY)}


@app.get("/api/subjects")
def list_subjects(db: Session = Depends(get_db)) -> list[dict]:
    paper_counts = dict(db.execute(select(Paper.subject_id, func.count(Paper.id)).group_by(Paper.subject_id)).all())
    q_counts = dict(
        db.execute(
            select(Paper.subject_id, func.count(Question.id)).join(Question).group_by(Paper.subject_id)
        ).all()
    )
    subjects = db.scalars(select(Subject).order_by(Subject.name)).all()
    return [_subject_dict(s, paper_counts.get(s.id, 0), q_counts.get(s.id, 0)) for s in subjects]


@app.post("/api/subjects", dependencies=[Depends(require_key)], status_code=201)
def create_subject(body: SubjectIn, db: Session = Depends(get_db)) -> dict:
    s = Subject(name=body.name.strip(), code=body.code.strip(), syllabus=body.syllabus)
    db.add(s)
    db.commit()
    return _subject_dict(s)


@app.get("/api/subjects/{subject_id}")
def get_subject(subject_id: int, db: Session = Depends(get_db)) -> dict:
    s = _get(db, Subject, subject_id)
    return _subject_dict(s, len(s.papers), sum(len(p.questions) for p in s.papers))


@app.patch("/api/subjects/{subject_id}", dependencies=[Depends(require_key)])
def update_subject(subject_id: int, body: SubjectPatch, db: Session = Depends(get_db)) -> dict:
    s = _get(db, Subject, subject_id)
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(s, key, value.strip() if key != "syllabus" else value)
    db.commit()
    return _subject_dict(s, len(s.papers))


@app.delete("/api/subjects/{subject_id}", dependencies=[Depends(require_key)], status_code=204, response_class=Response, response_model=None)
def delete_subject(subject_id: int, db: Session = Depends(get_db)) -> None:
    db.delete(_get(db, Subject, subject_id))
    db.commit()


@app.get("/api/subjects/{subject_id}/papers")
def list_papers(subject_id: int, db: Session = Depends(get_db)) -> list[dict]:
    s = _get(db, Subject, subject_id)
    return [_paper_dict(p, len(p.questions)) for p in sorted(s.papers, key=lambda p: (p.year, p.label))]


@app.post("/api/subjects/{subject_id}/papers", dependencies=[Depends(require_key)], status_code=201)
async def upload_paper(
    subject_id: int,
    year: int = Form(..., ge=1950, le=2100),
    label: str = Form(""),
    text: str = Form(""),
    file: UploadFile | None = File(None),
    db: Session = Depends(get_db),
) -> dict:
    _get(db, Subject, subject_id)
    warnings: list[str] = []
    filename, pages, ocr_used = "", 0, False

    if file is not None and file.filename:
        data = await file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
        if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(413, f"File is larger than {MAX_UPLOAD_MB} MB.")
        try:
            extracted = extract_file(file.filename, data)
        except ExtractError as exc:
            raise HTTPException(422, str(exc)) from exc
        raw, filename, pages, ocr_used = extracted.text, file.filename, extracted.pages, extracted.ocr_used
        warnings += extracted.warnings
    elif text.strip():
        raw = text
    else:
        raise HTTPException(422, "Upload a file or paste the paper's text.")

    parsed = split_questions(raw)
    if not parsed:
        warnings.append(
            "No numbered questions were found. Check that the paper uses numbering like "
            "'Q1', '1.' or '1)', or add the questions by hand."
        )

    paper = Paper(
        subject_id=subject_id, year=year, label=label.strip() or str(year),
        filename=filename[:255], page_count=pages, ocr_used=ocr_used,
    )
    paper.questions = [
        Question(position=i, number=q.number, text=q.text, context=q.context, marks=q.marks, section=q.section)
        for i, q in enumerate(parsed)
    ]
    db.add(paper)
    db.commit()
    return {**_paper_dict(paper, len(parsed)), "warnings": warnings}


@app.patch("/api/papers/{paper_id}", dependencies=[Depends(require_key)])
def update_paper(paper_id: int, body: PaperPatch, db: Session = Depends(get_db)) -> dict:
    p = _get(db, Paper, paper_id)
    for key, value in body.model_dump(exclude_none=True).items():
        setattr(p, key, value)
    db.commit()
    return _paper_dict(p, len(p.questions))


@app.delete("/api/papers/{paper_id}", dependencies=[Depends(require_key)], status_code=204, response_class=Response, response_model=None)
def delete_paper(paper_id: int, db: Session = Depends(get_db)) -> None:
    db.delete(_get(db, Paper, paper_id))
    db.commit()


@app.get("/api/papers/{paper_id}/questions")
def list_questions(paper_id: int, db: Session = Depends(get_db)) -> list[dict]:
    return [_question_dict(q) for q in _get(db, Paper, paper_id).questions]


@app.post("/api/papers/{paper_id}/questions", dependencies=[Depends(require_key)], status_code=201)
def add_question(paper_id: int, body: QuestionIn, db: Session = Depends(get_db)) -> dict:
    p = _get(db, Paper, paper_id)
    q = Question(
        position=max((x.position for x in p.questions), default=-1) + 1,
        number=body.number, text=body.text.strip(), marks=body.marks,
    )
    p.questions.append(q)
    db.commit()
    return _question_dict(q)


@app.patch("/api/questions/{question_id}", dependencies=[Depends(require_key)])
def update_question(question_id: int, body: QuestionPatch, db: Session = Depends(get_db)) -> dict:
    q = _get(db, Question, question_id)
    data = body.model_dump(exclude_unset=True)
    for key, value in data.items():
        if key == "text" and value is not None:
            value = value.strip()
        setattr(q, key, value)
    db.commit()
    return _question_dict(q)


@app.delete("/api/questions/{question_id}", dependencies=[Depends(require_key)], status_code=204, response_class=Response, response_model=None)
def delete_question(question_id: int, db: Session = Depends(get_db)) -> None:
    db.delete(_get(db, Question, question_id))
    db.commit()


@app.get("/api/subjects/{subject_id}/analysis")
def subject_analysis(subject_id: int, db: Session = Depends(get_db)) -> dict:
    s = _get(db, Subject, subject_id)
    papers = [analysis.P(p.id, p.year, p.label) for p in s.papers]
    questions = [
        analysis.Q(q.id, q.paper_id, q.number, q.text, q.context, q.marks, q.section)
        for p in s.papers for q in p.questions
    ]
    result = analysis.analyze(papers, questions, s.syllabus)
    result["subject"] = _subject_dict(s, len(papers), len(questions))
    result["generated_at"] = datetime.now(timezone.utc).isoformat()
    return result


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
