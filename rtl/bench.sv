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
`ifdef TRACE_PRODUCT
    // Record the operation selected on the rising edge, then sample the
    // resulting registers on the falling edge. Count is the DUT's own index.
    integer part, step;
    always @(posedge clk) begin
        case (dut.phase)
            dut.IDLE:     begin part=1; step=0; end
            dut.PRODUCT:  begin part=1; step=dut.count+1; end
            dut.ROUND:    begin part=1; step=36; end
            dut.DIVIDE:   begin part=2+dut.count/18; step=1+dut.count%18; end
            dut.TRANSFER: begin part=4; step=dut.count+1; end
            default:      begin part=0; step=0; end
        endcase
    end
`endif
    initial begin
        @(negedge clk);
        reset = 0;
        forever begin
            fields = $fscanf(32'h80000000,"%d %d",opcode,data);
            if (fields<=0 && $feof(32'h80000000)) $finish(0);
            if (fields!=2 || $isunknown(opcode) || $isunknown(data) ||
                opcode>31 || data>=64'd68719476736) $fatal(1,"Invalid input");
            case (opcode[4:0])
                1,2,3,4,5,6,7,5'o10,5'o11,5'o12,5'o13,5'o14,5'o15,5'o17,
                5'o20,5'o26: start=1;
                default: $fatal(1,"Unsupported instruction");
            endcase
            cycles = 0;
            do begin
                @(negedge clk);
                start = 0;
                cycles = cycles + 1;
                if (cycles>80) $fatal(1,"Arithmetic instruction timed out");
`ifdef TRACE_PRODUCT
                if (op==5 || op==6 || op==7)
                    $display("%0d %0d %0d %0d %0d %0d %0d %0d %0d",
                             op,part,step,s,r,extra,omega,phi,
                             op==7 ? 6'd0 : dut.r_low);
`else
                if (tact) $display("%0d %0d %0d %0d %0d %0d",s,r,extra,omega,phi,store);
`endif
            end while (!ready);
        end
    end
endmodule
