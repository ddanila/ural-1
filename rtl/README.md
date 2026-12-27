# Ural RTL

From the repository root, `make -C rtl` builds an Icarus simulation.
`make -C rtl test` checks the examples below, directed edge cases and
1,024 seeded signed proper fractions against nearest-integer division.
`make -C rtl synth` synthesizes the arithmetic module and checks it with Yosys.
For example, to load 91/256 and divide by 7/16, run

```sh
printf '2 12213813248\n7 15032385536\n' | vvp build/ural.vvp
```

The bench accepts decimal opcode and unsigned decimal 36-bit direct word
pairs on stdin. The octal codes 10–17, 20 and 26 therefore take decimal
8–15, 16 and 22. It accepts 01–07, 10–15, 17, 20 and 26. For 20 the word holds
the 12-bit constant in its lowest bits. For 11 the word is ignored. A fresh process resets to zero. Each tact produces one decimal
row `S R extra omega phi store`. Store is zero except at the end of 15,
where it carries the direct word. The input word for 15 is ignored.
This arithmetic bench omits memory, PC, fetch and stop logic.

Present a valid instruction with `start` when `ready` is high. Rising edges
clock the registers and synchronous reset. Sample outputs when `tact`
is high after an edge. Consecutive edges may both report a tact. The
bench samples on the falling edge. Internal clock counts are implementation
choices. A clock can combine transfers or represent one shift. The model
omits drum waits, gate delays and pulse widths. It makes no claim of
schematic fidelity.

## Register transfers and evidence

All T references identify scans of the Moscow 1958 Ural technical
description, volume II, in the [source register](../reference/README.md).
The pages cited below were checked on the scans. Confidence is high for the
described transfers. Inferences and exceptions are identified separately.

* **Encoding.** T30 p. 30, T32–35 pp. 31–34, T100 p. 94 and T102 p. 96
  describe the 35-bit fraction and the extra positions. S has two leading
  bits, sign then overflow. Complement all 43 positions including the six
  extra bits for a negative input. Add the outgoing carry back into the low
  position. Preserve both zeros. R reports the sign trigger above 35
  magnitude positions. The trigger is shared, so the sign can change while
  the magnitude remains in R (T105–106 pp. 99–100, T127 p. 117).
  R has six extra places of its own. The arithmetic bench does not print them.
* **01, 02, 03, 26.** T33–35 pp. 32–34, T38 p. 37, T70 p. 67,
  T127–129 pp. 117–119. Load clears the accumulator before addition.
  Subtract reverses the operand sign. The result sign supplies ω and
  the shared trigger. Unlike 01 and 03, 02 and 26 suppress φ when the two
  leading positions differ. T37 p. 36 and T39 p. 38 exercise negative
  overflow and subtraction.
* **04 and 17.** T38 p. 37, T41 p. 40, T68–69 pp. 65–66, T129–130
  pp. 119–120 and T133 p. 122. For 04 transfer S through R under the
  sign trigger, omitting the two leading and six extra positions. Reload
  the magnitude, subtract the operand magnitude, and latch the result sign
  in R and ω. See T40 p. 39. For 17 only R changes among the data
  registers. Either zero sets ω. Both operations clear φ. After 17 the
  trigger can differ from the sign of S. The section on signs and zeros
  gives the effect on 04, 06 and 15.
* **05 and 06.** T41–43 pp. 40–42, T46 p. 44, T80 p. 77, T105–106
  pp. 99–100 and T138–141 pp. 126–129. Use R and retain S for 05.
  Copy S into R and clear S for 06. Combine signs, then shift R right
  once for each multiplier bit from high to low. Keep six extra places
  and add each selected partial product in the indicated code. At the end,
  increment the main word for a positive value with high extra bit set,
  decrement for a negative value with that bit clear, and fill the extra
  positions with the sign that ω reads. Clear R magnitude, update ω from the sign and
  enable overflow only for 05. Both write the sign of the result to the
  trigger at I5.
  T44 table 8.2 and T45 p. 43 show a negative rounding correction.
* **10.** T52–53 pp. 49–50 and T151–154 pp. 138–140. Read the digits of S by
  the sign digit of S, not by the trigger. The operand supplies the new sign.
  ω is one for a negative result. In the example of T53 the final row is a
  misprint. The test follows the third row.
* **11.** T52–57 pp. 49–54 and T154–158. The sign of S gives the direction. The
  counter takes digits 19–24 of S, so a count of 64 shifts by nothing. Shift
  the sign with the digits. On a shift to the right the sign enters digit 35
  and the last digits stay in the extra places of R. ω is one when all 35
  digits of the result are zero, whatever its sign. φ stays zero and nothing
  is rounded.
* **12, 13, 14.** T55–62 pp. 52–59 and T159–163 pp. 144–147. Read S by the
  trigger and combine all 36 digits with the operand in direct code. ω is one
  in 12 and 13 when all 36 digits are zero, and in 14 when any digit differs.
  An odd half as the operand is outside this model.
* **20.** T69 p. 66 and T129 p. 119. The constant fills digits 19–29 and its
  bit 12 is the sign. ω is one for a negative constant, as T69 says. T129 says
  that ω is always zero.
* **15.** T63–67 pp. 60–64, T164 p. 148, T166–168 pp. 150–152 and
  T170–171 pp. 154–155. On overflow shift the magnitude with a leading
  one right once in R, keeping the lost bit in the high extra position
  on transfer back to S. Otherwise leave the magnitude in R and rotate
  main S left until its leading fraction position differs from the trigger.
  S also rotates when the magnitude in R is zero. The model stops after 35
  places. Then ω is set and the count is cleared to −0. Rotation leaves a
  true zero unchanged.
  In tact two write the normalized value, then return the
  exponent in R and S with unit at position 19. Right gives +1 and left
  gives a negative count, including negative zero. Preserve ω and clear φ.

### 07 by tact

1. T46–47 pp. 44–45, T98 p. 92, T142 p. 130 and T145 p. 132.
   Load the divisor into R and clear ω. Subtract its magnitude from
   positive S or add it to negative S with 43-bit carry. Set φ when the
   sign stays the same. Detect equality by all ones in the main 37 bits.
2. T48 p. 46, T83 p. 79, T100 p. 94, T102 p. 96 and T146–147
   pp. 133–134. Rotate the 37-bit remainder left, compare the shifted sign
   with the divisor sign to generate a one on equality, and add or subtract
   the divisor magnitude according to the shifted sign. Repeat 18 times.
   The quotient shifts into the 30-bit quotient register with the six extra
   positions above it. Carry recirculates within main S. R, φ and ω hold.
3. T85 p. 81 and T147–149 pp. 134–136. Generate 18 more digits and add
   the final sign comparison to the quotient without another shift.
   For equality detected in tact one, toggle φ for a positive divisor.
4. T48 p. 46, T93 p. 88 and T149–151 pp. 136–138. Shift 36 places
   from the quotient into S, duplicate the overflow bit into sign and
   toggle sign by φ. Set φ on equality. For negative results subtract
   one main unit and fill the extra positions with ones. Return the sign
   in ω and the trigger with cleared R magnitude. T49 table 8.3 and
   T50–51 pp. 47–48 give the 13/16 example. The second-tact remainder
   and extra positions in the test follow from the shifts, while the
   third-tact rounding and final S appear in the example.

## Assumptions

The main-word sign correction by φ is interpreted as modulo-two addition
(T149 p. 136). The transfer shifter zero-fills, and final negative correction
adds all ones without end-around carry (T151 p. 138). The model samples
after each tact, including preliminary rounding. Intermediate bit patterns
deduced from these rules have medium confidence.

## Signs and zeros

The rules and their sources are in
[Zeros, signs and odd addresses](../evidence/signs-and-odd-addresses.md).
`make -C rtl test` checks them for the commands in this model. The model
has no 16 or 32.

* **Trigger and S differ.** This happens after 17 with an operand of the
  other sign and after 0 ÷ 0 with equal signs. 04, 06 and 12–15 invert
  the digits of S when the trigger is one. 10 and 11 use the sign digit of S
  instead. 04 and 06 ignore the sign digit of S.
  15 compares the sign and overflow digits of S to choose the direction.
  The stored word takes its sign from the overflow digit.
* **Products.** A zero multiplier gives +0 in 06 and leaves the sum
  unchanged in 05. A zero multiplicand with a negative product sign gives
  −0 in 06. In 05 it turns +0 into −0 and leaves any other sum unchanged.
  The trigger and ω take the sign of the result.
* **Division.** The model does not test for a zero divisor. The ordinary
  steps give the results in the table of the rules, with φ set. Zero divided
  by a nonzero number gives +0.

After 0 ÷ 0 with equal signs, S has sign 0 and ones in the extra positions. In
05 with a zero factor the rounding step then adds one unit. S becomes sign 1,
overflow 0, digits zero. ω and the trigger stay zero and φ is one.

## Extra places

The rules and their sources are in
[The extra places of R and S](../evidence/extra-places.md).

* A shift to the right in 11 and in tact one of 15 moves digits from R into its
  extra places. R then goes to S together with them.
* Going from S to R takes the 35 digits only.
* After a command, only 11 to the right leaves digits in the extra places of R.
  11 with count −0 and the control commands keep them. All others clear them.
  05 first uses them in the multiplicand.
* 01, 03, 26, 05 and tact one of 07 add in 43 places, with the extra places
  of S. 17 keeps them. A shift to the left does not move them.
* The equality test of 07 sees 37 places. A remainder between −1 and 0 units
  therefore counts as zero.

One more bit, the sign register, stands beside digit 35 of R. 11 without a
shift, on a negative count, leaves it equal to the sign of R. 05 then multiplies
by the magnitude of R plus one, as the register enters digit 35 with the first
shift. Every command that clears the extra places of R clears it too. The
benches do not print it.

A positive 05 reads ω, φ and the trigger before the rounding carry. A sum of 35
ones that rounds up to one therefore leaves φ zero. A negative 05 reads them
after its correction. The proof covers both.

## Arithmetic events

`make -C rtl product-test` builds and checks `build/product.vvp`. Use the
same input as for the ordinary bench. Only 05, 06 and 07 emit lines.
Each decimal row is `op tact step S R extra omega phi r_low`. The two
indices are local to the instruction. R includes the raw sign trigger.
`r_low` holds the six extra places of R and reads zero for 07. In step 0 of 05
it is nonzero only after 11 to the right.

| Opcode | Tact | Steps | Registers sampled after the clock edge |
|---|---:|---|---|
| 05, 06 | 1 | 0 | Setup and sign pulse, without a right shift |
| 05, 06 | 1 | 1–35 | Right shift, then conditional addition |
| 05, 06 | 1 | 36 | Negative correction, positive rounding, clearing and flags |
| 07 | 1 | 0 | Initial subtraction and φ test |
| 07 | 2, 3 | 1–18 | Remainder and quotient digit, including preliminary rounding and equality adjustment on the final edge of tact three |
| 07 | 4 | 1–36 | Clear R magnitude by the first shift, finish sign correction and flags on the last edge |

These are register samples. The bench combines the И4 and И5 actions
for products (T140–141 pp. 128–129). The sign and 35 fraction positions
span four groups of nine A5 pulses in figure 8.34 (T137 p. 125).
The bench omits intervening drum waits. Likewise one step of division in
tacts two and three represents one A6 cycle (T145–148 pp. 132–135).
For tact four see T149–151 pp. 136–138, figure 8.39.

The test includes a small example of the shift loss described on T42
p. 41 and T139 p. 127. In units of 2⁻³⁵ take decimal magnitudes 5726623062
and 3. Their product numerator is 2³⁴ + 2. A single exact rounding would
give one unit. The selected shifts by 34 and 35 places retain 21 and 10
guard units. Their sum of 31 rounds to zero. Reversing the inputs gives
the same retained sum because each pair of set bits at positions i and j
contributes exactly when i + j ≥ 29, counting from zero at the low end.

### Product edge proof

`make -C rtl product-proof` uses Yosys SAT to check one rising edge of
`ural` against [an arithmetic monitor](product_properties.svh). Assume
reset inactive and one of three states at the first time step. Admit
idle with start and opcode 05 or 06, a shift with count 0–34, or the
rounding state. All other register inputs are arbitrary two-state values
of their declared widths. This includes the extra places of R, which 05
keeps at its start and 06 clears. The monitor halves the extended magnitude,
forms the signed contribution by subtraction from all ones, reduces
end-around carry and rounds the absolute value. It checks S and its
extras, R, its low bits and sign register, multiplier, sequence state, count, accumulate
mode, ω, φ and tact indication at the second time step. This proves a
local transition. It does not prove reachability, a whole multiply from
reset or elapsed time.

`build/verification/product-rtl.json` stores symbolic starting states
for seven cover goals and thirteen deliberate changes to temporary RTL
copies. Icarus checks each witness against the original and checks for
the predicted mismatch on each faulty copy. The faults exercise shifting,
guard retention, carry, bit selection, termination, both correction paths,
overflow detection, the time of reading φ, the sign written to the trigger,
and the extra places and sign register that R brings to 05.

## Control, drum interface and arithmetic integration

`make -C rtl control-test` synthesizes `control_cpu` and runs short Icarus
programs with a drum test double. Reset samples the command at half zero on
the rising edge. Memory supplies `stored` at `fetch` and a direct word at
`address` (a half occupies bits 35–18 with zeros below). For 30 the upper
half must contain the addressed raw modifier. The caller handles alignment,
forwards any normalization write to a coincident fetch and samples `store`
at `write`. These combinational ports, synchronous reset, zero starting PC
and unrestricted read bandwidth are test conventions. Drum rotation, odd
full accesses and external devices are outside this model.

Sample `tact` and `retire` before the rising edge. PC, F and the command
advance together on retirement. The arithmetic unit runs once per issue,
including a load for 37. It takes all commands of the arithmetic bench. 20 gets
its constant from the address. A division test counts four tacts before advance.
The model works at instruction boundaries and does not count idle tacts:
those after skipped commands, repeated fetches after a store and the second
tact of 30. Each control instruction therefore takes one tact here.
Control uses ω for branching and the current arithmetic result's φ for
overflow. The exposed arithmetic latches hold across control-only steps.
Other instructions outside the arithmetic and selected control subset
assert `unsupported` and hold. Reset releases a stop.

The separate `build/control.vvp` bench accepts unsigned decimal rows
`pc cmd f active omega key modifier overflow response stored` and emits
`next_pc next_f next_active effective stop`. Supply the current effective
command, the selected switch, a fresh overflow event, and the raw half at
the resulting PC. Response 0/1/2 selects normal/block/stop. Stop 0/1/2
means running/halt/overflow. Unselected opcodes advance by one in this
projection. The bench carries no state between rows.

### Control evidence

Page IDs refer to the [registered editions](../reference/README.md).
The following rules have high confidence except where qualified.

* Krinitsky K29–31 pp. 254–256 table 8.1 and Smolnikov M119–120
  pp. 118–119 describe 21 (ω), 22 (always), 23 (skip on selected key
  1–7), and 24/25. M130–131 pp. 129–130 give the complemented count, stride and addition
  of the low eleven F bits extended above with ones to a marked command.
  The M131 test indexes 426430 by 2364 to get 424044.
* Description volume III (B433 p. 187, B326 p. 188): the loop counter
  clears when its eleven count bits reach 3777, in the same step as the 24
  or 25 that produces the value. All twelve bits become zero and indexing
  ends, so the next fetch is not indexed. The 24 that makes the last step
  still jumps. A later 24 falls through until the next 25. A 25 with
  address 0000 or 4000 clears at once. Stride two from an odd count passes
  3777 and stays active with zero count bits.
* K32 p. 257 and M120 p. 119, M129 p. 128 describe 30. Complement
  the magnitude of a negative modifier, add to the raw command and
  recirculate carry. The M129 test adds 502360 to 544130 to get 441550.
* K33 p. 259 table 8.1 and M121 p. 120 give idle positions and halt
  with a load and successor address. Zhdanyuk Z7 p. 6 gives the three
  responses to φ. Use the K+2 variant, excluding the early machine
  mentioned in the footnote.
* Modeling assumptions include 11-bit PC wrap, key zero disabled, an
  initially cleared and inactive F, low eleven count bits wrapping
  independently on a double step, and modification before indexing. The
  proof checks consistency with these choices.

### SAT boundary

After the report driver generates `build/verification/ref.sv`, run `make
-C rtl equivalence-rtl`. Yosys checks simultaneous equality of all five
outputs for arbitrary two-state inputs with response 0–2 and overflow
permitted only on 01, 03–07. Memory samples and F are unconstrained,
except that F may not start with count bits 3777: the counter clears there
(B326 p. 188). A second proof shows that no step in either model leaves F
with those count bits, so the excluded inputs cannot follow from an allowed
one. Other F values that no program reaches are included, and an inactive
one is kept. Each cover asks whether one such transition exists. No
reachability from reset, drum
consistency, clocked wrapper equivalence or arithmetic correctness
follows from this combinational result.

`build/verification/rtl.json` records each cover and deliberate fault with
a decimal input row and both output rows. Feed the input row to
`vvp build/control.vvp` to reproduce the unmodified output. The proof
driver also compiles each temporary mutant and replays its SAT witness
through both simulations. A missing witness or replay mismatch fails.

The ten mutations saturate the sequential PC at 3777, restrict indexing
to the twelve address bits, hold the PC on halt, invert the conditional
branch, reverse the loop stride, keep the counter at 3777, drop the jump
of the last 24, drop end-around carry, ignore the modifier or disable
overflow stop. For the indexing fault a borrow out of the address should
change the operation field. For the halt fault the stop reason still
agrees while the successor address differs.
