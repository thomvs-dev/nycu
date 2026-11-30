// Self-checking testbench for bwf_systolic: plays a per-cycle stimulus file and compares every out_valid result,
// in candidate order, with the integer-reference distances.
// iverilog -g2012 -DSTIM=\"x.stim\" -DEXP=\"x.exp\" -DNC=<cycles> -DNV=<candidates> tb_systolic.v bwf_systolic.v
// -DEXPMAX=7 for the 3-bit top (reference distances saturate at 7). Gate level: -DGATE -DTOP=bwf_sys plus netlist and cell models; -DSDF=\"f.sdf\" (with -gspecify); -DVCD=\"f.vcd\".
`timescale 1ns/1ps
`ifndef EXPMAX
`define EXPMAX 15
`endif
`ifndef PERIOD
`define PERIOD 2.0
`endif
module tb;
    reg clk = 0, rst = 1;
    reg [5:0] rd_in = 0; reg [1:0] rf_in = 0;
    wire out_valid, accept; wire [3:0] edist;
    reg [7:0] stim [0:`NC-1];
    reg [3:0] exp_d [0:`NV-1];
    integer c, got, errs, accd, accr;
    always #(`PERIOD / 2) clk = ~clk;
`ifdef GATE
    `TOP dut (.clk(clk), .rst(rst), .rd_in(rd_in), .rf_in(rf_in), .out_valid(out_valid), .edist(edist), .accept(accept));
`else
    bwf_systolic dut (.clk(clk), .rst(rst), .rd_in(rd_in), .rf_in(rf_in), .out_valid(out_valid), .edist(edist), .accept(accept));
`endif
    initial begin
`ifdef SDF
        $sdf_annotate(`SDF, tb.dut);
`endif
        $readmemh(`STIM, stim); $readmemh(`EXP, exp_d);
        got = 0; errs = 0; accd = 0; accr = 0;
        repeat (3) @(negedge clk);
        rst = 0;
`ifdef VCD
        $dumpfile(`VCD); $dumpvars(1, tb.dut);
`endif
        for (c = 0; c < `NC; c = c + 1) begin
            rd_in = stim[c][7:2]; rf_in = stim[c][1:0];
            @(negedge clk);
            if (out_valid === 1'b1 && got < `NV) begin
                if (edist !== ((exp_d[got] > `EXPMAX) ? `EXPMAX : exp_d[got])) begin
                    if (errs < 10) $display("MISMATCH candidate %0d: dut %0d ref %0d", got, edist, exp_d[got]);
                    errs = errs + 1;
                end
                accd = accd + accept; accr = accr + (exp_d[got] <= 6);
                got = got + 1;
            end
        end
        $display("RESULT vectors %0d mismatches %0d accepts dut %0d ref %0d cycles %0d", got, errs + (`NV - got), accd, accr, `NC);
        $finish;
    end
endmodule
