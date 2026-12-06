// Closed-loop testbench for the early-rejection systolic filter (A7b). The testbench is the stream controller: it
// feeds two interleaved candidate slots (schedule of make_systolic_stim.py), watches kill_e / kill_o, and when a
// slot's cut is all > TH it drops that candidate and starts the next one in the slot's next stream cycle.
// Checks: killed candidates must have reference distance > TH; every surviving candidate must give
// edist = min(ref, EXPMAX). -DNOKILL ignores the kill flags (plain bwf_sys3 schedule, same vectors).
// RTL:  iverilog -g2012 -DVEC=\"v.hex\" -DN=2000 tb_systolic_early.v bwf_systolic.v
// Gate: -DGATE -DTOP=bwf_sys3e + netlist and cell models; -DSDF=\"f.sdf\" (with -gspecify); -DVCD=\"f.vcd\".
`timescale 1ns/1ps
`ifndef PERIOD
`define PERIOD 2.0
`endif
`ifndef EXPMAX
`define EXPMAX 7
`endif
module tb;
    localparam L = 150, W = 6, N = L + W, TH = 6, VW = 4 + 2 * N + 2 * L;
    reg clk = 0, rst = 1;
    reg [5:0] rd_in = 0; reg [1:0] rf_in = 0;
    wire out_valid, accept, kill_e, kill_o; wire [3:0] edist;
    reg [VW-1:0] vec [0:`N-1];
    always #(`PERIOD / 2) clk = ~clk;
`ifdef GATE
    `TOP dut (.clk(clk), .rst(rst), .rd_in(rd_in), .rf_in(rf_in), .out_valid(out_valid), .edist(edist),
              .accept(accept), .kill_e(kill_e), .kill_o(kill_o));
`else
    wire [2:0] e3;
    bwf_systolic #(.B(3), .EARLY(1)) dut (.clk(clk), .rst(rst), .rd_in(rd_in), .rf_in(rf_in), .out_valid(out_valid),
        .edist(e3), .accept(accept), .kill_e(kill_e), .kill_o(kill_o));
    assign edist = {1'b0, e3};
`endif
    integer cand [0:1], base [0:1];          // candidate in slot (-1 none) and its schedule base
    integer fifo [0:`N-1]; integer fh, ft;   // candidates whose last row entered, in output order
    integer c, s, i, nxt, errs, kills, kbad, outs, accd, accr, dref, lastev, T, fr, fa;
    function integer dist_of(input integer n); dist_of = vec[n][VW-1 -: 4]; endfunction
    task check_kill(input integer sl, input integer cyc);
        begin
            T = cyc - base[sl];
            if (cand[sl] >= 0 && T >= W + 1 && T <= 2 * L - W - 4) begin
                if (dist_of(cand[sl]) <= TH) begin
                    if (kbad < 10) $display("BAD KILL candidate %0d ref %0d at T %0d", cand[sl], dist_of(cand[sl]), T);
                    kbad = kbad + 1;
                end
                kills = kills + 1; cand[sl] = -1; lastev = cyc;
            end
        end
    endtask
    initial begin
`ifdef SDF
        $sdf_annotate(`SDF, tb.dut);
`endif
        $readmemh(`VEC, vec);
        fr = 0; fa = 0; errs = 0; kills = 0; kbad = 0; outs = 0; accd = 0; accr = 0; fh = 0; ft = 0; nxt = 0; lastev = 0;
        cand[0] = -1; cand[1] = -1; base[0] = 0; base[1] = 0;
        repeat (3) @(negedge clk);
        rst = 0;
`ifdef VCD
        $dumpfile(`VCD); $dumpvars(1, tb.dut);
`endif
        c = 0;
        while (outs + kills < `N) begin
            // stream entry for the slot that owns this cycle (slot s owns cycles c = s mod 2)
            s = c % 2;
            if (cand[s] < 0 || (c - base[s] + W) / 2 >= N) begin
                if (cand[s] >= 0 || nxt < `N) begin
                    if (nxt < `N) begin cand[s] = nxt; nxt = nxt + 1; base[s] = c + W; end
                    else cand[s] = -1;
                end
            end
            if (cand[s] >= 0) begin
                i = (c - base[s] + W) / 2;
                if (i == 0) rd_in = 6'd0;
                else if (i <= L) rd_in = {(i == L) ? 1'b1 : 1'b0, (i < 7) ? i[2:0] : 3'd7, vec[cand[s]][2 * (i - 1) +: 2]};
                else rd_in = {1'b0, 3'd7, 2'b00};
                rf_in = (i >= 1) ? vec[cand[s]][2 * L + 2 * (i - 1) +: 2] : 2'b00;
                if (i == L) begin fifo[ft] = cand[s]; ft = ft + 1; end
            end else begin rd_in = {1'b0, 3'd7, 2'b00}; rf_in = 2'b00; end
            @(negedge clk);
            // outputs of cycle c
            if (out_valid === 1'b1) begin
                dref = dist_of(fifo[fh]);
                if (edist !== ((dref > `EXPMAX) ? `EXPMAX : dref)) begin
                    if (errs < 10) $display("MISMATCH candidate %0d: dut %0d ref %0d", fifo[fh], edist, dref);
                    errs = errs + 1;
                end
                accd = accd + accept; accr = accr + (dref <= TH);
                if (accept !== 1'b1 && dref <= TH) fr = fr + 1;
                if (accept === 1'b1 && dref > TH) fa = fa + 1;
                fh = fh + 1; outs = outs + 1; lastev = c;
            end
`ifndef NOKILL
            if (kill_e === 1'b1) check_kill(c % 2, c);
            if (kill_o === 1'b1) check_kill(1 - c % 2, c);
`endif
            c = c + 1;
            if (c > 400 * `N + 1000) begin $display("TIMEOUT"); outs = `N; end
        end
        $display("RESULT vectors %0d mismatches %0d kills %0d bad_kills %0d survivors %0d accepts dut %0d ref %0d cycles %0d",
                 `N, errs + kbad, kills, kbad, outs, accd, accr, lastev + 1);
        $display("DECISIONS false_reject_out %0d false_accept %0d bad_kills %0d edist_errors %0d", fr, fa, kbad, errs);
        $finish;
    end
endmodule
