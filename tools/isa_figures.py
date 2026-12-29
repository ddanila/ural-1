"""Line drawings for the manual. A chapter places one with a line `FIGURE name`.

Green marks a command and sand a number. Registers are drawn eight units to the bit.
"""

from html import escape

WORDS = {
    "en": dict(
        state="Programmer’s model: the registers and the drum", drum="Drum", command="command", high="high half", low="low half",
        number="number", control="Control unit", unit="Arithmetic unit", pc="command counter", cmd="command register",
        f="loop counter", s="accumulator", r="register", extra="Extra", omega="condition", phi="overflow", code="code",
        address="address", read="read", write="write", scale=("Bar length shows", "the number of bits"),
        address_title="Direct addressing: from the command to the drum cells", written="Written", sign="sign", length="length",
        cell="cell number", cells="Drum cells", half="half word",
    ),
    "ru": dict(
        state="Модель для программиста: регистры и барабан", drum="Барабан", command="команда", high="старшая половина",
        low="младшая половина", number="число", control="Устройство управления", unit="Арифметическое устройство",
        pc="счётчик команд", cmd="регистр команд", f="счётчик цикла", s="сумматор", r="регистр", extra="Доп.",
        omega="признак результата", phi="переполнение", code="код", address="адрес", read="чтение", write="запись",
        scale=("Длина полосы —", "число разрядов"), address_title="Прямая адресация: от команды к ячейкам барабана",
        written="Запись", sign="знак", length="длина", cell="номер ячейки", cells="Ячейки барабана", half="короткое слово",
    ),
}  # fmt: skip


def text(x, y, value, css="", anchor="middle"):
    return f'<text x="{x}" y="{y}" class="{css}" text-anchor="{anchor}">{escape(str(value))}</text>'


def box(x, y, w, h, css=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" class="{css}"/>'


def panel(x, y, w, h, css):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" class="{css}"/>'


def arrow(*points, both=False):
    def tip(a, b):
        dx, dy = ((q > p) - (q < p) for p, q in zip(a, b))
        (x, y), (u, v) = b, (b[0] - 9 * dx, b[1] - 9 * dy)
        return f'<polygon points="{x},{y} {u + 3.6 * dy},{v + 3.6 * dx} {u - 3.6 * dy},{v - 3.6 * dx}"/>'

    line = " ".join(f"{x},{y}" for x, y in points)
    return f'<polyline points="{line}"/>' + tip(*points[-2:]) + (tip(points[1], points[0]) if both else "")


def frame(title, height, body):
    return f'<figure><svg viewBox="0 0 760 {height}" role="img" aria-label="{escape(title)}">{body}</svg></figure>'


def state(lang):
    t = WORDS[lang]
    out = panel(10, 6, 740, 62, "drum") + text(24, 35, t["drum"], "name", "start") + text(24, 53, "2048 × 18", "soft", "start")
    out += box(150, 22, 144, 30, "command") + text(222, 41, t["command"])
    out += box(386, 22, 144, 30, "number") + text(458, 41, t["high"]) + box(530, 22, 144, 30, "number") + text(602, 41, t["low"])
    out += text(682, 41, t["number"], "", "start")
    out += panel(10, 118, 304, 178, "unit") + text(162, 313, t["control"], "soft")
    out += panel(358, 118, 392, 178, "unit") + text(554, 313, t["unit"], "soft")
    # Each control register has its symbol and width on one line and its name below.
    for x, y, bits, symbol, name in ((30, 134, 11, "PC", t["pc"]), (150, 134, 18, "CMD", t["cmd"]), (198, 214, 12, "F", t["f"])):
        out += box(x, y, 8 * bits, 28, "command" if symbol == "CMD" else "") + text(x, y + 45, symbol, "name", "start")
        out += text(x + 8 * bits, y + 45, bits, "soft", "end") + text(x, y + 60, name, "soft", "start")
    out += '<path d="M158 134v28M198 134v28"/>' + text(178, 152, t["code"]) + text(246, 152, t["address"])
    out += text(30, 259, t["scale"][0], "soft", "start") + text(30, 274, t["scale"][1], "soft", "start")
    # S has a sign and an overflow place before its 35 digits, and R has the sign alone.
    out += box(378, 134, 8, 28) + box(386, 134, 8, 28) + box(394, 134, 280, 28, "number") + box(674, 134, 48, 28)
    out += box(386, 204, 8, 28) + box(394, 204, 280, 28, "number")
    for x, y, symbol, name, bits in ((378, 179, "S", t["s"], 37), (386, 249, "R", t["r"], 36)):
        out += text(x, y, symbol, "name", "start") + text(x + 18, y, name, "soft", "start") + text(674, y, bits, "soft", "end")
    out += text(700, 152, 6, "soft") + text(700, 179, t["extra"], "soft")
    for x, symbol, name in ((386, "ω", t["omega"]), (560, "φ", t["phi"])):
        out += box(x, 264, 22, 22) + text(x + 11, 280, symbol, "sign") + text(x + 30, 280, name, "soft", "start")
    out += arrow((74, 134), (74, 90), (164, 90), (164, 52)) + text(82, 84, t["address"], "", "start")
    out += arrow((190, 52), (190, 134))
    out += arrow((246, 134), (246, 90), (410, 90), (410, 52)) + text(328, 84, t["address"])
    out += arrow((470, 52), (470, 118)) + text(478, 95, t["read"], "", "start")
    out += arrow((610, 134), (610, 52)) + text(618, 95, t["write"], "", "start")
    out += arrow((610, 162), (610, 204), both=True)
    out += arrow((294, 228), (305, 228), (305, 148), (294, 148)) + text(299, 206, "− n", "", "end")
    return frame(t["state"], 319, out)


def address(lang):
    t = WORDS[lang]
    fields = ((95, 55, t["sign"], "18"), (150, 90, t["code"], "17–13"), (240, 60, t["length"], "12"), (300, 125, t["cell"], "11–1"))
    out = text(5, 32, t["written"], "soft", "start") + text(620, 14, t["cells"], "soft")
    for x, w, name, bits in fields:
        out += text(x + w / 2, 14, name, "soft") + text(x + w / 2, 32, bits, "soft")
    out += text(555, 32, "0400", "digits") + text(685, 32, "0401", "digits")
    rows = (("02 0400", "0", "0400", (t["half"], "")), ("02 0401", "0", "0401", ("", t["half"])), ("02 4400", "1", "0400", (t["high"], t["low"])))
    for i, (word, length, number, cells) in enumerate(rows):
        y = 42 + 40 * i
        out += text(5, y + 20, word, "digits", "start")
        for (x, w, *_), value in zip(fields, ("0", "02", length, number)):
            out += box(x, y, w, 30, "command") + text(x + w / 2, y + 20, value, "digits" if x >= 240 else "")
        out += arrow((425, y + 15), (490, y + 15))
        for x, label in zip((490, 620), cells):
            out += box(x, y, 130, 30, "number" if label else "") + text(x + 65, y + 20, label)
    return frame(t["address_title"], 155, out)


FIGURES = {"state": state, "address": address}
