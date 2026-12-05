// Self-checking testbench for bwf_filter: streams every vector, compares edist with the integer reference.
// With -DEARLY the DUT may finish before row L: streaming stops at done; accept must match the reference
// on every vector and edist must match whenever the reference accepts (rejected: edist must exceed TH).
// RTL:  iverilog -g2012 -DSEMI=1 -DFREESTART=1 -DU=1 -DVEC=\"vec_x.hex\" -DN=1200 tb_bwf.v bwf_filter.v
// Gate: add -DGATE -DTOP=bwf_u1 and the netlist + cell models (parameters fixed in the netlist); -DVCD=\"x.vcd\" dumps tb.dut.
`timescale 1ns/1ps
`ifndef SEMI
`define SEMI 1
`endif
`ifndef FREESTART
`define FREESTART 1
`endif
`ifndef U
`define U 1
`endif
`ifndef EARLY
`define EARLY 0
`endif
`ifndef N
`define N 100
`endif
`ifndef PERIOD
`define PERIOD 10.0
`endif
module tb;
    localparam L = 150, W = 6, B = 4;
    localparam LR = `SEMI ? L + W : L;
    localparam U = `U;
    localparam VW = 4 + 2 * LR + 2 * L;
    reg clk = 0, rst = 1, start = 0;
    reg [2*(W+1)-1:0] ref_init = 0;
    reg [2*U-1:0] rd_bases = 0, rf_bases = 0;
    wire done, accept;
    wire [B-1:0] edist;
    reg [VW-1:0] vec [0:`N-1];
    reg [VW-1:0] v;
    integer n, c, u, errs, acc_ref, acc_dut, cyc, early_n;
    always #(`PERIOD / 2) clk = ~clk;
`ifdef GATE
    `TOP dut (.clk(clk), .rst(rst), .start(start), .ref_init(ref_init), .rd_bases(rd_bases),
                    .rf_bases(rf_bases), .done(done), .edist(edist), .accept(accept));
`else
    bwf_filter #(.SEMI(`SEMI), .FREESTART(`FREESTART), .U(U), .EARLY(`EARLY)) dut (.clk(clk), .rst(rst), .start(start),
                    .ref_init(ref_init), .rd_bases(rd_bases), .rf_bases(rf_bases), .done(done), .edist(edist), .accept(accept));
`endif
    function [1:0] rdb(input integer p); rdb = (p < L) ? v[2*p +: 2] : 2'b00; endfunction
    function [1:0] rfb(input integer p); rfb = (p < LR) ? v[2*L + 2*p +: 2] : 2'b00; endfunction
    initial begin
`ifdef SDF
        $sdf_annotate(`SDF, tb.dut);
`endif
        $readmemh(`VEC, vec);
        errs = 0; acc_ref = 0; acc_dut = 0; cyc = 0;
        repeat (3) @(negedge clk);
        rst = 0;
`ifdef VCD
        $dumpfile(`VCD); $dumpvars(1, tb.dut);
`endif
        for (n = 0; n < `N; n = n + 1) begin
            v = vec[n];
            @(negedge clk);
            start = 1;
            for (u = 0; u <= W; u = u + 1) ref_init[2*u +: 2] = rfb(u);
            @(negedge clk);
            start = 0; cyc = cyc + 1;
            for (c = 0; c < L / U && !(`EARLY && done); c = c + 1) begin
                for (u = 0; u < U; u = u + 1) begin
                    rd_bases[2*u +: 2] = rdb(c * U + u);
                    rf_bases[2*u +: 2] = rfb(c * U + W + 1 + u);
                end
                @(negedge clk); cyc = cyc + 1;
            end
            if (done !== 1'b1) begin $display("ERROR: done not set at vector %0d", n); errs = errs + 1; end
            if (`EARLY ? (accept !== (v[VW-1 -: 4] <= 6) || (v[VW-1 -: 4] <= 6 && edist !== v[VW-1 -: 4]) || (v[VW-1 -: 4] > 6 && edist <= 6))
                       : (edist !== v[VW-1 -: 4])) begin
                if (errs < 10) $display("MISMATCH vector %0d: dut %0d ref %0d", n, edist, v[VW-1 -: 4]);
                errs = errs + 1;
            end
            acc_ref = acc_ref + (v[VW-1 -: 4] <= 6); acc_dut = acc_dut + accept;
        end
        $display("RESULT vectors %0d mismatches %0d accepts dut %0d ref %0d cycles %0d", `N, errs, acc_dut, acc_ref, cyc);
        $finish;
    end
endmodule
