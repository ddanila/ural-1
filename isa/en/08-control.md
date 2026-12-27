# Branches, loops and changed commands

## Branches

JMP always jumps and JNZ jumps when ω = 1. KEY looks at a console key and skips the next command when the key is on. The operator’s manual contradicts itself on this. Its worked example and Smolnikov agree on the rule given here (Z11 and M119).

## Skip after overflow

When an operation raises φ, the machine skips the next command. Two console switches change this. One blocks the skip. The other also stops the machine (Z7).

## Loops

BEGIN n stores n in complement and turns indexing on. A command with a minus sign, which is bit 18, is an indexed command. Before it runs, the remaining n is subtracted from the whole command word. LOOP subtracts the stride and jumps back while n was not zero (K30 and M132).

    BEGIN 0003
    -ADD  0203     runs with 0200, 0201, 0202, 0203
    LOOP  …        to the ADD

The written address is the last one, not the first. For full words use stride two: BEGIN 4000 plus twice the number of repeats. An odd offset with stride two never reaches zero (M134).

There is only one loop counter. For nested loops, save it with -CONST 7777 and STORE, then restore it with MOD and BEGIN 7777, or BEGIN 3777 for stride one (M135).

## Changing the next command

MOD adds a half word to the next command as it is fetched. The change applies before indexing and does not reach the drum (B443). Indexing and MOD both work on all 18 bits with end-around carry, so a careless value also changes the operation. Keep loops away from the wrap at 3777 (M134).

Sources · K29 K30 K31 K32 M119 M130 M132 M134 M135 B326 B433 B443 Z7 Z11
