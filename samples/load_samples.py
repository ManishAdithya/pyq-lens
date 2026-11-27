"""Load the sample Operating Systems papers into a running PYQ Lens server.

    python samples/load_samples.py                 # http://127.0.0.1:8000
    python samples/load_samples.py https://your-site.example

Uses only the standard library, so it runs with any Python 3.10+.
"""

import json
import sys
import urllib.request
import uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")


def call(method: str, path: str, data: bytes | None = None, content_type: str | None = None):
    req = urllib.request.Request(BASE + "/api" + path, data=data, method=method)
    if content_type:
        req.add_header("Content-Type", content_type)
    with urllib.request.urlopen(req) as res:
        return json.loads(res.read() or b"null")


def multipart(fields: dict[str, str], file_field: str, path: Path) -> tuple[bytes, str]:
    boundary = uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    parts.append(
        f'--{boundary}\r\nContent-Disposition: form-data; name="{file_field}"; filename="{path.name}"\r\n'
        "Content-Type: application/pdf\r\n\r\n".encode()
        + path.read_bytes()
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


def main() -> None:
    pdfs = sorted(HERE.glob("OS_*.pdf"))
    if not pdfs:
        sys.exit("No sample PDFs found. Run: python samples/make_samples.py")
    syllabus = (HERE / "OS_syllabus.txt").read_text(encoding="utf-8")
    body = json.dumps({"name": "Operating Systems (sample)", "code": "CS301", "syllabus": syllabus}).encode()
    subject = call("POST", "/subjects", body, "application/json")
    for pdf in pdfs:
        _, year, month = pdf.stem.split("_")
        data, ctype = multipart({"year": year, "label": f"{month[:3]} {year}"}, "file", pdf)
        paper = call("POST", f"/subjects/{subject['id']}/papers", data, ctype)
        print(f"  {paper['label']}: {paper['question_count']} questions")
    print(f"Done. Open {BASE}/#/s/{subject['id']}")


if __name__ == "__main__":
    main()
