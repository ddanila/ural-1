"""Tests of clock.py; the numbers are worked out by hand from the rules in evidence/clock.md."""
import tempfile
import time
import unittest
from pathlib import Path

import clock
from clock import FAULTS, cases, check, log_line, main, new_position, run_lines, transfer

ONES = 0o777777777777


def random_log(lines=300, seed=1):
    return [log_line(*case) for case in cases(seed, lines)]


class HandWorked(unittest.TestCase):
    # These tests are about the drum phase. In them c0 is the cell three before word 1, so SL_j is at
    # X(c0+1+j), and `zone` in the arguments is the place of c0. `expect` works out where the zone number
    # starts: word 1 follows 3 + 2 cells later on punched tape and 5 + 7 on magnetic tape. It adds 20 turns
    # of travel, so that this is after the origin; the times in the comments leave these turns out.
    def expect(self, args, sl, end, stop, done, s, r, lag=0, coast=0):
        kind, cell, turns = args[0], args[4], 200_000_000
        args = list(args)
        args[7] += turns + 3 * cell - (5 if kind == "punch" else 12) * cell
        self.assertEqual(transfer(*args, lag, coast), dict(sl=sl + turns, end=end + turns, stop=stop + turns,
                                                           done=done + turns, s=s, r=r))

    # n = 0, T = 13,000,000, N = 1, tape starts at 10,000,000 at the start of c0.
    # SL_3 = X(c0+4) = 10,000,000 + 52,000,000 = 62,000,000; D = 62,300,000, in turn 6 at 2,300,000.
    # B1 trails at pulse 512, leads at pulse 384 = 384*1,873,000/512 = 1,404,750 into the zone:
    # turn 6 zone 0 at 1,742,750 is too early; taken are turn 6 zones 1, 2, 3 and turn 7 zone 0.
    # Fourth trailing edge 70,000,000 + 338,000 + 1,873,000 = 72,211,000;
    # next C4 (zone 1) = 70,000,000 + 2,239,000 - 18,000 = 72,221,000 = U5. SL_4 = 75,000,000 is later.
    # Word 2 is in the cell from 62,000,000. Its rows start at 63,625,000 + i*3,250,000. Row 3 ends at
    # 70,325,000; the next C120 trailing edge is 70,448,000, entry 70,618,000 < U5.
    # Row 4 starts at 73,375,000, too late. So R has rows 1-3 of word 2.
    def test_punch_full_n0(self):
        # Row 4 (bits 32,28,...,4) missing from all ones: 7 5 6 7 3 5 6 7 3 5 6 7.
        self.expect(("punch", 1, 1, 0, 13_000_000, 0, 0, 0, [0o123456712345, ONES, 0, 0]),
                    62_000_000, 72_221_000, 80_000_000, 90_000_000, 0o123456712345, 0o756735673567)

    def test_punch_half_n0(self):
        # Address 1 is the other half of word 0. Row 4 is the lowest bit of each octal digit.
        self.expect(("punch", 0, 1, 1, 13_000_000, 0, 0, 0, [0o123456000000, 0o777777000000, 0, 0]),
                    62_000_000, 72_221_000, 80_000_000, 90_000_000, 0o123456000000, 0o666666000000)

    def test_read_full_n0(self):
        # SL_3 is 30,000 later, D = 62,330,000: the same four B1 and U5. Rows of word 2 enter at
        # 62,180,000 + i*13,000,000/12: row 9 at 71,930,000 < U5, row 10 at 73,013,333 > U5: ten digits.
        # The last M3 is at 62,000,000 + 11,916,666 + 500,000 = 74,416,666 < 80,000,000: digit, 0, 0.
        self.expect(("read", 1, 1, 0, 13_000_000, 0, 0, 0, [0o123456712345, 0o765432176543, ONES, 0]),
                    62_030_000, 72_221_000, 80_000_000, 90_000_000, 0o123456712345, 0o765432176500)

    # n = 511 (address 1777), shortest cell T = 11,818,181, N = 2: an SL comes before U5.
    # SL_4 = 10,000,000 + 5*11,818,181 + 30,000 = 69,120,905; D = 69,420,905, at 9,420,905 in turn 6.
    # B1 trails at pulse 1 (1,873,000/512 = 3,658), leads at pulse 385 of the previous zone:
    # 385*1,873,000/512 = 1,408,408, so the leads are at 1,746,408 + 1,901,000*z, all before D.
    # Taken: turn 7 zones 1, 2, 3 and turn 8 zone 0 (its lead is in turn 7 zone 3).
    # Fourth trailing edge 80,341,658; next C4 80,000,000 + 2,221,000 = 82,221,000 = U5.
    # SL_5 = 80,939,086 < U5. The next C120 lead is 328,000 + 4*190,000 = 1,088,000: act 81,208,000.
    # So S = word 3. Word 4's cell starts at 80,909,086; digits enter at 81,089,086, 82,073,934 and
    # 83,058,782: two before U5. M3 at 80,909,086 + 1,969,696 + 500,000 = 83,378,782 moves d, d, 0.
    def test_read_half_n511_extra_sl(self):
        self.expect(("read", 0, 2, 0o1777, 11_818_181, 0, 0, 0,
                     [0o111111000000, 0o234567000000, 0o765432000000, 0]),
                    69_120_905, 82_221_000, 90_000_000, 100_000_000, 0o234567000000, 0o760000000000)

    # Recording, T = 11,818,181, N = 1, a2+4 = 1770+4 = 1774 (octal), n = 510: B1 trails at pulse 2
    # (7,316) and leads at pulse 386 of the zone before (1,412,066).
    def test_record_late_group_of_the_word_before(self):
        # SL_3 = 10,000,000 + 11,818,181 (c0) + 47,272,724 + 30,000 = 69,120,905: B1, U5 and the act of
        # SL_4 (81,208,000) as in the test above. Word N+2 enters R whole: its last B1 trails at
        # 80,345,316, the next C120 lead is 80,518,000, entry 80,638,000.
        # Word N+1: SL_2 = 57,302,724, D = 57,602,724. For n = 509 the last lead of turn 5 is near
        # 57,456,000, too early. Its B1 are turn 6 zones 1, 2, 3 and turn 7 zone 0, trailing at 70,348,974:
        # entry 70,638,000, after SL_3 acted (69,378,000). Its zone 0 group is OR-ed to word N+2,
        # and SL_4 takes both to S.
        self.expect(("record", 1, 1, 0o1770, 11_818_181, 0, 0, 11_818_181,
                     [1, 0o100200300400, 0o010020030040, 4]),
                    69_120_905, 82_221_000, 90_000_000, 100_000_000, 0o110020030040, 0)

    def test_record_sl_between_groups(self):
        # SL_3 = 10,000,000 + 9,850,343 (c0) + 47,272,724 + 30,000 = 67,153,067; D = 67,453,067, just after
        # the last lead of turn 6: 60,338,000 + 5,703,000 + 1,412,066 = 67,453,066.
        # So: turn 7 zones 1, 2, 3 and turn 8 zone 0, entry of the last group 80,638,000; U5 = 82,221,000.
        # SL_4 = 78,971,248 acts at 78,000,000 + 1,068,000 + 120,000 = 79,188,000: S has zones 1-3, and
        # zone 0 (the highest group) comes to R later.
        self.expect(("record", 1, 1, 0o1770, 11_818_181, 0, 0, 9_850_343, [1, 0, 0o123456712345, 4]),
                    67_153_067, 82_221_000, 90_000_000, 100_000_000, 0o000456712345, 0o123000000000)

    def test_record_longest_cell_wrap(self):
        # a2+4 = 1774+4 = 2000 (octal): n = 0. Tape starts at 30,000,000, c0 at 31,000,000.
        # SL_5 = 31,000,000 + 6*14,444,444 + 30,000 = 117,696,664; D = 117,996,664.
        # The last lead of turn 11 is 338,000 + 5,703,000 + 1,404,750 = 7,445,750 < 7,996,664, so all
        # four B1 of turn 12: the last trails at 127,914,000. Next C4 = 130,000,000 + 320,000.
        # SL_6 = 132,141,108 is later: the nominal S = [a2+2], R = [a2+4].
        self.expect(("record", 1, 3, 0o1774, 14_444_444, 20_000_000, 5_000, 1_005_000, [1, 2, 3, 4]),
                    117_696_664, 130_320_000, 140_000_000, 150_000_000, 2, 3)

    def test_record_half(self):
        # The step is one half word, so a2+2 = 1776+2 = 2000 (octal): n = 0, times as above.
        # It is even: zones 0 and 1 give both groups. Word N+1 is at 1777, odd, n = 511:
        # SL_4 = 103,252,220, D = 103,552,220, leads at 103,647,408 (zone 2), 105,548,408 (zone 3),
        # then zones 0 and 1, which it does not use. Both groups are in R long before SL_5.
        self.expect(("record", 0, 3, 0o1776, 14_444_444, 20_000_000, 5_000, 1_005_000,
                     [0, 0o123456000000, 0o654321000000, 0o777777000000]),
                    117_696_664, 130_320_000, 140_000_000, 150_000_000, 0o123456000000, 0o654321000000)

    # A full transfer with both ends odd has the times of the even addresses one lower: n is the same.
    def test_record_full_odd_ends(self):
        # As in test_record_longest_cell_wrap, but a2 = 1775 (octal) and a2+4 = 2001: n = 0. Zones 2 and 3
        # give the odd half as the two highest groups; nothing comes from zones 0 and 1.
        self.expect(("record", 1, 3, 0o1775, 14_444_444, 20_000_000, 5_000, 1_005_000,
                     [0, 0o123456000000, 0o654321000000, 0o777777000000]),
                    117_696_664, 130_320_000, 140_000_000, 150_000_000, 0o123456000000, 0o654321000000)
        # As in test_record_sl_between_groups: only zone 0 comes after SL_4, and it is not used.
        # So S has all of word N+2, and R stays empty.
        self.expect(("record", 1, 1, 0o1771, 11_818_181, 0, 0, 9_850_343, [0, 0, 0o123456000000, 0]),
                    67_153_067, 82_221_000, 90_000_000, 100_000_000, 0o123456000000, 0)

    def test_input_full_odd_ends(self):
        # As in test_punch_full_n0 and test_read_full_n0: S and R still collect whole tape words.
        self.expect(("punch", 1, 1, 1, 13_000_000, 0, 0, 0, [0o123456712345, ONES, 0, 0]),
                    62_000_000, 72_221_000, 80_000_000, 90_000_000, 0o123456712345, 0o756735673567)
        self.expect(("read", 1, 1, 1, 13_000_000, 0, 0, 0, [0o123456712345, 0o765432176543, ONES, 0]),
                    62_030_000, 72_221_000, 80_000_000, 90_000_000, 0o123456712345, 0o765432176500)

    def test_lead_on_count_0(self):
        # n = 384: B1 trails at pulse 128 (468,250) and leads at pulse 512 of the zone before.
        # SL_3 = 10,000,000 + 9,920,000 (c0) + 52,000,000; D = 72,220,000 is after the lead of zone 1
        # at 72,211,000, though before the zone start 72,239,000. So turn 7 zones 2, 3 and turn 8 zones
        # 0, 1: 82,239,000 + 468,250 = 82,707,250; next C4 = 80,000,000 + 4,140,000 - 18,000.
        self.expect(("punch", 1, 1, 0o1400, 13_000_000, 0, 0, 9_920_000, [5, 0, 0, 0]),
                    71_920_000, 84_122_000, 90_000_000, 100_000_000, 5, 0)

    # The whole layout, with the arguments as they stand in a log. T = 13,000,000, n = 0, N = 1; the tape
    # rests just before the zone number. The leads for n = 0 are at 1,742,750 + 1,901,000*z.
    def test_punch_layout(self):
        # 8 cells = 104,000,000. LAG = 50,000,000: the tape moves from 60,000,000. Number 3 cells, empty 2,
        # word 1: SL_3 = 60,000,000 + 6*13,000,000 = 138,000,000; D = 138,300,000, after all leads of
        # turn 13. The last B1 of turn 14 trails at 147,914,000; next C4 = 150,320,000 < SL_4 = 151,000,000.
        # Row 4 of word 2 ends at 149,575,000, enters at 149,758,000 + 170,000: whole.
        self.assertEqual(
            transfer("punch", 1, 1, 0, 13_000_000, 0, 104_000_000, 104_000_000,
                     [0o123456712345, 0o765432176543, 0, 0], 50_000_000, 2),
            dict(sl=138_000_000, end=150_320_000, stop=160_000_000, done=170_000_000,
                 s=0o123456712345, r=0o765432176543))

    def test_magnetic_layout_lag_and_coast(self):
        # 15 cells = 195,000,000. LAG = 25,000,000: the tape moves from 35,000,000. Number 5 cells, empty
        # 7, word 1: SL_3 = 35,000,000 + 13*13,000,000 + 30,000 = 204,030,000; D = 204,330,000.
        # Leads: turn 20 zones 2, 3, turn 21 zones 0, 1; the last trails at 214,112,000, next C4 at
        # 214,122,000 < SL_4. Digits of word 2 enter at 204,180,000 + i*1,083,333: i = 9 at 213,930,000,
        # i = 10 is too late. The last M3, at 216,416,666, comes before the stop: ten digits.
        for coast in (0, 15):                        # the machine does not wait for the coast
            self.assertEqual(
                transfer("read", 1, 1, 0, 13_000_000, 0, 195_000_000, 195_000_000,
                         [0o123456712345, 0o765432176543, 0, 0], 25_000_000, coast),
                dict(sl=204_030_000, end=214_122_000, stop=220_000_000, done=230_000_000,
                     s=0o123456712345, r=0o765432176500))
        # Travel 220,000,000 - 10,000,000 - 25,000,000 = 185,000,000. Coast 2 cells: 406,000,000.
        # Coast 15 cells: 195 + 185 + 195 = 575 million, less the loop of 43 cells, 559 million.
        for coast, place in ((2, 406_000_000), (15, 16_000_000)):
            self.assertEqual(new_position(195_000_000, 0, 220_000_000, 13_000_000, 25_000_000, coast,
                                          559_000_000), place)


class Rules(unittest.TestCase):
    def test_pulses(self):
        self.assertEqual(clock.pulse_time(1), 338_000 + 3_658)
        self.assertEqual(clock.pulse_time(512), 338_000 + 1_873_000)
        self.assertEqual(clock.pulse_time(0), 338_000 + 5_703_000 + 1_873_000 - 10_000_000)

    def test_c120(self):
        self.assertEqual(clock.c120_after(27_999), 148_000)
        self.assertEqual(clock.c120_after(28_000), 298_000)       # the lead must be later
        self.assertEqual(clock.c120_after(9_828_000), 10_148_000)

    def test_row_maps(self):
        for table, bits in ((clock.PUNCH_FULL, range(1, 37)), (clock.PUNCH_HALF, range(19, 37))):
            self.assertEqual(sorted(sum(table, [])), list(bits))

    def test_1024_words_is_fast(self):
        args = ("read", 1, 1024, 0o3776, 13_000_000, 0, 0, 0, [ONES] * 4, 25_000_000, 2)
        began = time.perf_counter()
        for _ in range(100):
            transfer(*args)
        self.assertLess((time.perf_counter() - began) / 100, 0.010)


class Check(unittest.TestCase):
    def test_own_log_agrees(self):
        self.assertEqual(check(random_log()), ([], 300))

    def test_each_field_is_compared(self):
        line = random_log(1)[0]
        for field in clock.FIELDS:
            old = dict(p.split("=") for p in line.split()[1:])[field]
            new = str(int(old[-1]) ^ 1)
            differences, _ = check([line.replace(f" {field}={old}", f" {field}={old[:-1]}{new}")])
            self.assertEqual(len(differences), 1, field)
            self.assertIn(f": {field} logged", differences[0])

    def test_each_fault_is_detected(self):
        log = random_log(400) + [line for seed in range(5) for line in run_lines(seed, 20)]
        self.assertEqual(check(log), ([], 500))
        for fault in FAULTS:
            with self.subTest(fault):
                caught = {text.split(":")[0] for text in check(log, fault)[0]}
                self.assertGreaterEqual(len(caught), 10)

    def test_unusable_line_and_layout(self):
        self.assertEqual(len(check(["transfer kind=read"])[0]), 1)
        t = 13_000_000
        # A loop of one zone with one word: 8+3+2+1+7 = 21 cells punched, 15+5+7+1+15 = 43 magnetic.
        for kind, origin, zone, loop, wrong in (
                ("punch", 0, 8, 21, 0), ("punch", 9, 29, 21, 0), ("punch", 0, 29, 21, 1),    # one loop
                ("punch", 0, 7, 21, 1), ("punch", 0, 10, 21, 1),                             # layout
                ("read", 0, 15, 43, 0), ("read", 16, 58, 43, 0), ("read", 0, 58, 43, 1),
                ("read", 0, 14, 43, 1), ("read", 0, 17, 43, 1), ("record", 0, 8, 43, 1)):
            line = log_line(kind, 1, 1, 0, t, 0, origin * t, zone * t, [0] * 4, 0, 0, loop=loop * t)
            self.assertEqual(len(check([line])[0]), wrong, (kind, origin, zone, loop))

    def test_positions_across_lines(self):
        t, loop = 13_000_000, 559_000_000

        def line(kind, start, origin, zone, cell=t, lag=25_000_000, coast=2, loop=loop):
            return log_line(kind, 1, 1, 0, cell, start, origin, zone, [0] * 4, lag, coast, loop=loop)

        # The transfer of test_magnetic_layout_lag_and_coast, done at 230,000,000, position 406,000,000;
        # then the other tape; then the same tape, whose zone number has passed: 195 + 559 = 754 million.
        first = line("read", 0, 195_000_000, 195_000_000)
        other = line("punch", 230_000_000, 0, 104_000_000, loop=21 * t)
        second = line("read", 10**9, 406_000_000, 754_000_000)
        moved = line("read", 10**9, 406_000_001, 754_000_000)
        self.assertEqual(check([first, other, second], one_run=True), ([], 3))
        differences, _ = check([first, other, moved])
        self.assertEqual(differences, ["line 3: origin logged 406000001, expected 406000000"])
        # A new run: time goes back, or a setting changes. Another loop: another layout.
        self.assertEqual(check([moved, first])[0], [])
        self.assertEqual(len(check([moved, first], one_run=True)[0]), 1)
        for change in ({"lag": 0}, {"coast": 15}, {"loop": 44 * t}):
            self.assertEqual(check([first, line("read", 10**9, 1, 15 * t, **change)])[0], [], change)
        other_cell = line("read", 10**9, 1, 15 * 12_350_000, cell=12_350_000, loop=43 * 12_350_000)
        self.assertEqual(check([first, other_cell])[0], [])

    def test_exit_status(self):
        lines = random_log(5)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, "log")
            for text, status in (("\n".join(["other"] + lines), 0), ("nothing here\n", 1),
                                 (lines[0].replace(" done=", " done=1"), 1)):
                path.write_text(text)
                self.assertEqual(main([str(path)]), status)


if __name__ == "__main__":
    unittest.main()
