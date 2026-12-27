// Ural-1 arithmetic unit. See README.md for page references and timing assumptions.
module ural(
    input wire clk, reset, start,
    input wire [4:0] op,
    input wire [35:0] operand,
    output wire ready,
    output reg tact,
    output wire [36:0] s,
    output reg [35:0] r,
    output wire [5:0] extra,
    output reg omega, phi,
    output reg [35:0] store
);
    localparam [4:0] ADD=1, LOAD=2, SUB=3, DIFF=4, MAC=5, MUL=6, DIV=7,
                     SIGN=5'o10, SHIFT=5'o11, AND=5'o12, OR=5'o13,
                     DIFFER=5'o14, NORM=5'o15, REGLOAD=5'o17, CONST=5'o20,
                     SUM=5'o26;
    localparam [2:0] IDLE=0, PRODUCT=1, ROUND=2, DIVIDE=3, TRANSFER=4,
                     LEFT=5, EXPONENT=6, MOVE=7;
    reg [2:0] phase;
    reg [5:0] count;
    reg [42:0] acc;
    assign {s, extra} = acc;
    assign ready = phase == IDLE;

    function automatic [42:0] add43(input [42:0] a, b);
        reg [43:0] sum;
        begin
            sum = {1'b0,a} + {1'b0,b};
            add43 = sum[42:0] + {42'b0,sum[43]};
        end
    endfunction

    function automatic [42:0] encode(input negative, input [34:0] magnitude);
        encode = {43{negative}} ^ {2'b0,magnitude,6'b0};
    endfunction

    // R[35] exposes the shared sign trigger. See T130, T141 and T166.
    wire [34:0] magnitude = s[34:0] ^ {35{r[35]}};
    wire [42:0] argument = encode(operand[35] ^ (op==SUB), operand[34:0]);
    wire [42:0] added = (op==LOAD) ? argument :
                        (op==DIFF) ? add43(encode(0,magnitude), encode(1,operand[34:0])) :
                                     add43(acc,argument);

    // Direct words formed by 10, 12-14 and 20. The sign trigger selects the
    // code of S, except that 10 uses the sign digit of S (T151-152, T159-163).
    // 20 takes its 12-bit address from the low operand bits (T129).
    reg [35:0] word;
    always @* case (op)
        SIGN:    word = {operand[35], s[34:0] ^ {35{s[36]}}};
        AND:     word = {r[35],magnitude} & operand;
        OR:      word = {r[35],magnitude} | operand;
        DIFFER:  word = {r[35],magnitude} ^ operand;
        default: word = {operand[11],6'b0,operand[10:0],18'b0};
    endcase

    // The six extra places of R. A shift to the right moves digits into them.
    reg [5:0] r_low;
    // The sign register beside digit 35. Only 11 with no shift to the right
    // leaves the sign in it. 05 then shifts it into digit 35.
    reg r_sign;

    // One right shift of the multiplicand for each multiplier fraction bit.
    reg [34:0] multiplier;
    reg accumulate;
    wire [40:0] shifted_r = {r_sign,40'b0} | ({r[34:0],r_low} >> 1);
    wire [42:0] partial = {2'b0,shifted_r} ^ {43{r[35]}};
    wire [36:0] rounded = s[36] ? s - {36'b0,!extra[5]} :
                                  s + {36'b0, extra[5]};
    // The carry of positive rounding is later than the pulse that reads the
    // sign and overflow places. The negative correction is earlier.
    wire [1:0] seen = s[36] ? rounded[36:35] : s[36:35];

    // The six high quotient positions occupy the extra accumulator.
    reg [29:0] q;
    reg equal;
    wire [42:0] first = add43(acc,encode(!s[36],operand[34:0]));
    wire [36:0] twice = {s[35:0],s[36]};
    wire [36:0] adjust = {2'b0,r[34:0]} ^ {37{!twice[36]}};
    wire [37:0] trial = {1'b0,twice} + {1'b0,adjust};
    wire [36:0] remainder = trial[36:0] + {36'b0,trial[37]};
    wire digit = twice[36] == r[35];
    wire guard_digit = remainder[36] == r[35];
    wire [35:0] next_q = {extra[4:0],q,digit};
    wire [35:0] quotient = next_q + {35'b0,guard_digit};
    // Last of 36 transfer shifts. Copy overflow to sign, toggle by phi,
    // then subtract one low unit for a negative quotient (T149-151).
    wire qsign = s[34] ^ phi;
    wire [36:0] result = {qsign,s[34:0],extra[5]} - {36'b0,qsign};

    reg right;
    wire [35:0] exponent = {!right,11'b0,count,18'b0};

    always @(posedge clk) begin
        tact <= 0;
        store <= 0;
        if (reset) begin
            phase <= IDLE;
            acc <= 0;
            r <= 0;
            r_low <= 0;
            r_sign <= 0;
            omega <= 0;
            phi <= 0;
            q <= 0;
        end else case (phase)
            IDLE: if (start) begin
                omega <= 0;
                phi <= 0;
                count <= 0;
                r_sign <= op==MAC && r_sign;
                case (op)
                    LOAD, ADD, SUB, SUM, DIFF: begin
                        acc <= added;
                        r <= {added[42],operand[34:0]};
                        r_low <= 0;
                        omega <= added[42];
                        phi <= (op==ADD || op==SUB) && (added[42] ^ added[41]);
                        tact <= 1;
                    end
                    REGLOAD: begin
                        r <= operand;
                        r_low <= 0;
                        omega <= !(|operand[34:0]);
                        tact <= 1;
                    end
                    MAC, MUL: begin
                        accumulate <= op==MAC;
                        if (op==MUL) acc <= 0;
                        r <= {r[35] ^ operand[35], op==MAC ? r[34:0] : magnitude};
                        // R is not reset before 05, so its extra places take part.
                        r_low <= op==MAC ? r_low : 6'd0;
                        multiplier <= operand[34:0];
                        phase <= PRODUCT;
                    end
                    DIV: begin
                        acc <= first;
                        r <= operand;
                        r_low <= 0;
                        phi <= s[36] == first[42];
                        equal <= &first[42:6];
                        q <= 0;
                        phase <= DIVIDE;
                        tact <= 1;
                    end
                    SIGN, AND, OR, DIFFER, CONST: begin
                        acc <= encode(word[35],word[34:0]);
                        r <= word;
                        r_low <= 0;
                        case (op)
                            AND, OR: omega <= !(|word);
                            DIFFER:  omega <= |word;
                            default: omega <= word[35];
                        endcase
                        tact <= 1;
                    end
                    SHIFT: begin
                        // The counter takes digits 19-24 of S. A negative
                        // count shifts right. A positive one resets the extra
                        // places of R, even when it is zero (T54, T154-155).
                        right <= s[36];
                        count <= s[23:18] ^ {6{s[36]}};
                        if (!s[36]) r_low <= 0;
                        r_sign <= r[35] && s[36] && (&s[23:18]);
                        phase <= MOVE;
                    end
                    NORM: begin
                        right <= s[36] ^ s[35];
                        if (s[36] != s[35]) begin
                            r <= {r[35],1'b1,magnitude[34:1]};
                            r_low <= {magnitude[0],5'b0};
                            acc <= {2'b00,1'b1,magnitude,5'b0} ^ {43{r[35]}};
                            count <= 1;
                            phase <= EXPONENT;
                            tact <= 1;
                        end else begin
                            r <= {r[35],magnitude};
                            r_low <= 0;
                            phase <= LEFT;
                        end
                    end
                    default: phase <= IDLE;
                endcase
            end
            PRODUCT: begin
                {r[34:0],r_low} <= shifted_r;
                r_sign <= 0;
                multiplier <= multiplier << 1;
                if (multiplier[34]) acc <= add43(acc,partial);
                count <= count + 1'b1;
                if (count==34) phase <= ROUND;
            end
            ROUND: begin
                acc <= {rounded,{6{seen[1]}}};
                r_low <= 0;
                r_sign <= 0;
                // Both products write the sign of the result to the trigger
                // (wiring 8.63 A438, fig. 8.33 A358).
                r <= {seen[1],35'b0};
                omega <= seen[1];
                phi <= accumulate && (seen[1] ^ seen[0]);
                phase <= IDLE;
                tact <= 1;
            end
            DIVIDE: begin
                acc[42:6] <= remainder;
                count <= count + 1'b1;
                if (count==35) begin
                    {acc[5:0],q} <= quotient;
                    if (equal && !r[35]) phi <= !phi;
                    count <= 0;
                    phase <= TRANSFER;
                    tact <= 1;
                end else begin
                    {acc[5:0],q} <= next_q;
                    tact <= count==17;
                end
            end
            TRANSFER: begin
                count <= count + 1'b1;
                if (count==35) begin
                    acc <= {result,{6{qsign}}};
                    r <= {qsign,35'b0};
                    omega <= qsign;
                    phi <= phi || equal;
                    phase <= IDLE;
                    tact <= 1;
                end else begin
                    // T149 p. 136, И1 of tact four clears the register.
                    r[34:0] <= 0;
                    {acc,q} <= {acc[41:0],q,1'b0};
                end
            end
            MOVE: begin
                // The sign shifts with the digits (T54 p. 51).
                if (count!=0) begin
                    count <= count - 1'b1;
                    if (right) {r,r_low} <= {1'b0,r,r_low[5:1]};
                    else r <= r << 1;
                end else begin
                    acc <= {2'b0,r[34:0],r_low} ^ {43{r[35]}};
                    omega <= !(|r[34:0]);
                    phase <= IDLE;
                    tact <= 1;
                end
            end
            LEFT: begin
                // A true zero never meets the condition. The bound ends it.
                if (s[34] != r[35] || count==35) begin
                    omega <= !(|r[34:0]);
                    if (!(|r[34:0])) count <= 0;
                    phase <= EXPONENT;
                    tact <= 1;
                end else begin
                    acc[42:6] <= twice;
                    count <= count + 1'b1;
                end
            end
            EXPONENT: begin
                store <= {s[35],magnitude};
                r <= exponent;
                r_low <= 0;
                acc <= encode(exponent[35],exponent[34:0]);
                phase <= IDLE;
                tact <= 1;
            end
            default: phase <= IDLE;
        endcase
    end
`ifdef PRODUCT_FORMAL
    `include "product_properties.svh"
`endif
endmodule
