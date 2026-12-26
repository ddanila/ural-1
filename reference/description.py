"""Index and search the four-volume technical description.

Without arguments, check the published registers. This needs no scans.
--build regenerates them from local OCR, --search finds text in that OCR.
"""

import argparse
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "description"
FILES = {
    "A": ("cia-rdp81-01043r004100100001-0", 586),
    "B": ("cia-rdp81-01043r004100090001-2", 579),
}
# Volume I runs backwards. These are the first scans of stamped sheets 67 to 1,
# read by eye. The figures belonging to a sheet follow its text.
SHEETS = [
    31, 32, 33, 34, 35, 38, 39, 40, 41, 42, 43, 51, 64, 70, 71, 75, 88, 95, 105,
    110, 114, 134, 146, 147, 152, 159, 165, 169, 180, 183, 184, 198, 201, 205,
    208, 211, 214, 216, 217, 218, 219, 220, 225, 226, 227, 228, 229, 231, 232,
    233, 238, 239, 240, 241, 242, 244, 245, 246, 249, 257, 258, 260, 261, 262,
    263, 264, 265,
]
# Runs of consecutive scans: file, first, last, volume, first and last printed
# page, direction, and the side photographed squarely.
RUNS = [
    ("A", 269, 463, "II", 3, 201, 1, "right"),
    ("A", 467, 586, "II", 4, 200, -1, "left"),
    ("B", 4, 217, "IV", 3, 207, 1, "both"),
    ("B", 223, 363, "III", 4, 263, 1, "left"),
    ("B", 366, 577, "III", 3, 263, -1, "right"),
]
CHAPTERS = {"I": (1, 6), "II": (7, 8), "III": (9, 13), "IV": (14, 20)}
# Captions start with a capital. Citations in running text do not.
CAPTION = re.compile(
    r"(?:[PRFГРЯ][иuiйlaв]\w{0,2}|F[1q]\w?)\W{0,3}(\d{1,2})\s?[.,]\s?(\d{1,2})(?!\d)"
)
# Highest figure number in each chapter, from the captions.
LAST = {
    1: 2, 2: 7, 3: 3, 4: 28, 5: 43, 6: 3, 7: 2, 8: 75, 9: 36, 10: 16, 11: 17,
    12: 60, 13: 12, 14: 29, 15: 19, 16: 7, 17: 6, 18: 17, 19: 18, 20: 36,
}
COLUMNS = ["file", "pdf", "volume", "pages", "basis", "figures"]


def read_csv(name):
    with (DATA / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def readings(file, pdf):
    """Yield (view, x, y, text, score) with positions as page fractions."""
    path = ROOT / "ocr/ppocr/pages" / FILES[file][0] / f"{pdf:04d}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    height, width = data["shape"]
    groups = list(data["readings"].items())
    extra = path.with_suffix(".tiles")
    if extra.exists():
        groups += json.loads(extra.read_text(encoding="utf-8")).items()
    for view, lines in groups:
        w, h = (width, height) if view in ("upright", "mirrored") else (height, width)
        for line in lines:
            if "eclassified" in line["text"]:
                continue
            x = sum(p[0] for p in line["box"]) / 4 / w
            y = sum(p[1] for p in line["box"]) / 4 / h
            yield view, x, y, line["text"].strip(), line["score"]


def numbers(file, pdf):
    """Printed page numbers seen where this run prints them."""
    found = []
    for view, x, y, text, score in readings(file, pdf):
        match = re.fullmatch(r"\W{0,2}(\d{1,3})\W{0,2}", text)
        if view != "upright" or not match or score < 0.6:
            continue
        if y > 0.7:
            found.append((x, y, match[1]))
    if found:
        lowest = max(y for _, y, _ in found)
        found = [n for n in found if lowest - n[1] < 0.03]
    return found


def follow(run):
    """Fit one monotone page sequence to the numbers read in a run."""
    file, first, last, _, low, high, direction, side = run
    seen = {pdf: numbers(file, pdf) for pdf in range(first, last + 1)}
    states = [(n, n + 1) for n in range(low // 2 * 2, high + 1, 2)]
    if direction < 0:
        states.reverse()

    def score(pdf, state):
        total = 0
        for x, _, text in seen[pdf]:
            page = state[x >= 0.5]
            if text == str(page):
                total += 3 if len(text) > 1 else 1.5
            elif len(text) > 1 and str(page).endswith(text):
                total += 1
        return total

    value, trail = [-0.5 * i for i in range(len(states))], []
    for pdf in range(first, last + 1):
        row, back = [], []
        for i, state in enumerate(states):
            # Turning one leaf is free. Skipping further leaves needs evidence.
            best, origin = max(
                (value[k] - 0.5 * max(0, i - k - 1), k) for k in range(i + 1)
            )
            row.append(best + score(pdf, state))
            back.append(origin)
        value = row
        trail.append(back)
    i = max(range(len(states)), key=value.__getitem__)
    result = {}
    for pdf in range(last, first - 1, -1):
        texts = {text for _, _, text in seen[pdf]}
        state = states[i]
        wanted = state if side == "both" else (state[side == "right"],)
        # Turned pages expose part of the facing page. Count it only when its
        # own number stands clear of the edge.
        clear = {t for x, _, t in seen[pdf] if 0.15 < x < 0.86}
        pages = [p for p in state if p in wanted or str(p) in clear]
        pages = [p for p in pages if low <= p <= high]
        basis = "read" if any(str(p) in texts for p in pages) else "sequence"
        result[pdf] = pages, basis
        i = trail[pdf - first][i]
    return result


def figures(file, pdf, volume):
    low, high = CHAPTERS[volume]
    found = set()
    for _, _, _, text, score in readings(file, pdf):
        match = CAPTION.search(text)
        if match and len(text) < 24 and score > 0.5:
            chapter, number = int(match[1]), int(match[2])
            if low <= chapter <= high and 1 <= number <= LAST[chapter]:
                found.add((chapter, number))
    return sorted(found)


def build():
    located = {(run[0], pdf): (run[3], *page) for run in RUNS for pdf, page in follow(run).items()}
    for sheet, (start, stop) in zip(range(67, 0, -1), zip(SHEETS, SHEETS[1:] + [266])):
        for pdf in range(start, stop):
            located["A", pdf] = "I", [sheet], "checked"
    # The other scan of volume II already ties its plates to printed pages.
    with (ROOT / "scans.csv").open(encoding="utf-8") as f:
        plates = {r["illustration"][1:]: r["folio"] for r in csv.DictReader(f)
                  if re.fullmatch(r"F8\.\d+", r["illustration"]) and r["folio"] != "-"}
    plates["8.47"] = "149"
    fixes = {(r["file"], int(r["pdf"])): r for r in read_csv("corrections.csv")}
    with (DATA / "pages.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(COLUMNS)
        for file, (_, count) in FILES.items():
            for pdf in range(1, count + 1):
                volume, pages, basis = located.get((file, pdf), ("-", [], "-"))
                shown = figures(file, pdf, volume) if volume != "-" else []
                row = [file, pdf, volume, " ".join(map(str, pages)) or "-", basis,
                       " ".join(f"{c}.{n}" for c, n in shown)]
                if volume == "II" and basis == "sequence" and len(shown) == 1 and row[5] in plates:
                    row[3:5] = plates[row[5]], "figure"
                fix = fixes.pop((file, pdf), None)
                if fix:
                    if fix["pages"]:
                        row[2:5] = fix["volume"], fix["pages"], "checked"
                    if fix["figures"]:
                        row[5] = fix["figures"].replace("none", "")
                writer.writerow(row)
    assert not fixes, fixes


# Letters this typescript and model confuse, folded to one form for searching.
FOLD = str.maketrans("ёыжкйщвзэoaecpxyтmu", "еннхншвввоаесрхутми")


def fold(text):
    text = re.sub(r"-\s*\n\s*", "", text.casefold())
    text = " ".join(text.split()).replace("ы", "н").replace("ж", "х")
    return text.translate(FOLD)


def search(phrase):
    wanted = fold(phrase)
    for row in read_csv("pages.csv"):
        lines = {}
        for view, x, y, text, _ in readings(row["file"], int(row["pdf"])):
            lines.setdefault(view, []).append((round(y, 2), x, text))
        for view, found in lines.items():
            text = "\n".join(t for _, _, t in sorted(found))
            at = fold(text).find(wanted)
            if at >= 0:
                context = " ".join(re.sub(r"-\s*\n\s*", "", text).split())
                print(f"{row['volume']} p.{row['pages']} ({row['file']}{row['pdf']}): "
                      f"{context[max(0, at - 60) : at + len(wanted) + 100]}")
                break


def check():
    rows = read_csv("pages.csv")
    expected = [(f, str(n)) for f, (_, count) in FILES.items() for n in range(1, count + 1)]
    assert [(r["file"], r["pdf"]) for r in rows] == expected
    pages, shown = {}, {}
    for r in rows:
        assert r["basis"] in {"read", "sequence", "figure", "checked", "-"}, r
        for p in r["pages"].replace("-", "").split():
            pages.setdefault(r["volume"], set()).add(p)
        for f in r["figures"].split():
            chapter, number = map(int, f.split("."))
            low, high = CHAPTERS[r["volume"]]
            assert low <= chapter <= high, r
            shown.setdefault(chapter, set()).add(number)
    gaps = {(r["kind"], r["item"]) for r in read_csv("gaps.csv")}
    missing = set()
    for volume, low, high in (("I", 1, 67), ("II", 3, 201), ("III", 3, 263), ("IV", 3, 207)):
        missing |= {("page", f"{volume} {p}") for p in range(low, high + 1) if str(p) not in pages[volume]}
    for chapter, found in shown.items():
        missing |= {("figure", f"{chapter}.{n}") for n in range(1, LAST[chapter] + 1) if n not in found}
    assert missing == gaps, (sorted(missing - gaps), sorted(gaps - missing))
    diagrams = [r["figure"] for r in read_csv("diagrams.csv")]
    located = {f"{chapter}.{n}" for chapter, found in shown.items() for n in found}
    assert len(set(diagrams)) == len(diagrams) and set(diagrams) <= located
    print(len(rows), "scans,", sum(map(len, pages.values())), "printed pages,",
          sum(map(len, shown.values())), "figures,", len(gaps), "recorded gaps")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build", action="store_true")
    parser.add_argument("--search")
    args = parser.parse_args()
    if args.search:
        search(args.search)
    else:
        if args.build:
            build()
        check()
