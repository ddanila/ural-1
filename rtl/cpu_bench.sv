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

    // The step under test in isolation, for inputs no program can reach.
    reg [17:0] one_cmd;
    reg [11:0] one_f;
    reg one_active;
    wire [10:0] one_pc;
    wire [11:0] one_next_f;
    wire one_next_active;
    wire [17:0] one_effective;
    wire [1:0] one_stop;
    control one(11'd8,one_cmd,one_f,one_active,1'b0,1'b0,18'd0,1'b0,2'd0,
                18'o420021,one_pc,one_next_f,one_next_active,one_effective,
                one_stop);

    task check_held(input [17:0] command, input [11:0] count);
        begin
            one_cmd = command;
            one_f = count;
            one_active = 1;
            #1;
            if (one_pc !== 9 || one_next_f !== 0 || one_next_active !== 0 ||
                one_effective !== 18'o420021)
                $fatal(1,"Held counter %o %o",command,count);
        end
    endtask

    task check_loop(input [11:0] expected_f, input expected_active);
        if (f !== expected_f || active !== expected_active)
            $fatal(1,"F %o active %b",f,active);
    endtask

    // 0: the given 25; 1: 24 to 3; 3: a marked command; 4: 24 to 3.
    task load_loop(input [17:0] setup);
        begin
            reset=1;
            drum[0]=setup;
            drum[1]=18'o240003;
            drum[2]=18'o270000;
            drum[3]=18'o670021;
            drum[4]=18'o240003;
            drum[5]=18'o270000;
            @(negedge clk);
            reset=0;
            #1;
        end
    endtask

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
        if (r !== {18'o700000,18'b0}) $fatal(1,"Control command changed R");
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

        // One unit of the upper half shifted right by 19 places is half a low
        // unit. 00 and 27 keep it in S and R. 0.5 - 0.5 * 0.75 rounds to 0.
        reset=1;
        drum[0]=18'o204023;
        drum[1]=18'o170020;
        drum[2]=18'o110000;
        drum[3]=18'o000000;
        drum[4]=18'o270000;
        drum[5]=18'o050021;
        drum[6]=0;
        drum[16]=1;
        drum[17]=18'o700000;
        @(negedge clk);
        reset=0;
        #1;
        check_step(1,18'o170020,1);
        check_step(2,18'o110000,1);
        check_step(3,18'o000000,1);
        check_step(4,18'o270000,1);
        check_step(5,18'o050021,1);
        if (s !== 0 || extra !== 32 || r !== 0) $fatal(1,"Extra places");
        check_step(6,0,1);
        if (s !== 0 || extra !== 0) $fatal(1,"Accumulation after a shift");

        // 37 loads as 02 and clears the extra places.
        reset=1;
        drum[3]=18'o370021;
        @(negedge clk);
        reset=0;
        #1;
        check_step(1,18'o170020,1);
        check_step(2,18'o110000,1);
        check_step(3,18'o370021,1);
        check_step(4,18'o270000,1);
        if (s !== 37'o1477777777777 || extra !== 63 || stopped !== 1) $fatal(1,"Halt after a shift");

        // The last step jumps and clears. The next 24 falls through.
        load_loop(18'o250001);
        check_step(1,18'o240003,1);
        check_loop(12'o7776,1);
        check_step(3,18'o670021,1);
        check_loop(0,0);
        check_step(4,18'o240003,1);
        check_step(5,18'o270000,1);
        check_loop(0,0);

        // A zero count clears at once with either stride.
        load_loop(18'o250000);
        check_step(1,18'o240003,1);
        check_loop(0,0);
        check_step(2,18'o270000,1);
        check_loop(0,0);
        load_loop(18'o254000);
        check_step(1,18'o240003,1);
        check_loop(0,0);
        check_step(2,18'o270000,1);
        check_loop(0,0);

        // Stride two with an even count ends.
        load_loop(18'o254002);
        check_step(1,18'o240003,1);
        check_loop(12'o3775,1);
        check_step(3,18'o670021,1);
        check_loop(0,0);
        check_step(4,18'o240003,1);
        check_step(5,18'o270000,1);
        check_loop(0,0);

        // With an odd count it passes 3777, stays active and goes on.
        load_loop(18'o254001);
        check_step(1,18'o240003,1);
        check_loop(12'o3776,1);
        check_step(3,18'o664022,1);
        check_loop(0,1);
        check_step(4,18'o240003,1);
        check_step(3,18'o664024,1);
        check_loop(2,1);

        check_held(18'o240003,12'o7777);
        check_held(18'o240003,12'o3777);
        check_held(18'o270000,12'o7777);
        check_held(18'o270000,12'o3777);
        $display("RTL control and arithmetic programs passed");
        $finish(0);
    end
endmodule
