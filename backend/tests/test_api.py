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
