# Division test from a film

A film of a school's Ural-1 shows the console lamps while this loop runs. The
machine makes six divisions, compares each with a stored answer and starts
again. [The evidence page](../../evidence/film.md) explains how the lamps were
read and what they prove.

| Part | Source |
|---|---|
| Addresses of the six 07 commands, one skipped command in each group, 50 tacts a pass | read from the film |
| Dividends, most digits of the divisors and of the numbers compared | read from the film |
| Digit 35, digits 10–1 and a few weak lamps in divisors 2, 5 and 6 | filled in |
| Codes 02, 14, 21, 22 and 37, and the addresses of the numbers | reconstructed |

The commands are numbered from 1 here and from 0 on the evidence page.

```sh
make film
third_party/dac-emulation/build/ural1-run build/film.upt --max-tacts 2000 --block-phi --summary
```

The loop has no end. The switch «Блокировка φ» must be on, because the fifth
division overflows on purpose. Without it the machine skips the comparison
that follows. In the [DAC exhibit](https://ddanila.github.io/dac/ural-1.html)
press "Run the division test from a 1966 film". A
commented listing next to the console follows the machine.
