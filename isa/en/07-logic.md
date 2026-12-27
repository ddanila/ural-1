# Logic, shifts and scaling

AND, OR and XOR work on all 36 bits of the direct code, sign included. S is converted from its complement code first and back afterwards (T162). A mask therefore looks the same as the number on paper.

## Taking a word apart

    LOAD 4400     the word
    AND  4402     a mask with ones in the wanted places

After AND, ω = 1 means that none of the wanted bits is set. With XOR the sense is reversed: ω = 1 means that the words differ (T60).

A half word from an odd address meets the low half of S in these three operations. In arithmetic the same half word meets the high half (Y216).

## Shifting

SHIFT takes its count from S and its operand from R.

    CONST 0003    three places left
    REG   4400    the word to move, S is kept
    SHIFT         the result in S and R

A positive S shifts to the left and a negative S to the right. For seven places to the right Smolnikov writes CONST 4107 (M125). Only bits 19–24 are counted. The 1 in 4107 lies above them and has no effect on the count. Bits that leave the word are lost. A shift by 36 or more leaves zero.

## Normalizing

NORM stores the fraction shifted until its highest place is one. It returns the shift in S, ready for a later SHIFT or for the exponent of a floating number. Its result is not rounded (T65). Ural-1 has no floating-point commands. The library routines of the time build on NORM.

Sources · T54 T60 T65 T158 T162 T163 K26 K27 K28 M125 M126 Y216
