# Arithmetic

## Addition

ADD, SUB, DIFF and SUM use the same adder. It has 43 places: sign, overflow, 35 magnitude places and six extra places below them (T21). LOAD clears the extra places. MAC, MUL and DIV leave them clear after rounding. ADD, SUB and SUM keep them, so a long sum carries slightly more precision than one word.

## Overflow

ADD, SUB, MAC and DIV raise φ when the result does not fit. After an addition S still holds the whole result, because it has a separate overflow place. NORM can then bring it back into range with one shift to the right (T164). STORE and PRINT take the sign from the overflow place, so they give the wrong sign (T68 and T175). SUM never raises φ (T70).

A negative overflow sets both φ and ω. After an operation that may overflow, write the ordinary path first and the overflow path second. Chapter 11 has an example.

## Multiplication

The multiplicand is in R for MAC and in S for MUL. The machine adds shifted partial products and cuts each one to six extra places. It then rounds once (T42 and T45). This differs from rounding the exact product, and the last place can be different. An exact emulator must follow the partial products. Rounding alone never raises φ (T16 and T76).

## Division

The divisor must be larger in magnitude than S. Equal magnitudes also raise φ (K26). The quotient is formed without restoring the remainder, 18 places in each of two tacts, and the extra place rounds it (T147 and T149).

## Zeros

A zero multiplier gives +0 in MUL and leaves S unchanged in MAC. A zero multiplicand gives a zero with the usual sign of a product (Y213). A zero dividend gives +0 whatever the signs. The machine does not test the divisor for zero. It sets φ and leaves digits without meaning in S (Y214 and T142).

## What ω means

After ADD, LOAD, SUB, DIFF, MAC, MUL, DIV, SIGN, CONST, SUM, STORE and HALT ω is the sign of the result. The same command JNZ is therefore a test for a negative number here, and a test for zero after REG or AND.

Sources · T16 T21 T35 T37 T42 T45 T68 T70 T76 T142 T147 T149 T164 T175 K25 K26 K29 Y213 Y214
