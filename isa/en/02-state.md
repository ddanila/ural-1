# Programmer’s model

| Name | Width | Meaning |
|---|---|---|
| S | 37 bits | Accumulator, modified ones’ complement with a sign and an overflow place |
| Extra | 6 bits | Places below S, kept between additions and after a shift to the right |
| R | 36 bits | Arithmetic register, direct code |
| ω | 1 bit | Condition signal, tested by JNZ |
| φ | event | Overflow signal, acts on the next command only |
| PC | 11 bits | Command counter (СЧК) |
| CMD | 18 bits | Command register (РГК), holds the command to run next |
| F | 12 bits | Loop counter in complement, with the stride bit |
| Drum | 2048 × 18 bits | Program and data |

ω stays until the next arithmetic operation. Control commands do not change it (A316 and K30). φ belongs to a single operation. The lamp φ is lit for that one tact. A separate trigger on a rack keeps a record until the operator resets it (M97 and M98).

## What R holds afterwards

Most operations also change R. After an addition it holds the magnitude of the operand with the sign of the result (T127 and T129). After a multiplication or division it is zero. After SIGN, SHIFT and the logical operations it holds a copy of S (T151, T158 and T163). Only REG loads R and leaves S alone.

R and S share one sign trigger, and REG sets it from the number it loads (T105 and T129). If that sign differs from the sign of S, the commands DIFF, MUL, AND, OR, XOR, NORM, STORE and PRINT read S with its digits inverted (A324). After REG use MAC, SHIFT, a jump or a command that loads S.

## When the state changes

The machine fetches the next command while the current one runs. At a stop the counter and the command register therefore show the next command, and the decoder lamps still show the previous one (Z15). The entries in this manual describe the state after the operation is complete.

Sources · T19 T105 T127 T129 T151 T158 T163 A316 A324 B433 K30 M97 M98 Z15
