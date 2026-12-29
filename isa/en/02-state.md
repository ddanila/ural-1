# Programmer’s model

FIGURE state

The arrows show how data moves, not how the machine is wired.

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

ω stays until the next arithmetic operation. Control commands do not change it (A316 and K30). φ belongs to a single operation. The lamp φ is lit for that one tact. A separate trigger on a rack keeps a record until the operator resets it (M97 and M98).

## What R holds afterwards

Most operations also change R. After an addition it holds the magnitude of the operand with the sign of the result (T127 and T129). After a multiplication or division it is zero. After SIGN, SHIFT and the logical operations it holds a copy of S (T151, T158 and T163). Only REG loads R and keeps S.

R and S share one sign trigger, and REG sets it from the number it loads (T105 and T129). If that sign differs from the sign of S, the commands DIFF, MUL, AND, OR, XOR, NORM, STORE and PRINT read S with its digits inverted (A324). After REG use MAC, SHIFT, a jump or a load of S.

Sources · T5 T6 T19 T68 T105 T127 T129 T151 T158 T163 A316 A324 B433 B472 K29 K30 M97 M98 Z7
