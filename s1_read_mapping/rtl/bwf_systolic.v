// Glitch-free systolic (anti-diagonal) banded Wagner-Fischer filter, digital CMOS baseline for S1 (Phase 11 A2b).
// Same function as bwf_filter.v with SEMI = 1, FREESTART = 1 (free start, free end over a reference window of
// L + W bases; result = min over the last row's band; accept = dist <= TH), i.e. the S1 real-read NOR netlist.
//
// Array: K = 2W+1 processing elements (PEs), PE k on band diagonal d = k - W (cell (i, j) with j - i = d).
// Cell (i, j) of a candidate is computed by PE k at cycle base + i + j, from registered values only:
//   diag (i-1, j-1) = own value two cycles ago, up (i-1, j) = PE k+1 one cycle ago, left (i, j-1) = PE k-1 one
//   cycle ago. No combinational path crosses PEs, so there is no ripple.
// Two candidates are interleaved (cells of one candidate occupy alternate cycles at each PE), so every PE does
// useful work every cycle. Each candidate occupies 2N cycles per PE (N = L + W): rows 0..L plus W idle rows;
// throughput is one candidate per N cycles.
// Streams: read entries {last, ismall[2:0], base[1:0]} enter at PE 0 and move to PE k+1 each cycle;
// reference bases enter at PE K-1 and move to PE k-1 each cycle. ismall = min(i, 7) identifies row 0
// (ismall = 0) and the column-0 / out-of-grid cells of the negative diagonals (j = i + d <= 0); last marks row L.
// The last-row minimum is accumulated along a min chain M[0..K-1]; edist/accept/out_valid come from PE K-1.
// Stimulus schedule (rtl/make_systolic_stim.py): candidate n, slot s = n mod 2, m = n div 2,
// base_n = s + 2 N m + W; read entry i (i = 0..N-1) at PE 0 in cycle base_n + 2 i - W;
// reference base ref[j-1] (j = 1..N) at PE K-1 in cycle base_n + 2 j - W.
module bwf_systolic #(
    parameter L = 150, parameter W = 6, parameter B = 4, parameter TH = 6, parameter EARLY = 0
) (
    input  wire         clk,
    input  wire         rst,
    input  wire [5:0]   rd_in,      // {last, ismall[2:0], base[1:0]} for PE 0 this cycle
    input  wire [1:0]   rf_in,      // reference base for PE K-1 this cycle
    output reg          out_valid,
    output reg  [B-1:0] edist,
    output wire         accept,
    output reg          kill_e,     // EARLY: cut of the slot whose cells sit on even diagonals this cycle all > TH
    output reg          kill_o      // EARLY: same for the slot on odd diagonals (both registered, 1-cycle latency)
);
    localparam K = 2 * W + 1;
    localparam [B-1:0] SAT = {B{1'b1}};

    reg  [B-1:0] now_r  [0:K-1];    // value computed last cycle
    reg  [B-1:0] prev_r [0:K-1];    // value computed two cycles ago
    reg  [5:0]   rs     [1:K-1];    // read stream registers (entry for PE k this cycle)
    reg  [1:0]   qs     [0:K-2];    // reference stream registers
    reg  [B-1:0] m_r    [0:K-2];    // last-row min chain

    wire [B-1:0] val [0:K-1];
    wire [B-1:0] mnew [0:K-1];
    wire         last [0:K-1];

    genvar k;
    generate
        for (k = 0; k < K; k = k + 1) begin : pe
            wire [5:0] re = (k == 0) ? rd_in : rs[(k == 0) ? 1 : k];
            wire [1:0] qb = (k == K - 1) ? rf_in : qs[(k == K - 1) ? 0 : k];
            wire [1:0] rb = re[1:0];
            wire [2:0] ism = re[4:2];
            assign last[k] = re[5];
            wire [B-1:0] diag = prev_r[k];
            wire [B-1:0] up   = (k < K - 1) ? now_r[(k < K - 1) ? k + 1 : k] : SAT;
            wire [B-1:0] left = (k > 0) ? now_r[(k > 0) ? k - 1 : k] : SAT;
            wire mm = (rb != qb);
            wire [B:0]   dsum = {1'b0, diag} + {{B{1'b0}}, mm};
            wire [B-1:0] dval = dsum[B] ? SAT : dsum[B-1:0];
            wire [B-1:0] ul   = (up < left) ? up : left;
            wire [B-1:0] uinc = (ul == SAT) ? SAT : ul + 1'b1;
            wire [B-1:0] cval = (dval < uinc) ? dval : uinc;
            // boundaries (d = k - W): row 0 -> 0 on d >= 0 (free start), SAT on d < 0 (j < 0);
            // on d < 0: j < 0 (i < -d) -> SAT, j == 0 (i == -d) -> i
            if (k >= W) begin : gpos
                assign val[k] = (ism == 3'd0) ? {B{1'b0}} : cval;
            end else begin : gneg
                assign val[k] = (ism < (W - k)) ? SAT : (ism == (W - k)) ? (W - k) : cval;
            end
            if (k == 0) begin : gm0
                assign mnew[k] = val[k];
            end else begin : gm1
                assign mnew[k] = (val[k] < m_r[k - 1]) ? val[k] : m_r[k - 1];
            end
        end
    endgenerate

    // Early rejection (A7, EARLY = 1). Each slot's cells at cycle c lie on one diagonal parity (i + j = c - base) and
    // at c - 1 on the other (i + j = c - base - 1). Every monotone path in the band must cross i + j in {T - 1, T}
    // (steps add 1 or 2 to i + j), and cell values never decrease along a path, so if all K cells of that two-cycle cut
    // exceed TH the final distance does too. The controller accepts the flag only for W + 1 <= T <= 2L - W - 4.
    wire [K-1:0] big_now;
    reg  [K-1:0] big_prev;
    wire [K-1:0] cut_e, cut_o;
    generate
        for (k = 0; k < K; k = k + 1) begin : ebig
            assign big_now[k] = (val[k] > TH);
            if (((k - W) % 2) == 0) begin : gev
                assign cut_e[k] = big_now[k]; assign cut_o[k] = big_prev[k];
            end else begin : god
                assign cut_e[k] = big_prev[k]; assign cut_o[k] = big_now[k];
            end
        end
    endgenerate
    always @(posedge clk) begin
        if (rst || !EARLY) begin big_prev <= {K{1'b0}}; kill_e <= 1'b0; kill_o <= 1'b0; end
        else begin big_prev <= big_now; kill_e <= &cut_e; kill_o <= &cut_o; end
    end

    integer t;
    always @(posedge clk) begin
        if (rst) begin
            for (t = 0; t < K; t = t + 1) begin now_r[t] <= SAT; prev_r[t] <= SAT; end
            for (t = 1; t < K; t = t + 1) rs[t] <= 6'd0;
            for (t = 0; t < K - 1; t = t + 1) begin qs[t] <= 2'd0; m_r[t] <= SAT; end
            out_valid <= 1'b0; edist <= SAT;
        end else begin
            for (t = 0; t < K; t = t + 1) begin
                prev_r[t] <= now_r[t];
                now_r[t] <= val[t];
            end
            rs[1] <= rd_in;
            for (t = 2; t < K; t = t + 1) rs[t] <= rs[t - 1];
            qs[K - 2] <= rf_in;
            for (t = 0; t < K - 2; t = t + 1) qs[t] <= qs[t + 1];
            for (t = 0; t < K - 1; t = t + 1) if (last[t]) m_r[t] <= mnew[t];
            out_valid <= last[K - 1];
            if (last[K - 1]) edist <= mnew[K - 1];
        end
    end
    assign accept = (edist <= TH);
endmodule
