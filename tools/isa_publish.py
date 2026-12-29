"""Build the English and Russian manuals and cards as HTML, and as PDF with `pdf`.

`stamp` records that every Russian chapter matches the current English one.
Run it after reviewing the translation.
"""

import csv
import hashlib
import html
import os
import re
import subprocess
import sys
import tempfile

from catalog import CREDIT, ISA, REPOSITORY, ROOT
from isa_entries import ENTRIES, PROGRAMS
from isa_figures import FIGURES
from isa_text import ABOUT, BOOKS, CARD, CARDKEY, GLOSSARY, GUIDE, LABELS, MAP, NOTATION, OPEN

DIR, OUT = ROOT / "isa", ROOT / "build/isa"
VERSION = (DIR / "VERSION").read_text().strip()
TAG = f"isa-v{VERSION}"
NAMES = [p.name for p in sorted((DIR / "en").glob("*.md"))]
CAT = {r["op"]: r for r in ISA}
IDLE = [r["op"] for r in ISA if r["op"] not in ENTRIES]
CITE = re.compile(r"\b([ABTKMZY])(\d{1,3})\b")
# Pages for the choice of reading, beyond those in the catalogue.
EXTRA = {
    "01": "T35 T37", "02": "T34", "03": "T38 T39", "04": "T40", "05": "T42 T45 T139", "06": "Y213 T45",
    "07": "T50 T149", "12": "Y216", "15": "T164", "16": "T68 B323", "17": "T68", "20": "T69", "23": "Z11",
    "24": "M132 B433", "25": "M132", "26": "T70", "30": "B443 B445", "31": "B357", "32": "Z9", "37": "M121",
}  # fmt: skip


def family(op):
    if op in IDLE or op == "00":
        return 5
    groups = ("21 22 23 24 25 30 37", "01 03 04 05 06 07 10 26", "02 15 16 17 20", "11 12 13 14", "31 32 34")
    return next(i for i, codes in enumerate(groups) if op in codes.split())


def folios():
    pages = {}
    reference = ROOT / "reference"
    for row in csv.DictReader((reference / "scans.csv").open(encoding="utf-8")):
        pages[row["source"] + row["scan"]] = row["folio"]
    for row in csv.DictReader((reference / "description/pages.csv").open(encoding="utf-8")):
        pages[row["file"] + row["pdf"]] = row["pages"]
    for row in csv.DictReader((reference / "books/pages.csv").open(encoding="utf-8")):
        if row["book"] == "Y":
            pages["Y" + row["pdf"]] = row["folio"]
    # The Krinitsky excerpt has its last two pages in reverse order. Smolnikov’s scan starts one page early.
    pages |= {f"K{i}": str(225 + i) for i in range(23, 33)} | {"K33": "259", "K34": "258"}
    pages |= {f"M{i}": str(i - 1) for i in range(2, 325)}
    return pages


FOLIO = folios()


def chapter(lang, name):
    text = (DIR / lang / name).read_text(encoding="utf-8")
    if lang == "ru":
        mark, text = text.split("\n", 1)
        sha = hashlib.sha256((DIR / "en" / name).read_bytes()).hexdigest()
        if mark != f"<!-- source-sha256: {sha} -->":
            sys.exit(f"isa/ru/{name} is not reviewed against the English text. See tools/isa_publish.py.")
    return text


def stamp():
    for name in NAMES:
        path = DIR / "ru" / name
        text = re.sub(r"\A<!--.*?-->\n", "", path.read_text(encoding="utf-8"))
        sha = hashlib.sha256((DIR / "en" / name).read_bytes()).hexdigest()
        path.write_text(f"<!-- source-sha256: {sha} -->\n{text}", encoding="utf-8")


def cited(text, seen):
    """Link every page citation to the register in Appendix A."""

    def link(match):
        key = match[0]
        assert FOLIO.get(key, "-") != "-", f"no printed page for {key}"
        seen.add(key)
        return f'<a href="#page-{key[0]}">{key}</a>'

    # Leave tags alone. Only running text holds citations.
    parts = re.split(r"(<[^>]+>)", text)
    return "".join(p if p.startswith("<") else CITE.sub(link, p) for p in parts)


def table(head, rows, css=""):
    top = "".join(f"<th>{v}</th>" for v in head)
    body = "".join("<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>" for row in rows)
    return f'<table class="{css}"><thead><tr>{top}</tr></thead><tbody>{body}</tbody></table>'


def grid(t, link=True):
    legend = "".join(f'<span class="f{i}">{name}</span>' for i, name in enumerate(t["legend"]))
    body = ""
    for start in range(0, 32, 8):
        body += "<tr>"
        for i in range(start, start + 8):
            op = f"{i:02o}"
            row = CAT[op]
            href = f' href="#op-{op if op in ENTRIES else "00"}"' if link else ""
            body += f'<td class="f{family(op)}"><a{href}><small>{op}</small><b>{row["en"]}</b><span>{row["ru"]}</span></a></td>'
        body += "</tr>"
    return f'<div class="legend">{legend}</div><div class="map"><table class="matrix ops">{body}</table></div>'


def symbol(syntax, op, lang):
    """The entry heading in the assembler’s two spellings."""
    name, _, operand = syntax.partition(" ")
    return syntax, f"{CAT[op]['ru']} {operand}".strip()


def state(values, t):
    show = []
    for key, value in values.items():
        if key == "w":
            show.append(f"ω {value}")
        elif key == "key":
            show.append(f"{t['key']} {value} {t['on']}")
        elif key in ("next", "last"):
            show.append(f"{'0103' if key == 'next' else '0104'} {value[:2]} {value[2:]}")
        elif key == "zone":
            show.append(f"{t['tape']} " + ", ".join(value))
        elif key == "drum":
            show.append("; ".join(f"{0o400 + 2 * i:04o} {v}" for i, v in enumerate(value)))
        elif key == "command":
            show.append(f"{t['nextword']} {value[:2]} {value[2:]}")
        elif key == "io":
            show.append(value[0].upper() if value[0] == "feed" else value[1])
        elif key != "stop":
            show.append(f"{key} {value}")
    return " &nbsp;·&nbsp; ".join(show)


CONDITION = {
    "S ← R shifted by n places, left if S > 0, right if S < 0": "S ← R со сдвигом на n разрядов, влево при S > 0, вправо при S < 0",
    "bits 19–24 of S": "разряды 19–24 S", "with the sign of": "со знаком", "without φ": "без φ",
    "S shifted to": "S со сдвигом до", "shift count": "величина сдвига", "complement of": "дополнение", "indexing on": "изменение адреса включено",
    "for one fetch": "на одну выборку", "next command": "следующая команда", "line feed": "новая строка", "printer": "печать",
    "if key k is on": "если ключ k включён", "tape zone": "зона ленты", "drum": "барабан", "; stop": "; останов", " or ": " или ",
    "AND": "И", "XOR": "≠", "OR": "ИЛИ", "if ": "если ", "tape": "лента", "key k": "ключ k",
}  # fmt: skip


def local(text, lang):
    if lang == "ru":
        for a, b in CONDITION.items():
            text = text.replace(a, b)
        assert not re.search(r"[a-z]{3}", text), text
    return html.escape(text)


def duration(entry, t):
    if entry["tacts"] is None:
        return t["varies"]
    n = entry["tacts"]
    # The example for KEY takes the skip. The plain command is one tact.
    return f"1–2 {t['tacts']}" if "key" in entry["before"] else f"{n} {t['tact'] if n == 1 else t['tacts']}"


def item(op, lang, seen):
    t, row, entry = LABELS[lang], CAT[op], ENTRIES[op]
    codes = [op] + (IDLE if op == "00" else [])
    latin, soviet = symbol(entry["syntax"], op, lang)
    keys = " ".join(CAT[c][k] for c in codes for k in ("op", "en", "ru"))
    pages = " ".join(dict.fromkeys(row["sources"] + EXTRA.get(op, "").split()))
    word = f"{entry['word'][:2]} {entry['word'][2:]}"
    before, after = state(entry["before"], t), state(entry["after"], t)
    if op == "37":
        after += " &nbsp;·&nbsp; " + ("stop" if lang == "en" else "останов")
    reads = f"<b>{t['reads']}</b>{local(entry['reads'], lang)} &nbsp; " if entry["reads"] else ""
    effect = f"<p>{local(entry['effect'], lang)}</p>" if entry["effect"] else ""
    example = word + (f" &nbsp;·&nbsp; {before}" if before else "") + (f"<br>→ {after}" if after else "")
    return f'''<article id="op-{op}" data-keys="{html.escape(keys)} {html.escape(row["description"])}">
    <h2>{latin} <small>{soviet} · {op}</small></h2>
    <p>{reads}<b>ω</b>{t["omega"][row["omega"]]} &nbsp; <b>φ</b>{t["phi"][row["phi"]]} &nbsp; {duration(entry, t)}</p>
    {effect}<p>{entry[lang]}</p><p class="example">{example}</p>
    <p class="quiet">{cited(pages, seen)}</p></article>'''


def listing(name, lang):
    t, case = LABELS[lang], PROGRAMS[name]
    rows = []
    for address, word, source, en, ru in case["lines"]:
        latin, _, operand = source.partition(" ")
        op = next(r["op"] for r in ISA if r["en"] == latin.lstrip("-"))
        soviet = ("−" if latin[0] == "-" else "") + f"{CAT[op]['ru']} {operand}"
        rows.append((address, f"{word[:2]} {word[2:]}", f"{source.replace('-', '−')} &nbsp; ({soviet.strip()})", en if lang == "en" else ru))
    return table(t["listing"], rows)


def prose(name, lang, seen):
    import markdown

    body = chapter(lang, name)
    body = re.sub(r"^PROGRAM (\w+)$", lambda m: listing(m[1], lang), body, flags=re.M)
    body = re.sub(r"^FIGURE (\w+)$", lambda m: FIGURES[m[1]](lang), body, flags=re.M)
    body = re.sub(r"^(Sources|Источники) · (.*)$", lambda m: f'<p class="quiet">{m[1]} · {m[2]}</p>', body, flags=re.M)
    return cited(markdown.markdown(body, extensions=["tables"]), seen)


def cover(lang):
    t = LABELS[lang]
    colors = ("#83d8c6", "#f5a380", "#98bce6", "#eac861", "#dfaeec", "#456078")
    marks = "".join(
        f'<rect x="{i % 16 * 44}" y="{i // 16 * 44}" width="34" height="34" rx="3" fill="{colors[family(f"{i:02o}")]}"/>'
        for i in range(32)
    )
    other = "Урал-1 · Система команд" if lang == "en" else "Ural-1 · Instruction Set Architecture"
    return f"""<div><h1>{t["name"]}</h1><h2>{t["title"]}</h2><p>{t["lead"]}</p>
    <p><b>{t["brand"]}</b><br>{CREDIT}</p></div>
    <svg viewBox="0 0 700 80" role="img" aria-label="{t["map"]}">{marks}</svg>
    <p>{t["edition"]} &nbsp; / &nbsp; {VERSION}<br>{other}</p>"""


def points(lang, seen, part):
    out = ""
    for title, books, used, pages in part:
        out += f"""<div class="finding"><h2>{title}</h2><p>{books}</p>
        <p class="probe">{used}</p><p class="quiet">{cited(pages, seen)}</p></div>"""
    return out


def manual(lang):
    """All sheets as (id, header label, body, css class). The page register comes last to know what was cited."""
    t, seen = LABELS[lang], set()
    link = f'<a href="{REPOSITORY}/tree/{TAG}">{REPOSITORY.removeprefix("https://")}</a>'
    sheets = [("cover", t["title"], cover(lang), "cover")]
    about = ABOUT[lang].replace("CREDIT", CREDIT).replace("LINK", link)
    sheets.append(("about", t["preamble"], f"<h1>{t['about']}</h1>{about}", ""))
    main = []
    for name in NAMES:
        main.append((name[:-3], f"{t['chapter']} {name[:2]}", prose(name, lang, seen), ""))
    main.append(("map", t["index"], f"<h1>{t['map']}</h1>{grid(t)}{MAP[lang]}", ""))
    main.append(("notation", t["ref"], f"<h1>{t['notation']}</h1>{NOTATION[lang]}", ""))
    order, step = list(ENTRIES), 4
    for i in range(0, len(order), step):
        ops = order[i : i + step]
        body = "".join(item(op, lang, seen) for op in ops)
        main.append((f"group-{i}", t["ref"], f"<h1>{t['codes']} {ops[0]} – {ops[-1]}</h1>{body}", "group"))
    late = []
    for i in range(0, len(OPEN[lang]), step):
        part, sheet = OPEN[lang][i : i + step], i // step
        head = t["open"] + (f" · {sheet + 1}" if sheet else "")
        late.append((f"open-{sheet}", f"{t['appendix']} C", f"<h1>{head}</h1>{points(lang, seen, part)}", ""))
    terms = [(en, ru, sign) for en, ru, sign in GLOSSARY]
    head = ("English", "Русский", "") if lang == "en" else ("Английский", "Русский", "")
    glossary = ("terms", f"{t['appendix']} B", f"<h1>{t['terms']}</h1>{table(head, terms, 'compact')}", "")
    register = ""
    for letter, names in BOOKS.items():
        keys = sorted((k for k in seen if k[0] == letter), key=lambda k: int(k[1:]))
        if keys:
            cells = " &nbsp;·&nbsp; ".join(f"{k} → {FOLIO[k]}" for k in keys)
            register += f'<tr id="page-{letter}"><td>{letter}</td><td><b>{names[lang == "ru"]}</b><br>{cells}</td></tr>'
    note = {
        "en": "The scan page comes first and the printed page after the arrow. The editions, files and checksums are in ",
        "ru": "Сначала указана страница скана, после стрелки — печатная. Издания, файлы и контрольные суммы перечислены в ",
    }[lang]
    note += f'<a href="{REPOSITORY}/blob/{TAG}/reference/README.md">reference/README.md</a>.'
    pages = ("pages", f"{t['appendix']} A", f'<h1>{t["pages"]}</h1><p>{note}</p><table class="pages"><tbody>{register}</tbody></table>', "")
    main += [pages, glossary, *late]
    toc = []
    for key, _, body, css in main:
        if css == "group" and key != "group-0" or key in ("open-1", "open-2"):
            continue
        title = t["ref"] if css == "group" else re.search("<h1>(.*?)</h1>", body)[1]
        toc.append(f'<a href="#{key}"><b>{len(toc) + 1:02}</b>{title}</a>')
    body = f'<h1>{t["contents"]}</h1><div class="contents">{"".join(toc)}</div>{GUIDE[lang]}'
    return [*sheets, ("contents", t["guide"], body, ""), *main]


def card(lang):
    t = LABELS[lang]
    front = f"<h1>{t['cardmap']}</h1>{grid(t, link=False)}{CARD[lang]}"
    rows = []
    for op, entry in ENTRIES.items():
        row = CAT[op]
        latin, soviet = symbol(entry["syntax"], op, lang)
        tacts = "…" if entry["tacts"] is None else "1–2" if "key" in entry["before"] else entry["tacts"]
        effect = local(entry["effect"], lang) or "—"
        code = op + ("*" if op == "00" else "")
        rows.append((code, soviet, latin, effect, t["omega"][row["omega"]], "φ" if row["phi"] else "", tacts))
    note = f"* {t['idle']}: {', '.join(IDLE)}. {CARDKEY[lang]}"
    back = f"<h1>{t['families']}</h1>{table(t['head'], rows)}<p>{note}</p>"
    return [("recto", t["front"], front, "card"), ("verso", t["back"], back, "card")]


def render(parts, lang, full):
    t = LABELS[lang]
    nav = script = ""
    if full:
        links = [("contents", t["name"].upper()), ("map", t["map"]), ("notation", t["notation"]), ("open-0", t["open"]), ("terms", t["terms"])]
        nav = "<nav>" + "".join(f'<a href="#{k}">{v}</a>' for k, v in links)
        nav += f'<input type="search" aria-label="{t["search"]}" placeholder="{t["search"]}" data-none="{t["none"]}">'
        nav += '<div id="matches" aria-live="polite"></div></nav>'
        script = f"<script>{(DIR / 'templates/search.js').read_text()}</script>"
    content = nav
    for number, (key, label, body, css) in enumerate(parts, 1):
        content += f'''<section id="{key}" class="{css}"><header><span>{t["name"]}</span><span>{label}</span></header>
        {body}<footer><span>ISA · {VERSION} &nbsp; / &nbsp; {lang.upper()}</span><span>{t["origin"]} · {CREDIT}</span>
        <span>{number:02}</span></footer></section>'''
    ids = re.findall(' id="([^"]+)"', content)
    missing = set(re.findall('href="#([^"]+)"', content)) - set(ids)
    assert len(set(ids)) == len(ids) and not missing, missing
    return f"""<!doctype html><html lang="{lang}"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width,initial-scale=1"><meta name="author" content="LLM, Danila Sukharev">
    <title>{t["name"]} · {t["title"]} · {CREDIT}</title><style>{(DIR / "templates/manual.css").read_text()}</style>
    <body>{content}{script}</body></html>"""


def pdf(name, count):
    target = OUT / f"{name}.pdf"
    with tempfile.TemporaryDirectory() as profile:
        command = [os.environ.get("CHROME", "google-chrome"), "--headless", "--disable-gpu", "--disable-background-networking"]
        command += [f"--user-data-dir={profile}", "--no-pdf-header-footer", f"--print-to-pdf={target}"]
        subprocess.run([*command, (OUT / f"{name}.html").as_uri()], check=True, timeout=80)
    text = subprocess.check_output(["pdftotext", "-layout", target, "-"], text=True)
    pages = text.split("\f")[:-1]
    if len(pages) != count:
        sys.exit(f"{name}: {len(pages)} printed pages for {count} sheets")
    for number, page in enumerate(pages, 1):
        if VERSION not in page or CREDIT.lower() not in page.lower() or "\ufffd" in page:
            sys.exit(f"{name}: page {number} lacks its version or credit line, or has a missing glyph")
    absent = [r["op"] for r in ISA if r["ru"] not in text or r["en"] not in text]
    if absent:
        sys.exit(f"{name}: operations missing from the print {absent}")
    print(name, count, "pages")


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "html"
    if mode == "stamp":
        return stamp()
    OUT.mkdir(parents=True, exist_ok=True)
    for lang in ("en", "ru"):
        for kind, parts in (("isa", manual(lang)), ("card", card(lang))):
            name = f"ural-{kind}" + ("-ru" if lang == "ru" else "")
            (OUT / f"{name}.html").write_text(render(parts, lang, kind == "isa"), encoding="utf-8")
            if mode == "pdf":
                pdf(name, len(parts))


if __name__ == "__main__":
    main()
