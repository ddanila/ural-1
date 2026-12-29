# Execution and time

A tact is one turn of the drum. At 6000 turns a minute it lasts 10 ms, so the machine runs about a hundred commands a second (B55).

## One ordinary command

During the tact the drum supplies the operand and, separately, the next command (B312). The arithmetic unit works through signals И1–И5. The counter then moves to the next address, modulo 3777 + 1.

At a stop the counter and the command register therefore show the next command, and the decoder lamps still show the previous one (Z15). The entries in this manual describe the state after the operation is complete.

## Commands that take longer

| Command | Tacts | Reason |
|---|---|---|
| DIV | 4 | trial, two groups of 18 quotient places, rounding |
| NORM | 2 | shift, then store the result and load the count |
| MOD | 2 | read the modifier, then add it to the next command (B445) |
| GROUP | varies | waits for the tape, see chapter 9 |
| any, if the next command is skipped | +1 | the skipped command still passes through the register (B450) |
| STORE and NORM near the next command | +1 | the next command is fetched twice (B323) |
| PRINT and FEED while the printer is busy | + wait | a line takes 600 ms on paper, 400 ms on the punch (Y198) |

Smolnikov counts one tact for MOD and does not count the second fetch. This manual follows the circuit description.

## The shape of a turn

The four zones of the drum pass in the first 7.9 ms. A wide gap of about 2.1 ms follows (T14). A clock track gives 53 pulses a turn. Fifty intervals last 190 µs, two last 150 µs and one lasts 200 µs, which makes 10,000 µs in all (T15).

Sources · T14 T15 T147 K28 B55 B312 B323 B328 B443 B445 B450 Y198 Z15
