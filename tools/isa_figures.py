"""Line drawings for the manual. A chapter places one with a line `FIGURE name`."""

from html import escape

WORDS = {
    "en": dict(
        state="Programmer’s model: registers and the paths between them", drum="Drum", control="Control unit", unit="Arithmetic unit",
        extra="Extra", fetch="command address", command="next command", operand="operand", address="operand address", store="STORE",
        jump="jump", const="CONST", begin="BEGIN", index="− n", signals="JNZ tests ω, φ skips a command", bits="bits",
        address_title="Direct addressing: from the command to the drum cells", written="Written", sign="sign", code="operation",
        length="length", number="cell number", cells="Drum cells", half="half word", high="high half", low="low half",
    ),
    "ru": dict(
        state="Модель для программиста: регистры и пути между ними", drum="Барабан", control="Устройство управления",
        unit="Арифметическое устройство", extra="Доп.", fetch="адрес команды", command="след. команда", operand="число",
        address="адрес числа", store="Пб", jump="переход", const="Пск", begin="Нц", index="− n",
        signals="Е1 проверяет ω, φ — пропуск команды", bits="разр.",
        address_title="Прямая адресация: от команды к ячейкам барабана", written="Запись", sign="знак", code="операция",
        length="длина", number="номер ячейки", cells="Ячейки барабана", half="короткое слово", high="старшая половина",
        low="младшая половина",
    ),
}  # fmt: skip


def text(x, y, value, css="", anchor="middle"):
    return f'<text x="{x}" y="{y}" class="{css}" text-anchor="{anchor}">{escape(value)}</text>'


def box(x, y, w, h, css=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" class="{css}"/>'


def register(x, y, w, name, width, css=""):
    return box(x, y, w, 44, css) + text(x + w / 2, y + 19, name, "name") + text(x + w / 2, y + 36, width, "small")


def head(x, y, dx, dy):
    """An arrowhead with its tip at x, y, pointing along dx, dy."""
    a, b = x - 9 * dx, y - 9 * dy
    return f'<polygon points="{x},{y} {a + 4 * dy},{b + 4 * dx} {a - 4 * dy},{b - 4 * dx}"/>'


def arrow(*points, both=False):
    def tip(a, b):
        dx, dy = ((q > p) - (q < p) for p, q in zip(a, b))
        return head(*b, dx, dy)

    line = " ".join(f"{x},{y}" for x, y in points)
    return f'<polyline points="{line}"/>' + tip(*points[-2:]) + (tip(points[1], points[0]) if both else "")


def frame(title, height, body):
    return f'<figure><svg viewBox="0 0 760 {height}" role="img" aria-label="{escape(title)}">{body}</svg></figure>'


def state(lang):
    t = WORDS[lang]
    n = lambda count: f"{count} {t['bits']}"  # noqa: E731
    out = box(5, 5, 750, 36, "drum") + text(380, 28, f"{t['drum']} · 2048 × {n(18)}", "name")
    out += box(5, 92, 400, 144, "unit") + text(72, 229, t["control"], "small", "start")
    out += box(480, 92, 275, 183, "unit") + text(745, 267, t["unit"], "small", "end")
    out += register(20, 106, 120, "PC", n(11)) + register(230, 106, 160, "CMD", n(18)) + register(230, 182, 160, "F", n(12))
    out += register(495, 106, 125, "R", n(36)) + register(495, 182, 170, "S", n(37)) + register(665, 182, 80, t["extra"], n(6))
    out += box(495, 236, 34, 30) + text(512, 256, "ω", "name") + box(529, 236, 34, 30) + text(546, 256, "φ", "name")
    out += arrow((80, 106), (80, 41)) + text(88, 70, t["fetch"], "small", "start")
    out += arrow((250, 41), (250, 106)) + text(242, 88, t["command"], "small", "end")
    out += arrow((370, 106), (370, 41)) + text(362, 70, t["address"], "small", "end")
    out += arrow((230, 128), (140, 128)) + text(185, 121, t["jump"], "small")
    out += arrow((390, 128), (495, 128)) + text(442, 121, t["const"], "small")
    out += arrow((275, 182), (275, 150)) + text(267, 171, t["index"], "small", "end")
    out += arrow((345, 150), (345, 182)) + text(337, 171, t["begin"], "small", "end")
    out += arrow((530, 41), (530, 106)) + text(538, 70, t["operand"], "small", "start")
    out += arrow((557, 150), (557, 182), both=True)
    out += arrow((643, 182), (643, 41)) + text(651, 70, t["store"], "small", "start")
    out += arrow((495, 251), (60, 251), (60, 150)) + text(275, 268, t["signals"], "small")
    return frame(t["state"], 280, out)


def address(lang):
    t = WORDS[lang]
    fields = ((95, 55, t["sign"], "18"), (150, 90, t["code"], "17–13"), (240, 60, t["length"], "12"), (300, 125, t["number"], "11–1"))
    out = text(5, 32, t["written"], "small", "start") + text(620, 14, t["cells"], "small")
    for x, w, name, bits in fields:
        out += text(x + w / 2, 14, name, "small") + text(x + w / 2, 32, bits, "small")
    out += text(555, 32, "0400", "name") + text(685, 32, "0401", "name")
    rows = (("02 0400", "0", "0400", (t["half"], "")), ("02 0401", "0", "0401", ("", t["half"])), ("02 4400", "1", "0400", (t["high"], t["low"])))
    for i, (word, length, number, cells) in enumerate(rows):
        y = 42 + 40 * i
        out += text(5, y + 20, word, "name", "start")
        for (x, w, *_), value in zip(fields, ("0", "02", length, number)):
            out += box(x, y, w, 30, "on" if x >= 240 else "") + text(x + w / 2, y + 20, value, "name")
        out += arrow((425, y + 15), (490, y + 15))
        for x, label in zip((490, 620), cells):
            out += box(x, y, 130, 30, "on" if label else "") + text(x + 65, y + 20, label, "small")
    return frame(t["address_title"], 155, out)


FIGURES = {"state": state, "address": address}
