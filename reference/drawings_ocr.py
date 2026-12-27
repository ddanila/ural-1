"""Machine reading of the indexed diagrams, for searching and cross-checking.

A detector built from line shapes cuts out every element box and label. The
small OCR model picks the orientation. A local vision model then reads the
cuts from numbered sheets, since it invents text when shown a whole drawing.
Wires are not traced. Results go to the ignored ocr/drawings/<scan>.json with
boxes as [x, y, width, height] in pixels of the turned scan. Existing files
are kept, so an interrupted run resumes.

This is a draft for searching. On the 39 functional diagrams read by eye, the
model found 371 of 832 element names. It also invents names for empty cells
and reads text on facing pages. Never cite it without the scan.

Needs Ollama on this computer with the model named in MODEL.
"""

import base64
import csv
import json
import sys
import time
import urllib.request

import cv2
import numpy as np

import recognize
from description_ocr import scan, sources
from recognize import ROOT, initialize

MODEL = "qwen3.5:9b"
OUT = ROOT / "ocr/drawings"
ORDER = ["functional", "overview", "timing", "cell", "wiring", "layout", "table"]
PROMPTS = {
    "box": (
        "Numbered cells cut from a 1957 Russian logic diagram. Each cell is one "
        "element: its type in Cyrillic letters, then a two-digit element number at "
        "lower right, often smudged. Types are У, К, И, Рг, См, Сч, ГИ, ДС, КН, and "
        "Сп2, Сп3, Сп4, Сб2, Сб3, Сб4. A digit may stand before the type. Write the "
        "type, a space and the element number, and always give your best reading."
    ),
    "label": (
        "Numbered cells cut from a 1957 Russian logic diagram. Each cell holds a "
        "handwritten label in Cyrillic letters, digits and hyphens. A piece of a "
        "wire or arrow may show. Common signals are А1-А7, Б1-Б11, И1-И5, Дл1-Дл4, "
        "Нр1, Нр2, Сд, Ср, Вд, Фр, Гр, С50, С100, С120, С2048. Wire references join "
        "block, element and number with hyphens. Give the exact text of every cell, "
        "or an empty string if it has no text."
    ),
}


def ruled(ink, length):
    """Keep only straight horizontal and vertical strokes."""
    return cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((1, length), np.uint8)) | cv2.morphologyEx(
        ink, cv2.MORPH_OPEN, np.ones((length, 1), np.uint8)
    )


def plate(gray):
    """Blank the film background and return the ruled frame with its offset."""
    small = cv2.resize(gray, None, fx=0.1, fy=0.1, interpolation=cv2.INTER_AREA)
    # A wide window spares boxes with heavy, smudged lettering.
    dark = (cv2.blur(small, (25, 25)) < 120).astype(np.uint8)
    dark = cv2.dilate(dark, np.ones((15, 15), np.uint8))
    gray = gray.copy()
    gray[cv2.resize(dark, gray.shape[::-1], interpolation=cv2.INTER_NEAREST) > 0] = 255
    lines = cv2.dilate(ruled((gray < 128).astype(np.uint8), 90), np.ones((7, 7), np.uint8))
    lines = cv2.morphologyEx(lines, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    shapes = cv2.findContours(lines, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    areas = [r for r in map(cv2.boundingRect, shapes) if max(r[2:]) > 250]
    if not any(w * h > 0.1 * gray.size for _, _, w, h in areas):
        return gray, 0, 0
    # A faded frame breaks into pieces, so keep every long ruled shape. Shapes
    # one stroke wide at the rim of the scan are page edges.
    rows, columns = gray.shape
    inner = [
        (x, y, w, h) for x, y, w, h in areas
        if not (min(w, h) < 60 and (x < 90 or y < 90 or x + w > columns - 90 or y + h > rows - 90))
    ]
    x, y = min(r[0] for r in inner), min(r[1] for r in inner)
    w, h = max(r[0] + r[2] for r in inner) - x, max(r[1] + r[3] for r in inner) - y
    left, top = max(0, x - 60), max(0, y - 60)
    return gray[top : y + h + 60, left : x + w + 60], left, top


def frame(gray):
    """The largest ruled shape: the frame of the plate, or a good part of it."""
    lines = cv2.dilate(ruled((gray < 128).astype(np.uint8), 90), np.ones((7, 7), np.uint8))
    lines = cv2.morphologyEx(lines, cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8))
    shapes = cv2.findContours(lines, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    whole = (0, 0, gray.shape[1], gray.shape[0])
    return max(map(cv2.boundingRect, shapes), key=lambda r: r[2] * r[3], default=whole)


def segment(gray):
    """Find element boxes and the labels outside them."""
    ink = (gray < 128).astype(np.uint8)
    lines = cv2.dilate(ruled(ink, 48), np.ones((5, 5), np.uint8))
    closed = cv2.morphologyEx(lines, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    shapes, tree = cv2.findContours(closed, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    boxes = []
    for shape, (_, _, _, parent) in zip(shapes, tree[0] if tree is not None else []):
        x, y, w, h = cv2.boundingRect(shape)
        if parent >= 0 and 40 < w < 230 and 40 < h < 170 and cv2.contourArea(shape) > 0.8 * w * h:
            boxes.append((x + 3, y + 3, w - 6, h - 6))
    rest = ink & (1 - lines)
    for x, y, w, h in boxes:
        rest[max(y - 14, 0) : y + h + 14, max(x - 14, 0) : x + w + 14] = 0
    keep = np.zeros_like(rest)
    for x, y, w, h, area in cv2.connectedComponentsWithStats(rest)[2][1:]:
        if area >= 25 and 3 <= h <= 75 and w <= 140:
            keep[y : y + h, x : x + w] |= rest[y : y + h, x : x + w]
    grown = cv2.dilate(keep, np.ones((9, 23), np.uint8))
    labels = []
    for x, y, w, h, _ in cv2.connectedComponentsWithStats(grown)[2][1:]:
        solid = keep[y : y + h, x : x + w].mean()
        if h >= 28 and w >= 38 and not (w < 60 and solid > 0.45):  # skip arrowheads
            labels.append((x, y, w, h))
    return boxes, labels


def quick(gray, box):
    x, y, w, h = box
    cut = cv2.copyMakeBorder(gray[y : y + h, x : x + w], 20, 20, 20, 20, cv2.BORDER_CONSTANT, value=255)
    result = recognize.engine(cv2.cvtColor(cut, cv2.COLOR_GRAY2BGR), use_det=False)
    return (result.txts[0], float(result.scores[0])) if result.txts else ("", 0.0)


def upright(gray):
    """Choose the turn whose labels the small model reads best."""
    best = None
    for turn in range(4):
        cut, left, top = plate(np.ascontiguousarray(np.rot90(gray, -turn)))
        # Only labels inside the frame vote: the facing page may lie the other way.
        x, y, w, h = frame(cut)
        inside = [b for b in segment(cut)[1] if x < b[0] < x + w - b[2] and y < b[1] < y + h - b[3]]
        labels = sorted(inside, key=lambda b: -b[2])[:40]
        good = sum(len(t) for t, s in (quick(cut, b) for b in labels) if s > 0.75)
        if best is None or good > best[0]:
            best = good, turn, cut, left, top
    return best


def sheet(gray, items, columns=3, width=330, height=110):
    cells = []
    for number, (x, y, w, h) in enumerate(items, 1):
        cut = gray[y : y + h, x : x + w]
        k = min((width - 75) / w, (height - 20) / h, 1.6)
        cut = cv2.resize(cut, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
        cell = np.full((height, width), 255, np.uint8)
        cell[10 : 10 + cut.shape[0], 65 : 65 + cut.shape[1]] = cut
        cv2.putText(cell, f"{number}:", (4, 60), 0, 0.8, 110, 2)
        cell[-1], cell[:, -1] = 180, 180
        cells.append(cell)
    while len(cells) % columns:
        cells.append(np.full((height, width), 255, np.uint8))
    return np.vstack([np.hstack(cells[i : i + columns]) for i in range(0, len(cells), columns)])


def ask(image, kind, count):
    """Read one sheet. The reply format allows exactly one answer per cell."""
    names = [str(n) for n in range(1, count + 1)]
    body = {
        "model": MODEL,
        "stream": False,
        "think": False,
        "format": {"type": "object", "properties": {n: {"type": "string"} for n in names}, "required": names},
        "messages": [{
            "role": "user",
            "content": PROMPTS[kind],
            "images": [base64.b64encode(cv2.imencode(".png", image)[1]).decode()],
        }],
        "options": {"temperature": 0, "num_predict": 1500, "num_ctx": 8192},
    }
    request = urllib.request.Request(
        "http://localhost:11434/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request, timeout=300) as reply:
        text = json.load(reply)["message"]["content"]
    try:
        cells = json.loads(text)
    except json.JSONDecodeError:  # cut off by the length limit
        return [None] * count
    return [cells[n].strip() for n in names]


def read(source, number):
    _, turn, gray, left, top = upright(scan(source, number))
    # Elements are about 70 pixels wide on full-size plates, less on fold-outs.
    counts = {k: sum(0.75 < w / h < 1.33 for _, _, w, h in segment(enlarge(gray, k))[0]) for k in (1, 1.5)}
    scale = 1.5 if counts[1.5] > 1.3 * counts[1] + 2 else 1
    gray = enlarge(gray, scale)
    result = []
    for kind, found in zip(("box", "label"), segment(gray)):
        inked = [b for b in found if b[2] < 1500 and (gray[b[1] : b[1] + b[3], b[0] : b[0] + b[2]] < 128).mean() > 0.03]
        size = {"box": 8, "label": 18}[kind]
        for start in range(0, len(inked), size):
            part = inked[start : start + size]
            texts = ask(sheet(gray, part), kind, len(part))
            for text, b in zip(texts, part):
                place = [round(b[0] / scale) + left, round(b[1] / scale) + top, round(b[2] / scale), round(b[3] / scale)]
                small, score = quick(gray, b)
                result.append({"kind": kind, "box": place, "text": text, "small": small, "score": round(score, 3)})
    return {"turn": 90 * turn, "model": MODEL, "items": result}


def enlarge(gray, k):
    return gray if k == 1 else cv2.resize(gray, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)


def jobs():
    with (ROOT / "description/diagrams.csv").open(encoding="utf-8") as f:
        kinds = {r["figure"]: ORDER.index(r["kind"]) for r in csv.DictReader(f)}
    with (ROOT / "description/pages.csv").open(encoding="utf-8") as f:
        found = []
        for r in csv.DictReader(f):
            shown = [kinds[g] for g in r["figures"].split() if g in kinds]
            if shown:
                found.append((min(shown), r["file"], int(r["pdf"])))
    return sorted(found)


if __name__ == "__main__":
    initialize()
    OUT.mkdir(parents=True, exist_ok=True)
    files = {("A" if "100001-0" in s.name else "B"): s for s, _ in sources()}
    wanted = [(0, a[0], int(a[1:])) for a in sys.argv[1:]] or jobs()
    failed = 0
    for done, (_, file, number) in enumerate(wanted, 1):
        path = OUT / f"{file}{number:04d}.json"
        if path.exists():
            continue
        start = time.time()
        try:
            data = read(files[file], number)
        except (OSError, cv2.error) as error:
            failed += 1
            print("FAILED", file, number, repr(error), flush=True)
            continue
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        tmp.replace(path)
        print(f"{done} of {len(wanted)} {file}{number} turn {data['turn']} items {len(data['items'])} {time.time() - start:.0f}s", flush=True)
    print("finished, failed", failed)
