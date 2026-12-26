"""Offline PP-OCRv5 inference on the four-volume technical description.

Raw detections go to the ignored ocr/ppocr/pages/<file>/NNNN.json. A spread can
join upright text to a sideways drawing, and some scans are mirrored. Pages that
read badly upright therefore keep every reading listed in VIEWS. Boxes are
relative to the embedded page image after that transformation. Existing pages
are kept, so an interrupted run resumes.

With --tiles, reread those and other sparse pages in overlapping quarters. Detection
otherwise shrinks a plate until its captions and labels disappear. The result
goes to NNNN.tiles, in the same coordinates as the matching whole-page view.
"""

from concurrent.futures import ProcessPoolExecutor, as_completed
import hashlib
import json
import os
import sys

import cv2
import numpy as np
import pymupdf

import recognize
from recognize import MODELS, OUT, ROOT, initialize

VIEWS = {
    "upright": lambda gray: gray,
    "clockwise": lambda gray: cv2.rotate(gray, cv2.ROTATE_90_CLOCKWISE),
    "counterclockwise": lambda gray: cv2.rotate(gray, cv2.ROTATE_90_COUNTERCLOCKWISE),
    "mirrored": lambda gray: cv2.flip(gray, 1),
}


def sources():
    for line in (ROOT / "technical-description.sha256").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        yield ROOT / name, digest


def scan(source, number):
    """Return the embedded bitonal scan without resampling."""
    with pymupdf.open(source) as book:
        images = book[number - 1].get_images()
        xref = max(images, key=lambda i: i[2] * i[3])[0]
        pix = pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.Pixmap(book, xref))
        gray = np.frombuffer(pix.samples, np.uint8)
        return gray.reshape(pix.height, pix.stride)[:, : pix.width].copy()


def read(gray):
    result = recognize.engine(cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR), use_det=True)
    if not result.txts:
        return []
    return [
        {
            "box": box.round().astype(int).tolist(),
            "text": text,
            "score": round(float(score), 5),
        }
        for box, text, score in zip(
            result.boxes, result.txts, result.scores, strict=True
        )
    ]


def legible(lines):
    """Count confident and total characters outside the release stamp."""
    lines = [r for r in lines if "eclassified" not in r["text"]]
    good = sum(len(r["text"]) for r in lines if r["score"] >= 0.8)
    return good, sum(len(r["text"]) for r in lines)


def page(job):
    source, number = job
    path = OUT / "pages" / source.stem / f"{number:04d}.json"
    if path.exists():
        return
    gray = scan(source, number)
    readings = {"upright": read(gray)}
    good, total = legible(readings["upright"])
    if good < max(400, 0.7 * total):
        for name in list(VIEWS)[1:]:
            readings[name] = read(np.ascontiguousarray(VIEWS[name](gray)))
    data = {"shape": gray.shape, "readings": readings}
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


def tiles(gray):
    """Read overlapping quarters and drop repeats from the shared strips."""
    height, width = gray.shape
    found = []
    for top in (0, int(height * 0.45)):
        for left in (0, int(width * 0.45)):
            part = gray[top : top + int(height * 0.55), left : left + int(width * 0.55)]
            for line in read(np.ascontiguousarray(part)):
                line["box"] = [[x + left, y + top] for x, y in line["box"]]
                found.append(line)
    kept = []
    for line in sorted(found, key=lambda r: -len(r["text"]) * r["score"]):
        x, y = np.mean(line["box"], axis=0)
        if not any(
            min(p[0] for p in k["box"]) <= x <= max(p[0] for p in k["box"])
            and min(p[1] for p in k["box"]) <= y <= max(p[1] for p in k["box"])
            for k in kept
        ):
            kept.append(line)
    return kept


def reread(job):
    source, number = job
    path = OUT / "pages" / source.stem / f"{number:04d}.json"
    target = path.with_suffix(".tiles")
    readings = json.loads(path.read_text(encoding="utf-8"))["readings"]
    # A clean but short reading is often a strip of the facing page beside a
    # sideways plate. A full page of text has about 1800 characters.
    if len(readings) == 1 and legible(readings["upright"])[0] >= 1300:
        return
    # Most sideways plates need a clockwise turn, even where the edge of an
    # upright page beside them holds more text.
    best = max(readings, key=lambda name: legible(readings[name])[0])
    data = json.loads(target.read_text(encoding="utf-8")) if target.exists() else {}
    missing = [n for n in dict.fromkeys(["upright", "clockwise", best]) if n not in data]
    if not missing:
        return
    gray = scan(source, number)
    for name in missing:
        data[name] = tiles(np.ascontiguousarray(VIEWS[name](gray)))
    tmp = path.with_suffix(".tiles.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tmp.replace(target)


def verify():
    pairs = list(sources())
    for line in (ROOT / "MODEL_SHA256SUMS").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        pairs.append((MODELS / name, digest))
    for path, digest in pairs:
        with path.open("rb") as f:
            if hashlib.file_digest(f, "sha256").hexdigest() != digest:
                raise SystemExit(f"Hash mismatch on {path}")


if __name__ == "__main__":
    verify()
    task = reread if "--tiles" in sys.argv[1:] else page
    jobs = []
    for source, _ in sources():
        with pymupdf.open(source) as book:
            jobs.extend((source, n) for n in range(1, len(book) + 1))
    with ProcessPoolExecutor(
        max_workers=min(8, os.cpu_count() or 1), initializer=initialize
    ) as pool:
        for done, job in enumerate(
            as_completed([pool.submit(task, j) for j in jobs]), 1
        ):
            job.result()
            if done % 25 == 0 or done == len(jobs):
                print(done, "of", len(jobs), flush=True)
