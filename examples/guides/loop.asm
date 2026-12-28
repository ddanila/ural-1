; Guide 2 for the DAC exhibit: 1 + 2 + 3 + 4 + 5 = 15, see README.md in this folder.
; The numbers are counted in units of the last place of a full word.
.entry start
.org 0020
start:  HALT @sum     ; tape is loaded: show the empty sum and wait
        BEGIN 0004    ; four repeats after the first pass
again:  LOAD @n       ; last number to S
        ADD @one      ; add 1: the next number
        STORE @n      ; keep it
        ADD @sum      ; add the sum so far
        STORE @sum    ; keep the new sum
        LOOP again    ; repeats left: go back
        PRINT         ; print S
        HALT @sum     ; stop and show the sum

.org 0200
one:    .word 000000000001
n:      .word 000000000000
sum:    .word 000000000000
