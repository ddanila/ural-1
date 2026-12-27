// One instruction retirement and the following fetch. See README.md.
module control(
    input wire [10:0] pc,
    input wire [17:0] cmd,
    input wire [11:0] f,
    input wire active, omega, key,
    input wire [17:0] modifier,
    input wire overflow,
    input wire [1:0] response,
    input wire [17:0] stored,
    output reg [10:0] next_pc,
    output wire [11:0] next_f,
    output wire next_active,
    output wire [17:0] effective,
    output reg [1:0] stop
);
    wire [4:0] op = cmd[16:12];
    wire [10:0] target = cmd[10:0];
    reg [11:0] count;
    reg looping;
    // The counter is held cleared while its eleven count bits are all ones.
    wire exhausted = &count[10:0];
    assign next_f = exhausted ? 12'd0 : count;
    assign next_active = looping && !exhausted;
    wire repeat_loop = active && !(&f[10:0]);
    always @* begin
        next_pc = pc + 1'b1;
        count = f;
        looping = active;
        stop = 0;
        case (op)
            5'o21: if (omega) next_pc = target;
            5'o22: next_pc = target;
            5'o23: if (key && |cmd[2:0]) next_pc = pc + 2'd2;
            5'o24: if (repeat_loop) begin
                next_pc = target;
                count[10:0] = f[10:0] + (f[11] ? 2'd1 : 2'd2);
            end
            5'o25: begin
                count = ~cmd[11:0];
                looping = 1;
            end
            5'o37: stop = 1;
            1,3,4,5,6,7: if (overflow && response != 1) begin
                next_pc = pc + 2'd2;
                if (response == 2) stop = 2;
            end
        endcase
    end

    function automatic [17:0] cyclic(input [17:0] left, right);
        reg [18:0] total;
        begin
            total = {1'b0,left} + {1'b0,right};
            cyclic = total[17:0] + total[18];
        end
    endfunction
    wire [17:0] delta = {modifier[17],modifier[16:0] ^ {17{modifier[17]}}};
    wire [17:0] fetched = op == 5'o30 ? cyclic(stored,delta) : stored;
    assign effective = next_active && fetched[17] ?
                       cyclic(fetched,{7'h7f,next_f[10:0]}) : fetched;
endmodule
