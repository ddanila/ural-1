# Two small programs

These programs were written for this manual. Both run on the project’s C core as part of its checks.

## Add four half words

PROGRAM sum

The data are 000001, 000002, 000003 and 000004 at 0200–0203. The printer gives 000012000000. The program takes 13 tacts, or 0.13 s. The sum is a full word, so STORE and HALT use the full address 4210.

## Take a different path on overflow

PROGRAM fits

With 1/4 in 0400 and 1/8 in 0402 the sum is 3/8. The jump in 0102 runs, and the printer gives 140000000000. With 7/8 in 0402 the sum does not fit. φ makes the machine skip the jump, and the program halts with 777777777777 in S.
