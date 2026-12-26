module cpu_bench;
    reg clk=0, reset=1, key=1;
    reg [1:0] response=0;
    reg [17:0] drum[0:2047];
    wire [10:0] fetch, pc;
    wire [11:0] address, f;
    wire [35:0] store, r;
    wire [17:0] cmd;
    wire [36:0] s;
    wire [5:0] extra;
    wire [1:0] stopped;
    wire write, active, omega, phi, tact, retire, unsupported;
    wire [35:0] operand = {drum[address[10:0]],18'b0};
    wire [17:0] stored = drum[fetch];
    control_cpu dut(.*);
    always #5 clk = !clk;
    initial #5000 $fatal(1,"Timeout");

    task check_step(input [10:0] expected_pc, input [17:0] expected_cmd,
                    input integer tacts);
        integer seen;
        begin
            seen = 0;
            while (!retire) begin
                if (unsupported !== 0) $fatal(1,"Unsupported command %o",cmd);
                if (tact) seen = seen+1;
                @(negedge clk);
            end
            if (tact) seen = seen+1;
            @(negedge clk);
            if (pc !== expected_pc || cmd !== expected_cmd || seen != tacts)
                $fatal(1,"PC %o cmd %o tacts %d",pc,cmd,seen);
        end
    endtask
    initial begin
        drum[0]=18'o250001;
        drum[1]=18'o420021;
        drum[2]=18'o210004;
        drum[4]=18'o240001;
        drum[5]=18'o230001;
        drum[7]=18'o300022;
        drum[8]=18'o010017;
        drum[10]=18'o370020;
        drum[11]=0;
        drum[16]=18'o700000;
        drum[17]=18'o700000;
        drum[18]=1;
        @(negedge clk);
        reset=0;
        #1;
        check_step(1,18'o420020,1);
        check_step(2,18'o210004,1);
        if (!omega) $fatal(1,"Negative load");
        check_step(4,18'o240001,1);
        check_step(1,18'o420021,1);
        check_step(2,18'o210004,1);
        check_step(4,18'o240001,1);
        check_step(5,18'o230001,1);
        check_step(7,18'o300022,1);
        check_step(8,18'o010020,1);
        check_step(10,18'o370020,1);
        if (!phi) $fatal(1,"Missing overflow");
        check_step(11,0,1);
        if (stopped !== 1 || r !== {18'o700000,18'b0}) $fatal(1,"Halt");

        reset=1;
        drum[0]=18'o020020;
        drum[1]=18'o070021;
        drum[2]=18'o220000;
        drum[16]=18'o100000;
        drum[17]=18'o200000;
        @(negedge clk);
        reset=0;
        #1;
        check_step(1,18'o070021,1);
        check_step(2,18'o220000,4);
        if (s !== 37'o0200000000000) $fatal(1,"Division");
        check_step(0,18'o020020,1);
        // Smolnikov M129 p. 128 and M131 p. 130, respectively.
        reset=1;
        drum[0]=18'o300020;
        drum[16]=18'o502360;
        drum[1]=18'o544130;
        @(negedge clk);
        reset=0;
        #1;
        check_step(1,18'o441550,1);

        reset=1;
        drum[0]=18'o252364;
        drum[1]=18'o426430;
        @(negedge clk);
        reset=0;
        #1;
        check_step(1,18'o424044,1);
        $display("RTL control and arithmetic programs passed");
        $finish(0);
    end
endmodule
