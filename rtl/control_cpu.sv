// Abstract drum ports: external memory returns a half for fetch, an
// aligned direct operand for data (half in bits 35:18), and accepts
// normalization stores with forwarding to a coincident fetch.
module control_cpu(
    input wire clk, reset, key,
    input wire [1:0] response,
    input wire [17:0] stored,
    input wire [35:0] operand,
    output wire [10:0] fetch,
    output wire [11:0] address,
    output wire write,
    output wire [35:0] store,
    output reg [10:0] pc,
    output reg [17:0] cmd,
    output reg [11:0] f,
    output reg active,
    output wire [36:0] s,
    output wire [35:0] r,
    output wire [5:0] extra,
    output wire omega, phi, tact, retire, unsupported,
    output reg [1:0] stopped
);
    wire [4:0] op = cmd[16:12];
    assign address = cmd[11:0];
    wire arithmetic = (op >= 1 && op <= 5'o15) || op == 5'o17 || op == 5'o20 ||
                      op == 5'o26 || op == 5'o37;
    wire idle = op == 0 || op == 5'o27 || op == 5'o33 ||
                op == 5'o35 || op == 5'o36;
    assign unsupported = !(arithmetic || idle || (op >= 5'o21 && op <= 5'o25)
                            || op == 5'o30);
    wire ready, alu_tact;
    reg issued;
    wire run = !reset && !stopped && !unsupported;
    wire start = run && arithmetic && !issued;
    assign retire = run && (!arithmetic || (issued && ready));
    assign tact = run && (arithmetic ? alu_tact : 1'b1);
    assign write = retire && op == 5'o15;
    // 20 takes its constant from the address of the command.
    wire [35:0] word = op == 5'o20 ? {24'b0,cmd[11:0]} : operand;
    ural alu(clk,reset,start,op == 5'o37 ? 5'o02 : op,word,
             ready,alu_tact,s,r,extra,omega,phi,store);

    wire [10:0] next_pc;
    wire [11:0] next_f;
    wire next_active;
    wire [17:0] effective;
    wire [1:0] stop;
    control step(pc,cmd,f,active,omega,key,operand[35:18],arithmetic && phi,
                 response,stored,next_pc,next_f,next_active,effective,stop);
    assign fetch = reset ? 0 : next_pc;

    always @(posedge clk) begin
        if (reset) begin
            pc <= 0;
            cmd <= stored;
            f <= 0;
            active <= 0;
            issued <= 0;
            stopped <= 0;
        end else if (retire) begin
            pc <= next_pc;
            cmd <= effective;
            f <= next_f;
            active <= next_active;
            stopped <= stop;
            issued <= 0;
        end else if (start) issued <= 1;
    end
endmodule
