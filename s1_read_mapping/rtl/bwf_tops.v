// ORFS top modules: free-end, free-start filter (as used on real reads), U rows per clock.
module bwf_u1 (input clk, input rst, input start, input [13:0] ref_init, input [1:0] rd_bases,
               input [1:0] rf_bases, output done, output [3:0] edist, output accept);
    bwf_filter #(.SEMI(1), .FREESTART(1), .U(1)) f (.clk(clk), .rst(rst), .start(start), .ref_init(ref_init),
        .rd_bases(rd_bases), .rf_bases(rf_bases), .done(done), .edist(edist), .accept(accept));
endmodule
module bwf_u10 (input clk, input rst, input start, input [13:0] ref_init, input [19:0] rd_bases,
                input [19:0] rf_bases, output done, output [3:0] edist, output accept);
    bwf_filter #(.SEMI(1), .FREESTART(1), .U(10)) f (.clk(clk), .rst(rst), .start(start), .ref_init(ref_init),
        .rd_bases(rd_bases), .rf_bases(rf_bases), .done(done), .edist(edist), .accept(accept));
endmodule
// Systolic (glitch-free) filter, free start and free end (A2b).
module bwf_sys (input clk, input rst, input [5:0] rd_in, input [1:0] rf_in,
                output out_valid, output [3:0] edist, output accept);
    bwf_systolic s (.clk(clk), .rst(rst), .rd_in(rd_in), .rf_in(rf_in), .out_valid(out_valid), .edist(edist), .accept(accept));
endmodule
// 3-bit systolic filter (A3): same accept decisions as the 4-bit version for TH = 6 (values saturate at 7, as in
// DART-PIM's 3-bit linear WF). edist[3] is tied to 0 so the testbench port width is unchanged.
module bwf_sys3 (input clk, input rst, input [5:0] rd_in, input [1:0] rf_in,
                 output out_valid, output [3:0] edist, output accept);
    wire [2:0] e3;
    bwf_systolic #(.B(3)) s (.clk(clk), .rst(rst), .rd_in(rd_in), .rf_in(rf_in), .out_valid(out_valid), .edist(e3), .accept(accept));
    assign edist = {1'b0, e3};
endmodule
// Early-rejection versions (A7): stop a candidate once every band cell of the newest row exceeds TH.
module bwf_u1e (input clk, input rst, input start, input [13:0] ref_init, input [1:0] rd_bases,
                input [1:0] rf_bases, output done, output [3:0] edist, output accept);
    bwf_filter #(.SEMI(1), .FREESTART(1), .U(1), .EARLY(1)) f (.clk(clk), .rst(rst), .start(start), .ref_init(ref_init),
        .rd_bases(rd_bases), .rf_bases(rf_bases), .done(done), .edist(edist), .accept(accept));
endmodule
module bwf_u10e (input clk, input rst, input start, input [13:0] ref_init, input [19:0] rd_bases,
                 input [19:0] rf_bases, output done, output [3:0] edist, output accept);
    bwf_filter #(.SEMI(1), .FREESTART(1), .U(10), .EARLY(1)) f (.clk(clk), .rst(rst), .start(start), .ref_init(ref_init),
        .rd_bases(rd_bases), .rf_bases(rf_bases), .done(done), .edist(edist), .accept(accept));
endmodule
// Early-rejection 3-bit systolic filter (A7b): kill_e / kill_o tell the controller to swap a slot's candidate.
module bwf_sys3e (input clk, input rst, input [5:0] rd_in, input [1:0] rf_in,
                  output out_valid, output [3:0] edist, output accept, output kill_e, output kill_o);
    wire [2:0] e3;
    bwf_systolic #(.B(3), .EARLY(1)) s (.clk(clk), .rst(rst), .rd_in(rd_in), .rf_in(rf_in), .out_valid(out_valid),
        .edist(e3), .accept(accept), .kill_e(kill_e), .kill_o(kill_o));
    assign edist = {1'b0, e3};
endmodule
