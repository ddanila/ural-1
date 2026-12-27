"""Fixed wording of the manual in both languages: preamble, notes, glossary and open points."""

LABELS = {
    "en": dict(
        name="Ural-1", title="Instruction Set Architecture", edition="English edition", origin="modern reconstruction",
        lead="Programmer’s model and operation reference", brand="A modern reconstruction, not a factory document",
        about="About this document", preamble="Preamble", contents="Contents", guide="Reader’s guide", chapter="Chapter",
        map="Operation map", index="Operation index", notation="How to read an entry", ref="Instruction reference",
        codes="Operations", pages="Cited pages", terms="Glossary", open="Conflicts and open points", appendix="Appendix",
        reads="Read", tact="tact", tacts="tacts", varies="time varies", example="Example", key="key", on="on",
        search="Mnemonic, code, symbol", none="No such operation.", idle="Other codes for no operation",
        printed="printed page", source="Sources", cardmap="Ural-1 · operation map", families="Ural-1 · operations",
        front="Reference card / front", back="Reference card / back", nextword="next word", tape="tape",
        head=("Code", "Symbol", "Name", "Effect", "ω", "φ", "Tacts"),
        legend=("Control", "Arithmetic", "Memory", "Logic", "Tape and printer", "Unused"),
        omega={"keep": "=", "sign": "sign", "±zero": "zero", "+zero": "+0", "mismatch": "differ"},
        phi=("—", "possible"), listing=("Address", "Word", "Source", "Note"),
    ),
    "ru": dict(
        name="Урал-1", title="Система команд", edition="Русское издание", origin="современная реконструкция",
        lead="Модель для программиста и справочник команд", brand="Современная реконструкция, не заводской документ",
        about="О происхождении документа", preamble="Предисловие", contents="Содержание", guide="Путеводитель",
        chapter="Глава", map="Карта команд", index="Указатель команд", notation="Как читать статью",
        ref="Справочник команд", codes="Команды", pages="Страницы источников", terms="Словарь",
        open="Расхождения и нерешённые вопросы", appendix="Приложение", reads="Вход", tact="такт", tacts="такта",
        varies="время разное", example="Пример", key="ключ", on="включён", search="Команда, код, знак",
        none="Команда не найдена.", idle="Другие коды без действия", printed="печатная страница", source="Источники",
        cardmap="Урал-1 · карта команд", families="Урал-1 · команды", front="Памятка / лицевая сторона",
        back="Памятка / оборотная сторона", nextword="следующее слово", tape="лента",
        head=("Код", "Знак", "Имя", "Действие", "ω", "φ", "Такты"),
        legend=("Управление", "Арифметика", "Память", "Логика", "Ленты и печать", "Не используются"),
        omega={"keep": "=", "sign": "знак", "±zero": "нуль", "+zero": "+0", "mismatch": "различие"},
        phi=("—", "возможно"), listing=("Адрес", "Слово", "Команда", "Пояснение"),
    ),
}  # fmt: skip

ABOUT = {
    "en": """<p><b>This is a modern reconstruction, written in 2026. It is not a factory document and not a
reprint of a manual from the 1950s.</b></p>
<h2>What comes from period sources</h2>
<p>The operations, their Russian symbols, effects and times come from the Ural-1 technical description (1958, authors
not named here) and from the books of Krinitsky and others, Smolnikov (1961), Zhdanyuk and Yushchenko (1963). Each
chapter names the pages it uses, and Appendix A lists them.</p>
<h2>What was made in 2026</h2>
<p>The Latin names, explanations, examples, programs, tables and the comparison of the books. Danila Sukharev made
them with a large language model (LLM).</p>
<h2>How far to trust it</h2>
<p>The conclusions rest on scans and models. None has been measured on a real machine. Every example was worked out from
the rules and then run on the project’s emulator core. That shows that the manual and the core agree. It does not prove
that the machine did the same. Appendix C collects the disputed points.</p>
<p class="probe">CREDIT<br>Rights in the original works remain with their holders.<br>Sources · LINK</p>""",
    "ru": """<p><b>Это современная реконструкция, составленная в 2026 году. Это не заводской документ и не
переиздание руководства 1950-х годов.</b></p>
<h2>Что взято из исторических источников</h2>
<p>Операции, их обозначения, действие и время взяты из технического описания «Урала-1» (1958, авторы здесь не
названы) и из книг Криницкого и соавторов, Смольникова (1961), Жданюка и Ющенко (1963). В каждой главе указаны
использованные страницы, их список дан в приложении A.</p>
<h2>Что создано в 2026 году</h2>
<p>Латинские имена команд, пояснения, примеры, программы, таблицы и сопоставление книг. Всё это подготовлено с помощью
большой языковой модели (LLM). Автор проекта Danila Sukharev.</p>
<h2>Насколько этому можно доверять</h2>
<p>Выводы сделаны по сканам и моделям. На настоящей машине они не измерены. Каждый пример выведен из правил и затем
исполнен на модели машины. Это показывает, что описание и модель согласуются, но не доказывает, что так же работала
сама машина. Спорные места собраны в приложении C.</p>
<p class="probe">CREDIT<br>Права на исходные работы принадлежат их правообладателям.<br>Исходные материалы · LINK</p>""",
}

GUIDE = {
    "en": """<h2>Two ways in</h2><p>To write an emulator, start with chapters 2–5. To read an old listing, start with
the operation map and follow the code to its entry.</p>""",
    "ru": """<h2>С чего начать</h2><p>Чтобы написать эмулятор, начните с глав 2–5. Чтобы прочитать старую программу,
начните с карты команд и перейдите от кода к статье.</p>""",
}

MAP = {
    "en": """<h2>Six digits of a command</h2><p>A command word has 18 bits, written as six octal digits. Bit 18 marks an
indexed command, bits 17–13 hold the operation, and bits 12–1 hold the operand.</p>
<table><thead><tr><th>Word</th><th>Reading</th></tr></thead><tbody>
<tr><td>02 0400</td><td>LOAD the half word in 0400</td></tr>
<tr><td>02 4400</td><td>LOAD the full word in 0400 and 0401</td></tr>
<tr><td>42 0400</td><td>−LOAD 0400, the same operation with indexing. The sign adds 4 to the first digit.</td></tr>
<tr><td>20 4107</td><td>CONST with a negative constant of 0107 units</td></tr></tbody></table>""",
    "ru": """<h2>Шесть цифр команды</h2><p>Команда содержит 18 разрядов и записывается шестью восьмеричными цифрами.
Разряд 18 отмечает изменяемую команду, разряды 17–13 задают операцию, разряды 12–1 — адресную часть.</p>
<table><thead><tr><th>Слово</th><th>Чтение</th></tr></thead><tbody>
<tr><td>02 0400</td><td>Сл2, короткое слово в ячейке 0400</td></tr>
<tr><td>02 4400</td><td>Сл2, полное слово в ячейках 0400 и 0401</td></tr>
<tr><td>42 0400</td><td>−Сл2 0400, та же операция с изменением адреса. Минус прибавляет 4 к первой цифре.</td></tr>
<tr><td>20 4107</td><td>Пск с отрицательной константой в 0107 единиц</td></tr></tbody></table>""",
}

NOTATION = {
    "en": """<p>The heading gives the assembler form, the Soviet symbol and the octal code. An operand is written after the
name. <b>a</b> is an address, <b>c</b> a constant, <b>k</b> a key and <b>n</b> a count.</p>
<p><b>Read</b> lists the inputs besides the command. The effect uses the values from before the operation. Anything it
does not mention stays the same. PC normally moves to the next command. After φ it moves one further.</p>
<p><b>M</b> is the word that the operand address selects. |M| is its magnitude.</p>
<h2>Condition signals</h2>
<table><thead><tr><th>ω</th><th>Set to one when</th></tr></thead><tbody>
<tr><td>sign</td><td>the result is negative, −0 included</td></tr>
<tr><td>zero</td><td>the magnitude is zero, with either sign</td></tr>
<tr><td>+0</td><td>all 36 bits are zero</td></tr>
<tr><td>differ</td><td>the two words differ in any bit</td></tr>
<tr><td>=</td><td>never changed by this operation</td></tr></tbody></table>
<p>Otherwise ω becomes zero. φ is marked only where it can occur.</p>
<h2>Examples</h2><p>Every example stands alone. The operation is at 0102 and its word is printed first. The values before
the arrow are set in advance, and the values after it are the only changes, apart from the normal step of PC. S, R and M
are shown in direct code, even though S uses complement inside. M is the full word at 0400 unless noted.</p>
<h2>Evidence</h2><p>The last line of an entry cites the pages. Appendix A gives the printed numbers.</p>""",
    "ru": """<p>В заголовке стоят запись в ассемблере, советское обозначение и восьмеричный код. После имени пишется
операнд. <b>a</b> — адрес, <b>c</b> — константа, <b>k</b> — номер ключа, <b>n</b> — число повторений.</p>
<p><b>Вход</b> — это данные, которые нужны кроме самой команды. Действие записано через значения до операции. Всё, что
не упомянуто, не меняется. PC обычно переходит к следующей команде, а при φ — через одну.</p>
<p><b>M</b> — слово, выбранное адресной частью. |M| — его модуль.</p>
<h2>Признаки</h2>
<table><thead><tr><th>ω</th><th>Равен единице, если</th></tr></thead><tbody>
<tr><td>знак</td><td>результат отрицателен, в том числе −0</td></tr>
<tr><td>нуль</td><td>модуль равен нулю при любом знаке</td></tr>
<tr><td>+0</td><td>все 36 разрядов равны нулю</td></tr>
<tr><td>различие</td><td>слова различаются хотя бы в одном разряде</td></tr>
<tr><td>=</td><td>операция признак не меняет</td></tr></tbody></table>
<p>В остальных случаях ω становится нулём. φ указан только там, где он возможен.</p>
<h2>Примеры</h2><p>Каждый пример независим. Операция стоит в ячейке 0102, её слово напечатано первым. Значения до
стрелки заданы заранее, после стрелки показаны все изменения, кроме обычного шага PC. S, R и M даны в прямом коде, хотя
внутри S используется обратный. M — полное слово в ячейке 0400, если не сказано иначе.</p>
<h2>Источники</h2><p>В последней строке статьи указаны страницы. Печатные номера даны в приложении A.</p>""",
}

BOOKS = {
    "A": ("Technical description, volume II, complete scan, 1958", "Техническое описание, том II, полный скан, 1958"),
    "T": ("Technical description, volume II, 1958", "Техническое описание, том II, 1958"),
    "B": ("Technical description, volume III, 1958", "Техническое описание, том III, 1958"),
    "K": ("Krinitsky and others, Programming, excerpts", "Криницкий и др., Программирование, фрагменты"),
    "M": ("Smolnikov, Programming the Ural, 1961", "Смольников, Программирование для машины «Урал», 1961"),
    "Z": ("Zhdanyuk, Control panel manual", "Жданюк, Руководство по пульту управления"),
    "Y": ("Yushchenko, 1963", "Ющенко, 1963"),
}  # fmt: skip

GLOSSARY = [
    ("Accumulator", "Сумматор", "S"), ("Arithmetic register", "Регистр АУ", "R"), ("Arithmetic unit", "Арифметическое устройство", "АУ"),
    ("Command, instruction", "Команда", ""), ("Command counter", "Счётчик команд", "СЧК, PC"), ("Command register", "Регистр команд", "РГК, CMD"),
    ("Control unit", "Устройство управления", "УУ"), ("Decoder", "Дешифратор", ""), ("Direct code", "Прямой код", ""),
    ("Drum memory", "Накопитель на магнитном барабане", "НМБ"), ("Full word", "Полное слово, полная ячейка", "36"),
    ("Group transfer", "Групповая операция", "Гр"), ("Half word", "Короткое слово, неполная ячейка", "18"),
    ("Idle tact", "Холостой такт", ""), ("Indexing", "Изменение адреса", "−"), ("Initial start", "Начальный пуск", ""),
    ("Loop counter", "Счётчик цикла", "F"), ("Magnetic tape", "Магнитная лента", "НМЛ"), ("Mask", "Маска, выделение части слова", "Вд"),
    ("Multiplicand", "Множимое", ""), ("Normalization", "Нормализация", "Нр"), ("Ones’ complement", "Обратный код", ""),
    ("Overflow", "Переполнение", "φ"), ("Punched tape", "Перфолента", "НПЛ"), ("Tact", "Такт", "10 ms / мс"),
    ("Zone", "Зона", "z"),
]  # fmt: skip

# title, what the books say, what this manual uses, pages
OPEN = {
    "en": [
        ("Zero times zero", "The books give the sign of 0 × nonzero, but not of zero by zero, or of adding a zero product in MAC.", "The sign follows the usual rule for the signs of the factors.", "Y213 T139"),
        ("Division by zero", "Yushchenko gives the largest positive number for 0 ÷ 0 with equal signs.", "The core returns a signed zero and φ. Do not rely on the value.", "Y214"),
        ("Odd full address", "Volume III shows that only the odd half word is used. The books on programming exclude such addresses.", "A read puts that half in the upper half. A store writes the lower half of S.", "B244 B555 B565 Y216"),
        ("Odd ends of a group", "Yushchenko says only odd halves move. Smolnikov warns that the transfer never ends if one end is odd.", "The core stops with an error.", "Y224 M141 B551"),
        ("S and R after a transfer", "They depend on the moment the tape stops, which varied from run to run.", "The core derives them from an assumed tape speed and starting position.", "B357 B380 B420"),
        ("Starting and stopping a tape", "No book found gives the times.", "An emulator has to assume them. The drive suggests 23–85 ms to start punched tape and 17–32 ms for magnetic tape.", "B272 B507"),
        ("Distance for a second fetch", "The circuit blocks a fetch for about 100 µs. No book gives the distance in cells.", "27 positions, inferred from the time.", "B323 B399"),
        ("KEY", "The rule and the example in the operator’s manual contradict each other.", "The key skips when it is on, as in the example and in Smolnikov.", "Z11 M119 M120"),
        ("Command shown after a stop on φ", "Volume III shows the skipped command. Both manuals show the one after it.", "The manuals are followed.", "B450 Z7 M98"),
        ("Time of MOD", "Smolnikov counts one tact. The circuit description shows two.", "Two tacts.", "M115 T11 B443"),
        ("CONST and ω", "One sentence says that ω is always zero. Two other passages set it from the sign.", "ω follows the sign.", "T129 T69 K29"),
        ("Address 0000", "One textbook treats it as a permanent zero. Another passage in it, and Smolnikov, do not.", "An ordinary cell.", "M106 M114"),
    ],
    "ru": [
        ("Нуль на нуль", "В книгах указан знак 0 × ненулевое число, но не знак произведения двух нулей и не прибавление нулевого произведения в Ум1.", "Знак определяется обычным правилом знаков.", "Y213 T139"),
        ("Деление на нуль", "Ющенко даёт для 0 ÷ 0 при равных знаках наибольшее положительное число.", "Модель выдаёт нуль со знаком и φ. Полагаться на это значение нельзя.", "Y214"),
        ("Нечётный полный адрес", "По тому III используется только нечётная половина. Книги по программированию такие адреса исключают.", "При чтении эта половина попадает в старшую часть. При записи пишется младшая половина S.", "B244 B555 B565 Y216"),
        ("Нечётные границы группы", "По Ющенко передаются только нечётные половины. Смольников предупреждает, что при одной нечётной границе передача не кончится.", "Модель останавливается с ошибкой.", "Y224 M141 B551"),
        ("S и R после передачи", "Зависят от момента остановки ленты, а он менялся от пуска к пуску.", "Модель вычисляет их по принятым скорости и начальному положению ленты.", "B357 B380 B420"),
        ("Разгон и остановка ленты", "В найденных книгах этих времён нет.", "Эмулятор должен их принять. По данным привода разгон перфоленты занимает 23–85 мс, магнитной ленты — 17–32 мс.", "B272 B507"),
        ("Расстояние для повторной выборки", "Схема запрещает выборку примерно на 100 мкс. Расстояние в ячейках не указано.", "27 мест, выведено из времени.", "B323 B399"),
        ("Команда Е3", "Правило и пример в руководстве оператора противоречат друг другу.", "Включённый ключ вызывает пропуск, как в примере и у Смольникова.", "Z11 M119 M120"),
        ("Команда на пульте после останова по φ", "В томе III показана пропущенная команда, в обоих руководствах — следующая за ней.", "Принято прочтение руководств.", "B450 Z7 M98"),
        ("Время команды Из", "Смольников считает один такт. По описанию схем их два.", "Два такта.", "M115 T11 B443"),
        ("Пск и ω", "В одной фразе сказано, что ω всегда равен нулю. В двух других местах он равен знаку.", "ω равен знаку.", "T129 T69 K29"),
        ("Ячейка 0000", "Один учебник считает её постоянным нулём. Другое место в нём и Смольников — нет.", "Обычная ячейка.", "M106 M114"),
    ],
}  # fmt: skip

CARD = {
    "en": """<h2>Command word</h2><p>First two digits: operation, plus 40 for indexing (−). Last four: operand. Addresses
0000–3777 are half words. Add 4000 for a full word at an even address. One tact is 10 ms.</p>
<h2>Numbers</h2><p>Fractions below one. Direct code: the sign adds 4 to the first digit. 1/2 is 200000000000. CONST and
half words count in units of 2⁻¹⁷.</p>
<h2>Sequencing</h2><p>φ skips the next command. BEGIN n gives n + 1 passes. For full words use BEGIN 4000 + 2n. An indexed
command holds the last address. GROUP is 31 a₁, then 01, 02 or 03 with the zone, then 00 a₂.</p>""",
    "ru": """<h2>Слово команды</h2><p>Первые две цифры — операция, при изменении адреса (−) к ним прибавляют 40. Последние
четыре — адресная часть. Адреса 0000–3777 выбирают короткие слова. Для полного слова с чётным адресом прибавляют 4000.
Такт длится 10 мс.</p>
<h2>Числа</h2><p>Дроби меньше единицы. Прямой код: минус прибавляет 4 к первой цифре. 1/2 — это 200000000000. Пск и
короткие слова считают в единицах 2⁻¹⁷.</p>
<h2>Порядок исполнения</h2><p>При φ следующая команда пропускается. Нц n задаёт n + 1 проход, для полных слов — Нц 4000 + 2n.
В изменяемой команде пишут последний адрес. Гр: 31 a₁, затем 01, 02 или 03 с номером зоны, затем 00 a₂.</p>""",
}

CARDKEY = {
    "en": "ω: sign = result negative · zero = magnitude zero · +0 = all bits zero · differ = words differ · “=” = kept. "
    "Any operation takes one more tact when the next command is skipped. STORE and NORM may take one more near the next command.",
    "ru": "ω: знак — результат отрицателен · нуль — модуль равен нулю · +0 — все разряды нули · различие — слова не равны · «=» — не меняется. "
    "При пропуске следующей команды прибавляется один такт. Пб и Нр рядом со следующей командой могут занять ещё один.",
}
