"""End-to-end: upload the sample PDFs through the API and check the planted patterns."""

import subprocess
import sys
from pathlib import Path

import pytest

SAMPLES = Path(__file__).resolve().parents[2] / "samples"


@pytest.fixture(scope="module")
def client():
    if not (SAMPLES / "OS_2024_May.pdf").exists():
        subprocess.run([sys.executable, str(SAMPLES / "make_samples.py")], check=True)

    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        yield c


def _upload_all(client, subject_id):
    for pdf in sorted(SAMPLES.glob("OS_*.pdf")):
        _, year, month = pdf.stem.split("_")
        with pdf.open("rb") as fh:
            r = client.post(
                f"/api/subjects/{subject_id}/papers",
                data={"year": year, "label": f"{month[:3]} {year}"},
                files={"file": (pdf.name, fh, "application/pdf")},
            )
        assert r.status_code == 201, r.text
        assert r.json()["question_count"] >= 11, (pdf.name, r.json())


def test_syllabus_mode_finds_planted_patterns(client):
    syllabus = (SAMPLES / "OS_syllabus.txt").read_text(encoding="utf-8")
    sid = client.post("/api/subjects", json={"name": "Operating Systems", "syllabus": syllabus}).json()["id"]
    _upload_all(client, sid)

    a = client.get(f"/api/subjects/{sid}/analysis").json()
    assert a["mode"] == "syllabus"
    assert a["paper_count"] == 6
    topics = {t["name"]: t for t in a["topics"]}

    assert topics["Deadlocks"]["papers_appeared"] == 6
    assert topics["CPU scheduling"]["papers_appeared"] == 6
    assert topics["Page replacement"]["papers_appeared"] == 6
    assert topics["Virtualization"]["trend"] == "rising"
    assert topics["File systems"]["trend"] == "fading"
    assert topics["Disk scheduling"]["due"] is True
    assert not topics["Deadlocks"]["due"]

    top3 = [t["name"] for t in a["topics"][:4]]
    assert "Deadlocks" in top3 and "Page replacement" in top3

    # The page-replacement numerical is asked nearly word for word every year.
    biggest = a["repeats"][0]
    assert biggest["times"] >= 4

    unmatched = topics.get("Other / unmatched", {"count": 0})["count"]
    assert unmatched <= 3, [q["text"] for q in a["questions"] if q["topic"] == "Other / unmatched"]


def test_auto_mode_without_syllabus(client):
    sid = client.post("/api/subjects", json={"name": "OS no syllabus"}).json()["id"]
    _upload_all(client, sid)
    a = client.get(f"/api/subjects/{sid}/analysis").json()
    assert a["mode"] == "auto"
    assert len(a["topics"]) >= 4
    assert a["repeats"]


def test_paste_text_and_edit_question(client):
    sid = client.post("/api/subjects", json={"name": "Paste test"}).json()["id"]
    r = client.post(
        f"/api/subjects/{sid}/papers",
        data={"year": "2023", "text": "1. Explain paging. [5]\n2. Explain segmentation. [5]"},
    )
    assert r.status_code == 201 and r.json()["question_count"] == 2
    pid = r.json()["id"]
    qs = client.get(f"/api/papers/{pid}/questions").json()
    r = client.patch(f"/api/questions/{qs[0]['id']}", json={"marks": 8})
    assert r.json()["marks"] == 8
    assert client.delete(f"/api/questions/{qs[1]['id']}").status_code == 204
    assert len(client.get(f"/api/papers/{pid}/questions").json()) == 1


def test_upload_rejects_empty(client):
    sid = client.post("/api/subjects", json={"name": "Empty"}).json()["id"]
    r = client.post(f"/api/subjects/{sid}/papers", data={"year": "2023"})
    assert r.status_code == 422


def test_fading_topic_is_not_due(client):
    subjects = client.get("/api/subjects").json()
    sid = next(s["id"] for s in subjects if s["name"] == "Operating Systems")
    topics = {t["name"]: t for t in client.get(f"/api/subjects/{sid}/analysis").json()["topics"]}
    assert topics["File systems"]["trend"] == "fading"
    assert topics["File systems"]["due"] is False


def test_several_files_become_one_paper(client):
    sid = client.post("/api/subjects", json={"name": "Multi page"}).json()["id"]
    page1 = b"1. Explain paging with a diagram. [5]\n2. What is a TLB? [2]"
    page2 = b"3. Explain the banker's algorithm. [10]"
    r = client.post(
        f"/api/subjects/{sid}/papers",
        data={"year": "2022", "label": "Dec 2022"},
        files=[("files", ("p1.txt", page1, "text/plain")), ("files", ("p2.txt", page2, "text/plain"))],
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["question_count"] == 3
    assert body["filename"] == "p1.txt (+1 more)"
    assert len(client.get("/api/subjects").json()) >= 1


def test_batch_read_group_and_save(client):
    sid = client.post("/api/subjects", json={"name": "Batch"}).json()["id"]
    header_a = "B.Tech MID-TERM Examination\nSemester 6\nAcademic Year (2025-2026)\nMaximum Marks: 50\nQ1. Explain the bit-band region. [4 Marks]\nQ2. Explain thread mode and handler mode. [4 Marks]"
    header_b = "B.Tech END-SEMESTER Examination\nSemester 5\nAcademic Year (2026-2027)\nDuration - 2 Hours\nQ1. Explain SysTick. [5 Marks]"
    cont_a = "Q3. Explain the link register in exception handling. [6 Marks]"
    texts = []
    for name, body in [("a1.txt", header_a), ("b1.txt", header_b), ("a2.txt", cont_a)]:
        r = client.post(f"/api/subjects/{sid}/read", files={"file": (name, body.encode(), "text/plain")})
        assert r.status_code == 200, r.text
        texts.append(r.json()["text"])
    # Nothing saved yet.
    assert client.get(f"/api/subjects/{sid}/papers").json() == []

    g = client.post("/api/group", json={"texts": texts}).json()
    assert [grp["label"] for grp in g["groups"]] == ["Mid-Term Sem 6 2025-26", "End-Sem Sem 5 2026-27"]
    assert [grp["year"] for grp in g["groups"]] == [2026, 2026]
    assert g["groups"][0]["pages"] == [0, 2]

    for grp in g["groups"]:
        r = client.post(
            f"/api/subjects/{sid}/papers/from-pages",
            json={"year": grp["year"], "label": grp["label"], "texts": [texts[i] for i in grp["pages"]]},
        )
        assert r.status_code == 201, r.text
    papers = client.get(f"/api/subjects/{sid}/papers").json()
    assert sorted(p["question_count"] for p in papers) == [1, 3]


def test_figures_are_saved_with_their_question(client):
    import base64
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("L", (40, 20), 200).save(buf, "JPEG")
    src = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
    fid = "0123456789ab"
    sid = client.post("/api/subjects", json={"name": "Figures"}).json()["id"]
    text = (
        "Q1. Explain the purpose of a dead state in a DFA. [5 Marks]\n"
        "Q2. A DFA with eight states is given below. Minimize it. [10 marks]\n"
        f"[[FIG {fid}]]\n"
        "Q3. State the pumping lemma for regular languages. [3 Marks]"
    )
    r = client.post(
        f"/api/subjects/{sid}/papers/from-pages",
        json={"year": 2025, "label": "Test", "texts": [text], "figures": {fid: src, "ffffffffffff": "junk"}},
    )
    assert r.status_code == 201, r.text
    qs = client.get(f"/api/papers/{r.json()['id']}/questions").json()
    assert [len(q["figures"]) for q in qs] == [0, 1, 0]
    assert "FIG" not in qs[1]["text"] and qs[1]["marks"] == 10
    img = client.get(f"/api/figures/{qs[1]['figures'][0]}")
    assert img.status_code == 200 and img.headers["content-type"] == "image/jpeg"
    a = client.get(f"/api/subjects/{sid}/analysis").json()
    assert [len(q["figures"]) for q in a["questions"]] == [0, 1, 0]


def test_accounts_cannot_access_each_others_workspace(client):
    from fastapi import Header, HTTPException

    from app.auth import current_owner
    from app.db import Figure, Paper, Question, SessionLocal, Subject
    from app.main import app

    def test_owner(x_test_user: str | None = Header(default=None)):
        if x_test_user is None:
            raise HTTPException(401)
        return x_test_user

    with SessionLocal.begin() as db:
        subject = Subject(name="Private", owner_id="alice")
        paper = Paper(year=2025, subject=subject)
        question = Question(number="1", text="Explain deadlock.", paper=paper)
        figure = Figure(question=question, data=b"fixture")
        db.add(figure)
        db.flush()
        sid, pid, qid, fid = subject.id, paper.id, question.id, figure.id

    app.dependency_overrides[current_owner] = test_owner
    try:
        alice = {"X-Test-User": "alice"}
        bob = {"X-Test-User": "bob"}
        assert client.get("/api/subjects").status_code == 401
        assert client.get("/api/subjects", headers=bob).json() == []
        assert [s["id"] for s in client.get("/api/subjects", headers=alice).json()] == [sid]
        for path in (f"/api/subjects/{sid}/analysis", f"/api/papers/{pid}/questions", f"/api/figures/{fid}"):
            assert client.get(path, headers=alice).status_code == 200
            assert client.get(path, headers=bob).status_code == 404
        assert client.patch(f"/api/questions/{qid}", headers=bob, json={"text": "Changed"}).status_code == 404
        assert client.delete(f"/api/papers/{pid}", headers=bob).status_code == 404
        assert client.delete(f"/api/subjects/{sid}", headers=alice).status_code == 204
    finally:
        app.dependency_overrides.pop(current_owner)


def test_analysis_is_cached_until_the_subject_changes(client):
    sid = client.post("/api/subjects", json={"name": "Cache"}).json()["id"]
    r = client.post(f"/api/subjects/{sid}/papers", data={"year": "2023", "text": "1. Explain paging. [5]\n2. Explain segmentation. [5]"})
    pid = r.json()["id"]
    first = client.get(f"/api/subjects/{sid}/analysis").json()
    assert client.get(f"/api/subjects/{sid}/analysis").json()["generated_at"] == first["generated_at"]  # cached
    # Editing a question must invalidate it.
    qid = client.get(f"/api/papers/{pid}/questions").json()[0]["id"]
    client.patch(f"/api/questions/{qid}", json={"text": "Explain demand paging in detail."})
    after_edit = client.get(f"/api/subjects/{sid}/analysis").json()
    assert after_edit["generated_at"] != first["generated_at"]
    assert any(q["text"] == "Explain demand paging in detail." for q in after_edit["questions"])
    # So must a new paper, a deleted paper and a syllabus change.
    client.post(f"/api/subjects/{sid}/papers", data={"year": "2024", "text": "1. Explain thrashing. [5]"})
    assert client.get(f"/api/subjects/{sid}/analysis").json()["paper_count"] == 2
    client.delete(f"/api/papers/{pid}")
    assert client.get(f"/api/subjects/{sid}/analysis").json()["paper_count"] == 1
    patched = client.patch(f"/api/subjects/{sid}", json={"syllabus": "Memory: paging, thrashing"}).json()
    assert patched["paper_count"] == 1 and patched["question_count"] == 1
    assert client.get(f"/api/subjects/{sid}/analysis").json()["mode"] == "syllabus"


def test_ocr_endpoint_reads_without_touching_subjects(client):
    r = client.post("/api/ocr", files={"file": ("p.txt", b"1. Explain paging. [5]\n2. What is a TLB? [2]", "text/plain")})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["text"].startswith("1. Explain paging.")
    assert body["figures"] == [] and body["ocr_used"] is False
    health = client.get("/api/health").json()
    assert health["ocr_url"] == "" and health["ocr_only"] is False
    # A copy run locally never asks people to accept the hosted site's limits.
    assert health["hosted_notice"] is False
