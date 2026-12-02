"""A PDF that holds several exam papers is split into one paper per exam.

The pages are made-up papers in the usual layout. Pages of a PDF keep their
order; a new paper starts at an exam header, or where the numbering starts
again at question 1 (a paper whose header was not read).
"""

import fitz
import pytest

from app.pages import group_pages

MID = """B.Tech MID-TERM Examination
Semester 5
Academic Year (2023-2024)
Maximum Marks: 50  Duration: 90 minutes
Q1. Explain the process state diagram. [10 Marks]
Q2. Compare threads and processes. [10 Marks]
Q3. Explain context switching. [10 Marks]"""
MID_2 = """Q4. Explain the critical section problem. [10 Marks]
Q5. Explain semaphores with an example. [10 Marks]
End of Question Paper"""
END = """B.Tech END-SEMESTER Examination
Semester 5
Academic Year (2024-2025)
Maximum Marks: 100  Duration: 3 Hours
Q1. Explain paging with a neat diagram. [10 Marks]
Q2. Explain the Banker's algorithm. [10 Marks]"""
END_2 = """Q3. Explain demand paging. [10 Marks]
Q4. Compare FIFO and LRU page replacement. [10 Marks]"""
NO_HEADER = """Q1. Explain deadlock prevention. [10 Marks]
Q2. Explain disk scheduling. [10 Marks]
Q3. Explain RAID levels. [10 Marks]"""

PAGES = [MID, MID_2, END, END_2, NO_HEADER]


def make_pdf(pages):
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((50, 60), text, fontsize=10)
    return doc.tobytes()


def test_one_pdf_with_three_exams_becomes_three_papers():
    g = group_pages(PAGES, ["a.pdf"] * len(PAGES))
    assert [grp["pages"] for grp in g["groups"]] == [[0, 1], [2, 3], [4]]
    assert [grp["label"] for grp in g["groups"]] == ["Mid-Term Sem 5 2023-24", "End-Sem Sem 5 2024-25", ""]
    assert [grp["year"] for grp in g["groups"]] == [2023, 2024, None]
    # The third paper was found from its numbering alone: the user should check it.
    assert [p["guessed"] for p in g["pages"]] == [False, False, False, False, True]


def test_a_pdf_with_one_exam_stays_one_paper():
    g = group_pages([END, END_2], ["b.pdf", "b.pdf"])
    assert [grp["pages"] for grp in g["groups"]] == [[0, 1]]


def test_a_jumbled_pdf_is_matched_like_photos():
    # Scanner apps save a pile of photos in any order: here a continuation page
    # comes first. The pages are matched to their papers and put in order.
    g = group_pages([END_2, MID_2, MID, END], ["c.pdf"] * 4)
    assert sorted(grp["pages"] for grp in g["groups"]) == [[2, 1], [3, 0]]
    assert {grp["label"] for grp in g["groups"]} == {"Mid-Term Sem 5 2023-24", "End-Sem Sem 5 2024-25"}


def test_pdfs_and_photos_together():
    texts = [MID, END, MID_2, END_2]
    g = group_pages(texts, [None, "d.pdf", None, "d.pdf"])
    groups = {tuple(grp["pages"]) for grp in g["groups"]}
    assert groups == {(0, 2), (1, 3)}


@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as c:
        yield c


def test_api_open_read_group_and_save(client):
    sid = client.post("/api/subjects", json={"name": "PDF split"}).json()["id"]
    r = client.post(f"/api/subjects/{sid}/pdf", files={"file": ("all-papers.pdf", make_pdf(PAGES), "application/pdf")})
    assert r.status_code == 200, r.text
    opened = r.json()
    assert len(opened["pages"]) == len(PAGES)
    assert all(src.startswith("data:image/jpeg;base64,") for src in opened["pages"])

    texts = []
    for n in range(len(PAGES)):
        r = client.post(f"/api/subjects/{sid}/pdf/{opened['token']}/{n}")
        assert r.status_code == 200, r.text
        texts.append(r.json()["text"])
    assert "context switching" in texts[0]

    g = client.post("/api/group", json={"texts": texts, "sources": [opened["token"]] * len(texts)}).json()
    assert [grp["pages"] for grp in g["groups"]] == [[0, 1], [2, 3], [4]]

    for grp, year in zip(g["groups"], [2023, 2024, 2025]):
        r = client.post(
            f"/api/subjects/{sid}/papers/from-pages",
            json={"year": year, "label": grp["label"] or str(year), "texts": [texts[i] for i in grp["pages"]]},
        )
        assert r.status_code == 201, r.text
    counts = sorted(p["question_count"] for p in client.get(f"/api/subjects/{sid}/papers").json())
    assert counts == [3, 4, 5]


def test_api_rejects_unknown_pdf_and_page(client):
    sid = client.post("/api/subjects", json={"name": "PDF errors"}).json()["id"]
    assert client.post(f"/api/subjects/{sid}/pdf/deadbeef/0").status_code == 404
    token = client.post(f"/api/subjects/{sid}/pdf", files={"file": ("x.pdf", make_pdf([END]), "application/pdf")}).json()["token"]
    assert client.post(f"/api/subjects/{sid}/pdf/{token}/5").status_code == 422
    bad = client.post(f"/api/subjects/{sid}/pdf", files={"file": ("x.pdf", b"not a pdf", "application/pdf")})
    assert bad.status_code == 422
