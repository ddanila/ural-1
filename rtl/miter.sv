module miter(
    input wire [10:0] pc,
    input wire [17:0] cmd,
    input wire [11:0] f,
    input wire active, omega, key,
    input wire [17:0] modifier,
    input wire overflow,
    input wire [1:0] response,
    input wire [17:0] stored,
    output wire [10:0] next_pc, ref_pc,
    output wire [11:0] next_f, ref_f,
    output wire next_active, ref_active,
    output wire [17:0] effective, ref_effective,
    output wire [1:0] stop, ref_stop,
    output wire legal, mismatch, exhausted,
    output wire wrap, repeat_two, last_step, wrap_two, exit_loop, modify_negative, index_carry,
                overflow_stop, overflow_block, skip, halt
);
    control dut(.*);
    control_ref oracle(.next_pc(ref_pc),.next_f(ref_f),.next_active(ref_active),
                       .effective(ref_effective),.stop(ref_stop),.*);
    wire [4:0] op = cmd[16:12];
    // B326: the counter clears at 3777, so no step starts there. The proof of
    // `exhausted` shows that no step ends there either.
    assign legal = !(&f[10:0]) && response != 3 && (!overflow || op == 1 || op == 3 ||
                                     (op >= 4 && op <= 7));
    assign mismatch = {next_pc,next_f,next_active,effective,stop} !=
                      {ref_pc,ref_f,ref_active,ref_effective,ref_stop};
    assign exhausted = &next_f[10:0] || &ref_f[10:0];
    assign wrap = pc == 2047 && next_pc == 0 && op == 0;
    assign repeat_two = op == 5'o24 && active && f == 12'o3773 && next_f == 12'o3775;
    assign last_step = op == 5'o24 && active && f == 12'o7776 && !next_active &&
                       next_f == 0 && next_pc == cmd[10:0] && next_pc != pc+1'b1;
    assign wrap_two = op == 5'o24 && active && f == 12'o3776 && next_active &&
                      next_f == 0;
    assign exit_loop = op == 5'o24 && !active && f == 0 && next_f == 0 &&
                       next_pc == pc+1'b1 && next_pc != cmd[10:0];
    assign modify_negative = op == 5'o30 && modifier[17] && effective != stored;
    assign index_carry = op == 5'o25 && cmd[11:0] == 12'o2364 &&
                         stored == 18'o426430 && effective == 18'o424044;
    assign overflow_stop = overflow && stop == 2;
    assign overflow_block = overflow && response == 1 && next_pc == pc+1'b1;
    assign skip = op == 5'o23 && key && next_pc == pc+2'd2;
    assign halt = op == 5'o37 && stop == 1;
endmodule
