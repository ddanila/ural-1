module bench;
    reg clk=0, reset=1, start=0;
    reg [63:0] opcode, data;
    wire [4:0] op = opcode[4:0];
    wire [35:0] operand = data[35:0];
    wire ready, tact, omega, phi;
    wire [36:0] s;
    wire [35:0] r, store;
    wire [5:0] extra;

    ural dut(.*);
    always #5 clk = !clk;
    integer fields, cycles;
    initial begin
        @(negedge clk);
        reset = 0;
        forever begin
            fields = $fscanf(32'h80000000,"%d %d",opcode,data);
            if (fields<=0 && $feof(32'h80000000)) $finish(0);
            if (fields!=2 || $isunknown(opcode) || $isunknown(data) ||
                opcode>31 || data>=64'd68719476736) $fatal(1,"Invalid input");
            case (opcode[4:0])
                1,2,3,4,5,6,7,5'o15,5'o17,5'o26: start=1;
                default: $fatal(1,"Unsupported instruction");
            endcase
            cycles = 0;
            do begin
                @(negedge clk);
                start = 0;
                cycles = cycles + 1;
                if (cycles>80) $fatal(1,"Arithmetic instruction timed out");
                if (tact) $display("%0d %0d %0d %0d %0d %0d",s,r,extra,omega,phi,store);
            end while (!ready);
        end
    end
endmodule
