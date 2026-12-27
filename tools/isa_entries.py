"""Operation entries for the manual and their worked examples.

Expected results are derived by hand from the cited pages. `python3
tools/isa_examples.py` runs every example on the C core and compares the whole
visible state, so a field that an example does not mention must stay unchanged.

Numbers are octal. S, R and M are shown in direct code, twelve digits, with the
sign in the leading bit. Every example puts the operation at 0102.
"""

QUARTER, HALF, EIGHTH, ZERO = "100000000000", "200000000000", "040000000000", "0" * 12

# code: syntax, reads, effect, command word, before, after, tacts, notes in English and Russian
ENTRIES = {
    "00": (
        "NOP", "", "", "000000", {}, {}, 1,
        "Codes 27, 33, 35 and 36 do the same. The names are editorial. Krinitsky lists these codes as unused.",
        "Коды 27, 33, 35 и 36 действуют так же. Названия условные. У Криницкого эти коды отмечены как неиспользуемые.",
    ),
    "01": (
        "ADD a", "S M", "S ← S + M; R ← |M| with the sign of S", "014400",
        {"S": QUARTER, "R": ZERO, "M": EIGHTH, "w": 1}, {"S": "140000000000", "R": EIGHTH, "w": 0}, 1,
        "Carry passes through six extra places kept from the previous addition or shift. φ skips the next command.",
        "Перенос проходит через шесть дополнительных разрядов, сохранённых от прошлого сложения или сдвига. При φ следующая команда пропускается.",
    ),
    "02": (
        "LOAD a", "M", "S ← M; R ← M", "024400",
        {"S": QUARTER, "R": ZERO, "M": "440000000000", "w": 1},
        {"S": "440000000000", "R": "440000000000", "w": 1}, 1,
        "The accumulator is cleared first, so φ cannot occur.",
        "Сумматор предварительно очищается, поэтому φ не возникает.",
    ),
    "03": (
        "SUB a", "S M", "S ← S − M; R ← |M| with the sign of S", "034400",
        {"S": EIGHTH, "R": ZERO, "M": QUARTER, "w": 1}, {"S": "440000000000", "R": "500000000000", "w": 1}, 1,
        "Addition with the sign of M reversed. The extra places and φ behave as in ADD.",
        "Сложение с обратным знаком M. Дополнительные разряды и φ работают как в Сл1.",
    ),
    "04": (
        "DIFF a", "S M", "S ← |S| − |M|; R ← |M| with the sign of S", "044400",
        {"S": "500000000000", "R": "400000000000", "M": "440000000000", "w": 1}, {"S": EIGHTH, "R": EIGHTH, "w": 0}, 1,
        "Compares magnitudes. A negative result means that |S| was smaller.",
        "Сравнивает модули. Отрицательный результат означает, что |S| меньше.",
    ),
    "05": (
        "MAC a", "S R M", "S ← S + R × M; R ← 0", "054400",
        {"S": EIGHTH, "R": HALF, "M": QUARTER, "w": 0}, {"S": QUARTER, "R": ZERO, "w": 0}, 1,
        "Load the multiplicand with REG. The product is rounded once, after the addition.",
        "Множимое заносится командой Пр. Округление выполняется один раз, после сложения.",
    ),
    "06": (
        "MUL a", "S M", "S ← S × M; R ← 0", "064400",
        {"S": HALF, "R": ZERO, "M": "500000000000", "w": 1}, {"S": "440000000000", "R": ZERO, "w": 1}, 1,
        "The product of two fractions is rounded to 35 places. φ cannot occur.",
        "Произведение двух дробей округляется до 35 разрядов. φ не возникает.",
    ),
    "07": (
        "DIV a", "S M", "S ← S ÷ M; R ← 0", "074400",
        {"S": "133000000000", "R": ZERO, "M": "160000000000", "w": 1}, {"S": "320000000000", "R": ZERO, "w": 0}, 4,
        "91/256 ÷ 7/16 = 13/16. φ occurs when |S| ≥ |M|. No other operation takes four tacts.",
        "91/256 ÷ 7/16 = 13/16. φ возникает при |S| ≥ |M|. Единственная операция на четыре такта.",
    ),
    "10": (
        "SIGN a", "S M", "S ← |S| with the sign of M; R ← S", "104400",
        {"S": QUARTER, "R": ZERO, "M": "440000000000", "w": 1}, {"S": "500000000000", "R": "500000000000", "w": 1}, 1,
        "Only the sign of M is used.",
        "Из ячейки используется только знак.",
    ),
    "11": (
        "SHIFT", "S R", "n = bits 19–24 of S; S ← R shifted by n places, left if S > 0, right if S < 0; R ← S", "110000",
        {"S": "000003000000", "R": "000000000001", "w": 0}, {"S": "000000000010", "R": "000000000010", "w": 0}, 1,
        "Moves all 36 bits, including the sign, without rounding. Six places shifted out on the right stay in the extra places. Usual order: CONST, REG, SHIFT.",
        "Сдвигаются все 36 разрядов вместе со знаком, без округления. При сдвиге вправо шесть вышедших разрядов остаются в дополнительных. Обычный порядок: Пск, Пр, Сд.",
    ),
    "12": (
        "AND a", "S M", "S ← S AND M; R ← S", "124400",
        {"S": "300000000007", "R": ZERO, "M": "100000000003", "w": 1},
        {"S": "100000000003", "R": "100000000003", "w": 0}, 1,
        "Works on the direct code, sign included. A half word from an odd address meets the low half of S.",
        "Действует на прямой код вместе со знаком. Короткое число из нечётной ячейки совмещается с младшей половиной S.",
    ),
    "13": (
        "OR a", "S M", "S ← S OR M; R ← S", "134400",
        {"S": "100000000001", "R": ZERO, "M": "200000000002", "w": 1},
        {"S": "300000000003", "R": "300000000003", "w": 0}, 1,
        "Inclusive OR of the direct codes, sign included.",
        "Логическое сложение прямых кодов вместе со знаком.",
    ),
    "14": (
        "XOR a", "S M", "S ← S XOR M; R ← S", "144400",
        {"S": "300000000000", "R": ZERO, "M": "100000000000", "w": 1}, {"S": HALF, "R": HALF, "w": 1}, 1,
        "Used for comparison. Equal words give +0 and ω = 0, so ω has the opposite sense to AND and OR.",
        "Служит для сравнения. Равные слова дают +0 и ω = 0, то есть смысл ω обратен операциям Вд и Фр.",
    ),
    "15": (
        "NORM a", "S", "M ← S shifted to 1/2 ≤ |M| < 1; S ← shift count; R ← S", "154400",
        {"S": "020000000000", "R": ZERO, "M": ZERO, "w": 1},
        {"S": "400003000000", "R": "400003000000", "M": HALF, "w": 0}, 2,
        "The count is negative after a left shift, and +1 after a right shift that repairs an overflow. Zero sets ω.",
        "При сдвиге влево порядок отрицателен. При сдвиге вправо, исправляющем переполнение, он равен +1. Нуль даёт ω = 1.",
    ),
    "16": (
        "STORE a", "S", "M ← S", "164400",
        {"S": "500000000000", "R": "400000000000", "M": ZERO, "w": 1}, {"M": "500000000000", "w": 1}, 1,
        "S is kept. A half address stores the high half of S. A store close to the next command costs one more tact.",
        "S сохраняется. По адресу короткой ячейки пишется старшая половина S. Запись рядом со следующей командой занимает лишний такт.",
    ),
    "17": (
        "REG a", "M", "R ← M", "174400",
        {"S": QUARTER, "R": ZERO, "M": EIGHTH, "w": 1}, {"R": EIGHTH, "w": 0}, 1,
        "S is kept. ω describes the number loaded into R. R and S share a sign trigger. See chapter 2 before storing or printing S.",
        "S сохраняется. ω относится к числу, занесённому в R. Триггер знака у R и S общий. О записи и печати S см. главу 2.",
    ),
    "20": (
        "CONST c", "", "S ← ±c × 2⁻¹⁷; R ← S", "204107",
        {"S": QUARTER, "R": ZERO, "w": 1}, {"S": "400107000000", "R": "400107000000", "w": 1}, 1,
        "Bit 12 of the operand is the sign, the other eleven are the magnitude. CONST 0000 clears S.",
        "Разряд 12 адресной части задаёт знак, остальные одиннадцать — модуль. Пск 0000 очищает S.",
    ),
    "21": (
        "JNZ a", "ω", "if ω = 1: PC ← a", "210200",
        {"S": QUARTER, "R": ZERO, "w": 1}, {"PC": "0200"}, 1,
        "What ω means depends on the last arithmetic operation. ω is kept.",
        "Смысл ω зависит от последней арифметической операции. Сам признак сохраняется.",
    ),
    "22": (
        "JMP a", "", "PC ← a", "220200", {}, {"PC": "0200"}, 1,
        "Placed after an operation that may raise φ, it becomes the path without overflow.",
        "После операции, способной вызвать φ, задаёт путь без переполнения.",
    ),
    "23": (
        "KEY k", "key k", "if key k is on: PC ← PC + 2", "230006",
        {"key": 6}, {"PC": "0104"}, 2,
        "Keys 1–7 on the console. With the key off, the next command runs and there is no idle tact.",
        "Ключи 1–7 на пульте. При выключенном ключе исполняется следующая команда, холостого такта нет.",
    ),
    "24": (
        "LOOP a", "F", "if n ≠ 0: n ← n − d; PC ← a", "240100",
        {"F": "7774"}, {"F": "7775", "PC": "0100"}, 1,
        "n is the remaining offset, d the stride. The jump that brings n to zero is still taken.",
        "n — остаток, d — шаг. Переход, при котором n становится нулём, ещё выполняется.",
    ),
    "25": (
        "BEGIN n", "", "F ← complement of n; indexing on", "250003",
        {}, {"F": "7774"}, 1,
        "Gives n + 1 passes with stride one. Add 4000 for stride two. There is one loop counter.",
        "Задаёт n + 1 проход с шагом один. Для шага два прибавляют 4000. Счётчик цикла один.",
    ),
    "26": (
        "SUM a", "S M", "S ← S + M without φ; R ← |M| with the sign of S", "264400",
        {"S": QUARTER, "R": ZERO, "M": EIGHTH, "w": 1}, {"S": "140000000000", "R": EIGHTH, "w": 0}, 1,
        "Checksum addition. Store and reload the sum before comparing it, so that its two sign places agree.",
        "Сложение для контрольной суммы. Перед сравнением сумму записывают и читают снова, чтобы совпали два знаковых разряда.",
    ),
    "30": (
        "MOD a", "M", "next command ← next command + M, for one fetch", "300400",
        {"M": "000002000000", "next": "174400"}, {"command": "174402"}, 2,
        "M is a half word. The 18-bit sum has end-around carry and can change the operation. The drum is unchanged.",
        "M — короткое слово. Сумма 18 разрядов с циклическим переносом может изменить и операцию. Барабан не меняется.",
    ),
    "31": (
        "GROUP a₁", "tape", "drum a₁ … a₂ ← tape zone, or tape zone ← drum", "314400",
        {"next": "020011", "last": "004402", "zone": [HALF, QUARTER]},
        {"PC": "0105", "drum": [HALF, QUARTER]}, None,
        "Three command words: 31 a₁, then 01, 02 or 03 with the zone, then 00 a₂. S and R are lost. See chapter 9.",
        "Три слова: 31 a₁, затем 01, 02 или 03 с номером зоны, затем 00 a₂. Содержимое S и R теряется. См. главу 9.",
    ),
    "32": (
        "PRINT", "S", "printer ← S", "320000",
        {"S": QUARTER, "R": ZERO, "w": 1}, {"io": ["print", QUARTER]}, 1,
        "Prints the direct code. The console selects octal or decimal digits, paper or punched tape.",
        "Печатает прямой код. Вид печати, восьмеричный или десятичный, и вывод на бумагу или перфоленту выбирают на пульте.",
    ),
    "34": (
        "FEED", "", "printer ← line feed", "340000", {}, {"io": ["feed", ZERO]}, 1,
        "Advances the paper by one line.",
        "Продвигает бумагу на одну строку.",
    ),
    "37": (
        "HALT a", "M", "S ← M; R ← M; stop", "374400",
        {"S": QUARTER, "R": ZERO, "M": "440000000000", "w": 1},
        {"S": "440000000000", "R": "440000000000", "w": 1, "stop": "halt"}, 1,
        "The accumulator lamps show the chosen cell. The counter already points to the next command.",
        "Лампы сумматора показывают выбранную ячейку. Счётчик уже указывает на следующую команду.",
    ),
}

KEYS = ("syntax", "reads", "effect", "word", "before", "after", "tacts", "en", "ru")
ENTRIES = {op: dict(zip(KEYS, row, strict=True)) for op, row in ENTRIES.items()}

# Whole programs printed in chapter 11. The values below them are checked too.
PROGRAMS = {
    "sum": {
        "lines": [
            ("0100", "200000", "CONST 0000", "S ← 0", "S ← 0"),
            ("0101", "250003", "BEGIN 0003", "four passes", "четыре прохода"),
            ("0102", "410203", "-ADD 0203", "0200, 0201, 0202, 0203", "0200, 0201, 0202, 0203"),
            ("0103", "240102", "LOOP 0102", "", ""),
            ("0104", "164210", "STORE 4210", "", ""),
            ("0105", "320000", "PRINT", "", ""),
            ("0106", "374210", "HALT 4210", "", ""),
        ],
        "data": {"0200": "000001", "0201": "000002", "0202": "000003", "0203": "000004"},
        "S": "000012000000", "printed": ["000012000000"], "pc": "0107", "tacts": 13,
    },
    "fits": {
        "lines": [
            ("0100", "024400", "LOAD 4400", "", ""),
            ("0101", "014402", "ADD 4402", "φ skips 0102", "при φ пропускается 0102"),
            ("0102", "220104", "JMP 0104", "the sum fits", "сумма помещается"),
            ("0103", "374404", "HALT 4404", "overflow", "переполнение"),
            ("0104", "320000", "PRINT", "", ""),
            ("0105", "370400", "HALT 0400", "", ""),
        ],
        "data": {"0400": "100000", "0402": "040000", "0404": "777777", "0405": "777777"},
        "S": "100000000000", "printed": ["140000000000"], "pc": "0106", "tacts": 5,
    },
}
# The same program with an operand that does not fit: 1/4 + 7/8.
PROGRAMS["overflow"] = PROGRAMS["fits"] | {
    "data": PROGRAMS["fits"]["data"] | {"0402": "340000"},
    "S": "7" * 12, "printed": [], "pc": "0104", "tacts": 4,
}
