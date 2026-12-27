// One symbolic production edge. Bind only under PRODUCT_FORMAL.
// T42 p. 41: six extra positions travel with both R and S. Re-express a
// selected complement-code transfer by subtracting from the all-ones word.
localparam [43:0] MASK43 = 44'h7ffffffffff;
wire [40:0] spec_half = ({r_sign ? 42'h20000000000 : 42'd0} + {r[34:0], r_low}) / 2;
wire [43:0] term = r[35] ? MASK43 - spec_half : {3'b0,spec_half};
wire [43:0] wide = {1'b0,acc} + (multiplier[34] ? term : 44'b0);
wire [43:0] residue = wide > MASK43 ? wide - MASK43 : wide;

// T42–43 pp. 41–42, T140–141 pp. 128–129. Round the absolute value
// numerically, then encode again. Same modular width as the data path.
wire [42:0] unsigned_mag = acc[42] ? ~acc : acc;
wire [43:0] nearest = {1'b0,unsigned_mag} + 44'd32;
wire [36:0] final_main = acc[42] ? ~nearest[42:6] : nearest[42:6];
// A positive sum shows its leading places before the carry and loses its extras.
wire [36:0] read_main = acc[42] ? final_main : acc[42:6];
wire [42:0] final_acc = {final_main,{6{read_main[36]}}};

reg [42:0] want_acc;
reg [35:0] want_r;
reg [5:0] want_low, want_count;
reg [34:0] want_multiplier;
reg [2:0] want_phase;
reg want_sign, want_omega, want_phi, want_tact, want_mac;

always @(posedge clk) begin
    want_acc <= acc;
    want_r <= r;
    want_low <= 0;
    want_sign <= 0;
    want_count <= count;
    want_multiplier <= multiplier;
    want_phase <= IDLE;
    want_omega <= omega;
    want_phi <= phi;
    want_tact <= 0;
    want_mac <= accumulate;
    case (phase)
        IDLE: begin
            want_acc <= op==MAC ? acc : 0;
            want_r <= {operand[35] != r[35],
                       op==MAC ? r[34:0] : (r[35] ? ~acc[40:6] : acc[40:6])};
            want_low <= op==MAC ? r_low : 0;
            want_sign <= op==MAC ? r_sign : 0;
            want_count <= 0;
            want_multiplier <= operand[34:0];
            want_mac <= op==MAC;
            want_phase <= PRODUCT;
            want_omega <= 0;
            want_phi <= 0;
        end
        PRODUCT: begin
            want_acc <= residue[42:0];
            want_r <= {r[35],spec_half[40:6]};
            want_low <= spec_half[5:0];
            want_count <= count + 1;
            want_multiplier <= {multiplier[33:0],1'b0};
            want_phase <= count<34 ? PRODUCT : ROUND;
        end
        ROUND: begin
            want_acc <= final_acc;
            want_r <= {read_main[36],35'b0};
            want_omega <= read_main[36];
            want_phi <= accumulate && read_main[36]!=read_main[35];
            want_tact <= 1;
        end
    endcase
end

(* keep *) wire mismatch =
    {acc,r,r_low,r_sign,count,multiplier,phase,omega,phi,tact,accumulate} !=
    {want_acc,want_r,want_low,want_sign,want_count,want_multiplier,want_phase,
     want_omega,want_phi,want_tact,want_mac};
(* keep *) wire admitted = !reset && ((phase==IDLE && start && (op==5 || op==6)) ||
                                       (phase==PRODUCT && count<=34) || phase==ROUND);
(* keep *) wire end_around = phase==PRODUCT && wide > MASK43 && multiplier[34];
(* keep *) wire discard = phase==PRODUCT && count==34 && r_low[0] && multiplier[34];
(* keep *) wire positive_tie = phase==ROUND && !acc[42] && acc[5:0]==32;
(* keep *) wire negative_tie = phase==ROUND && acc[42] && acc[5:0]==31;
(* keep *) wire accumulate_overflow = phase==ROUND && accumulate &&
                                      read_main[36]!=read_main[35];
(* keep *) wire late_carry = phase==ROUND && accumulate &&
                             final_main[35] && !read_main[36] && !read_main[35];
(* keep *) wire sign_digit = phase==PRODUCT && r_sign && multiplier[34];
