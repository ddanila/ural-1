module control_bench;
    reg [31:0] pc_in, cmd_in, f_in, active_in, omega_in, key_in, modifier_in,
               overflow_in, response_in, stored_in;
    wire [10:0] next_pc;
    wire [11:0] next_f;
    wire next_active;
    wire [17:0] effective;
    wire [1:0] stop;

    control dut(pc_in[10:0],cmd_in[17:0],f_in[11:0],active_in[0],omega_in[0],
                key_in[0],modifier_in[17:0],overflow_in[0],response_in[1:0],
                stored_in[17:0],next_pc,next_f,next_active,effective,stop);
    integer n;
    initial forever begin
        n = $fscanf(32'h80000000,"%d %d %d %d %d %d %d %d %d %d",
                    pc_in,cmd_in,f_in,active_in,omega_in,key_in,modifier_in,
                    overflow_in,response_in,stored_in);
        if (n<=0 && $feof(32'h80000000)) $finish(0);
        if (n!=10 || pc_in>=2048 || cmd_in>=262144 || f_in>=4096 ||
            active_in>1 || omega_in>1 || key_in>1 || modifier_in>=262144 ||
            overflow_in>1 || response_in>2 || stored_in>=262144)
            $fatal(1,"Invalid control input");
        #1;
        $display("%0d %0d %0d %0d %0d",next_pc,next_f,next_active,effective,stop);
        $fflush();
    end
endmodule
