; Guide 1 for the DAC exhibit: 1 + 2 = 3, see README.md in this folder.
; The numbers are counted in units of the last place of a full word.
.entry start
.org 0020
start:  HALT @sum     ; tape is loaded: show the empty sum and wait
        LOAD @a       ; first number to S
        ADD @b        ; add the second number
        STORE @sum    ; store the sum on the drum
        PRINT         ; print S
        HALT @sum     ; stop and show the sum

.org 0200
a:      .word 000000000001
b:      .word 000000000002
sum:    .word 000000000000
