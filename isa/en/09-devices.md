# Tapes and printer

## A group transfer

GROUP moves a run of words between the drum and one zone of a tape. It takes three command words.

| Word | Meaning |
|---|---|
| 31 a₁ | First drum address. Bit 12 selects full or half words. |
| 01 z, 02 z or 03 z | Read punched tape, read magnetic tape, or record magnetic tape, zone z |
| 00 a₂ | Last drum address, included in the transfer |

The run may pass from 3777 to 0000. With full words both addresses must be even. The second and third words are part of GROUP (M139 and M142). Never mark any of the three for indexing (M130). Magnetic zones are 0000–0177 and 1000–1177.

## Registers after a transfer

Every word passes through R and S, and their old contents are lost (B357). What stays there depends on the moment the tape stops. Clear S before using it.

A full transfer used to leave a false ADD in the command register, which could raise φ and skip the next command (B367). Smolnikov describes a later repair (M142). This manual describes the repaired machine.

## Speed

Both tapes pass 4500 numbers a minute, about 13 ms each, with a tolerance of 10% (Y198). They are not locked to the drum. The time of a transfer also contains the search for the zone.

## Printing

PRINT sends the direct code of S to the printer and the program goes on. The next PRINT waits until the line is finished. In octal the line has twelve digits, sign included. In decimal the program must first pack nine decimal digits into S, four bits each, and the last digit is even (Z9). The same command can punch the line on tape.

Sources · M130 M139 M142 M143 B357 B367 B370 B489 K34 Z9 Z10 Z11 Y198
