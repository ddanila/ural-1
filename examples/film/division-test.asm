; Division test from a film of a real Ural-1, see README.md in this folder.
; Read from the film: the addresses of the six 07 commands, the order of the
; steps and most digits of the numbers. The other codes, the skipped stop and
; the addresses of the numbers are reconstructed.
; Set the switch that blocks overflow: group 5 overflows on purpose.
.entry start
.org 0216
start:
        02 @a1        ; dividend to S
        07 @b1        ; divide, four tacts
        14 @c1        ; compare with the expected quotient
        21 stop1      ; different: omega is set
        22 next1      ; equal: jump over the stop
stop1:  37 0          ; error
next1:
        02 @a2        ; dividend to S
        07 @b2        ; divide, four tacts
        14 @c2        ; compare with the expected quotient
        21 stop2      ; different: omega is set
        22 next2      ; equal: jump over the stop
stop2:  37 0          ; error
next2:
        02 @a3        ; dividend to S
        07 @b3        ; divide, four tacts
        14 @c3        ; compare with the expected quotient
        21 stop3      ; different: omega is set
        22 next3      ; equal: jump over the stop
stop3:  37 0          ; error
next3:
        02 @a4        ; dividend to S
        07 @b4        ; divide, four tacts
        14 @c4        ; compare with the expected quotient
        21 stop4      ; different: omega is set
        22 next4      ; equal: jump over the stop
stop4:  37 0          ; error
next4:
        02 @a5        ; dividend to S
        07 @b5        ; divide, four tacts
        14 @c5        ; compare with the expected quotient
        21 stop5      ; different: omega is set
        22 next5      ; equal: jump over the stop
stop5:  37 0          ; error
next5:
        02 @a6        ; dividend to S
        07 @b6        ; divide, four tacts
        14 @c6        ; compare with the expected quotient
        21 stop6      ; different: omega is set
        22 next6      ; equal: jump over the stop
stop6:  37 0          ; error
next6:
        02 @zero
        22 start      ; again, 50 tacts a pass

.org 0300
; 1: 0.126957 / 0.5 = 0.253914
a1: .word 040400400000
b1: .word 200000000000
c1: .word 101001000000
; 2: 0.3125 / 0.790569 = 0.395285
a2: .word 120000000000
b2: .word 312305410000
c2: .word 145142603267
; 3: -0.25 / -(1 - 2^-35) = 0.25
a3: .word 500000000000
b3: .word 777777777777
c3: .word 100000000000
; 4: -0.386422 / -0.929993 = 0.415511
a4: .word 542731060000
b4: .word 756050010000
c4: .word 152275640223
; 5: 0.875 / 0.693148 = 1.262356, overflow. 0.262356 is compared
a5: .word 340000000000
b5: .word 261344250000
c5: .word 103123432613
; 6: 0.001 / 0.002 = 0.5
a6: .word 000203044000
b6: .word 000406110000
c6: .word 200000000000
zero: .word 000000000000
