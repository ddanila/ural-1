# Ural arithmetic RTL

From the repository root, `make -C rtl` builds an Icarus simulation.
`make -C rtl test` checks the examples below, directed edge cases and
1,024 seeded signed proper fractions against nearest-integer division.
`make -C rtl synth` synthesizes the arithmetic module and checks it with Yosys.
For example, to load 91/256 and divide by 7/16, run

```sh
printf '2 12213813248\n7 15032385536\n' | vvp build/ural.vvp
```

The bench accepts decimal opcode and unsigned decimal 36-bit direct word
pairs on stdin. The octal codes 15, 17 and 26 therefore take decimal 13,
15 and 22. A fresh process resets to zero. Each tact produces one decimal
row `S R extra omega phi store`. Store is zero except at the end of 15,
where it carries the direct word. The input word for 15 is ignored.
There is no memory, PC, fetch or stop logic.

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
  registers. Either zero sets ω. Both operations clear φ. The described
  setup for 04, 06 and 15 assumes the trigger agrees with S. Use 17 to
  prepare 05, as a different sign can invalidate this setup.
* **05 and 06.** T41–43 pp. 40–42, T46 p. 44, T80 p. 77, T105–106
  pp. 99–100 and T138–141 pp. 126–129. Use R and retain S for 05.
  Copy S into R and clear S for 06. Combine signs, then shift R right
  once for each multiplier bit from high to low. Keep six extra places
  and add each selected partial product in the indicated code. At the end,
  increment the main word for a positive value with high extra bit set,
  decrement for a negative value with that bit clear, and fill the extra
  positions with the sign. Clear R magnitude, update ω from the sign and
  enable overflow only for 05. Only 05 rewrites the trigger at I5.
  T44 table 8.2 and T45 p. 43 show a negative rounding correction.
* **15.** T63–67 pp. 60–64, T164 p. 148, T166–168 pp. 150–152 and
  T170–171 pp. 154–155. On overflow shift the magnitude with a leading
  one right once in R, keeping the lost bit in the high extra position
  on transfer back to S. Otherwise leave the magnitude in R and rotate
  main S left until its leading fraction position differs from the sign.
  The model skips redundant rotations for either zero and sets ω for
  both zeros. In tact two write the normalized value, then return the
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

## Assumptions and open cases

The main-word sign correction by φ is interpreted as modulo-two addition
(T149 p. 136). The transfer shifter zero-fills, and final negative correction
adds all ones without end-around carry (T151 p. 138). The model samples
after each tact, including preliminary rounding. Intermediate bit patterns
deduced from these rules have medium confidence.

Two [open readings](../reference/discrepancies.csv) remain unresolved.
For a zero multiplier no magnitude pulse selects a transfer (T139 p. 127).
With 06 this leaves cleared S even if the combined sign in the trigger is
negative. Always assigning product sign parity to zero is a competing
interpretation. For a zero divisor this circuit still performs the shifts
and equality test. No saturation or special fallback is added. Neither
this extrapolation nor a bounded zero result settles division by zero.
