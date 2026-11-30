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
