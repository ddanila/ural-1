# Console and starting a program

## Initial start

The button Начальный пуск reads zone 2 of the punched tape into cells 0002–0010 and starts the program at 0002. Those seven words are a small loader. It usually reads the main program from zone 3 and stops, so that the operator can check the counter before going on (Z18 and Z20).

## Controls that change a program’s course

| Control | Effect |
|---|---|
| Keys 1–7 | Tested by KEY |
| Блокировка φ | The next command runs even after an overflow |
| Остановка по φ | The machine stops after an overflow |
| Остановка по адресу | Stops before the command at the chosen address runs |
| Однотактный режим | One tact for each press. NORM split into tacts gives a wrong result (Z5). |
| Многократная выдача | Holds the counter, so the same command repeats |
| Начальный сброс | Clears the counter and the loop counter |
| Пропуск такта | Skips one command in single-tact mode |
| Остановка при обращении | Stops before a tape is used |
| Стирание, two buttons | Erase the whole drum when pressed together |

Group transfers do not run in single-tact mode, and a pause in the middle of one is not safe (Z5).

## Stop after an overflow

With the stop enabled the counter shows K + 2, where K is the address of the operation that overflowed. The command register holds the command from K + 2. The command at K + 1 has already been skipped (Z7 and M98). Turning the stop off before restarting would skip two (B450).

## Entering a word by hand

Two keyboards enter an 18-bit command and a 36-bit number. To change a cell, enter the number into S, enter a STORE command, and press for one tact (Z12). The key − sets the sign, as adding 4 to the first digit does. The control row shows any chosen drum cell without using S or R (Z15).

Sources · Z5 Z6 Z7 Z11 Z12 Z15 Z18 Z20 M98 M103 M106 B450
