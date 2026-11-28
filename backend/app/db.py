"""Database models. SQLite locally, any Postgres (Neon, Supabase) when hosted.

Only extracted text is stored, never the uploaded PDFs, so a free-tier
database (~500 MB) holds thousands of papers.
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    Text,
    create_engine,
    inspect,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

from .config import DATABASE_URL

_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Subject(Base):
    __tablename__ = "subjects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    code: Mapped[str] = mapped_column(String(50), default="")
    # One topic per line, optional "Topic: keyword, keyword". Lines starting
    # with "Unit" or "#" group the topics under them.
    syllabus: Mapped[str] = mapped_column(Text, default="")
    owner_id: Mapped[str | None] = mapped_column(String(255), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    # lazy="selectin": a level of the tree loads in ONE query (all papers, then
    # all their questions, then all their figure ids) instead of one query per
    # row. With the database far from the server, per-row queries cost seconds.
    papers: Mapped[list["Paper"]] = relationship(
        back_populates="subject", cascade="all, delete-orphan", order_by="Paper.year", lazy="selectin"
    )


class Paper(Base):
    __tablename__ = "papers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subject_id: Mapped[int] = mapped_column(ForeignKey("subjects.id", ondelete="CASCADE"), index=True)
    year: Mapped[int] = mapped_column(Integer)
    label: Mapped[str] = mapped_column(String(120), default="")
    filename: Mapped[str] = mapped_column(String(255), default="")
    page_count: Mapped[int] = mapped_column(Integer, default=0)
    ocr_used: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    subject: Mapped[Subject] = relationship(back_populates="papers")
    questions: Mapped[list["Question"]] = relationship(
        back_populates="paper", cascade="all, delete-orphan", order_by="Question.position", lazy="selectin"
    )


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    paper_id: Mapped[int] = mapped_column(ForeignKey("papers.id", ondelete="CASCADE"), index=True)
    position: Mapped[int] = mapped_column(Integer, default=0)
    number: Mapped[str] = mapped_column(String(30), default="")
    text: Mapped[str] = mapped_column(Text)
    # Stem of the parent question ("Consider the page reference string ...")
    # when this is a sub-part; used for topic matching, not shown as the question.
    context: Mapped[str] = mapped_column(Text, default="")
    marks: Mapped[float | None] = mapped_column(Float, nullable=True)
    section: Mapped[str] = mapped_column(String(60), default="")

    paper: Mapped[Paper] = relationship(back_populates="questions")
    figures: Mapped[list["Figure"]] = relationship(
        back_populates="question", cascade="all, delete-orphan", order_by="Figure.id", lazy="selectin"
    )


class Figure(Base):
    """A diagram / table cut out of a photographed paper (JPEG, ~10-40 KB)."""

    __tablename__ = "figures"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), index=True)
    mime: Mapped[str] = mapped_column(String(40), default="image/jpeg")
    # Deferred: loading questions brings figure ids only; the image bytes are
    # read just when /api/figures/{id} serves one.
    data: Mapped[bytes] = mapped_column(LargeBinary, deferred=True)

    question: Mapped[Question] = relationship(back_populates="figures")


def init_db() -> None:
    with engine.begin() as connection:
        Base.metadata.create_all(connection)
        if "owner_id" not in {column["name"] for column in inspect(connection).get_columns("subjects")}:
            if connection.dialect.name == "postgresql":
                connection.execute(text("ALTER TABLE subjects ADD COLUMN IF NOT EXISTS owner_id VARCHAR(255)"))
            else:
                connection.execute(text("ALTER TABLE subjects ADD COLUMN owner_id VARCHAR(255)"))
        connection.execute(text("CREATE INDEX IF NOT EXISTS ix_subjects_owner_id ON subjects (owner_id)"))
