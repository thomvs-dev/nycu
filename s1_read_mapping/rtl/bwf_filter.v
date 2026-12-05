// Banded Wagner-Fischer edit-distance filter, digital CMOS baseline for S1 (Phase 11 A2).
// Same function as the S1 NOR netlist (src/netlist.py, cell "minfirst"):
//   D(i,j) = min( sat(D(i-1,j-1) + mm(i,j)), sat_inc(min(D(i-1,j), D(i,j-1))) ),  |i-j| <= W,
//   B-bit saturating at 2^B-1, out-of-band and out-of-grid values = SAT,
//   column 0: D(i,0) = i (i <= W); row 0: D(0,j) = FREESTART ? 0 : j (j <= W).
//   SEMI = 0: global, reference window L, result D(L,L).
//   SEMI = 1: free end, reference window L+W, result = min over the last row's band.
//   accept = (edist <= TH).
// Architecture: row-serial band array. U rows of 2W+1 cells are evaluated per clock (U = 1: one
// row per clock, 150 cycles per candidate). Read and reference bases are streamed in, U of each per
// clock. Band position k = 0..2W of row i holds column j = i - W + k.
//
// Protocol: assert start for one cycle with ref_init = ref[0..W] (W+1 bases, base 0 in bits [1:0]);
// then for c = 0 .. L/U-1, present rd_bases = read[cU .. cU+U-1] and rf_bases = ref[cU+W+1 .. cU+W+U]
// (base u in bits [2u+1:2u]; positions past the window are don't-care). eedist/accept are valid when
// done = 1 (one cycle after the last row, or after the row that triggers early rejection when EARLY = 1) and stay valid until the next start. The final-min chain is
// operand-isolated (inputs forced to 0 while busy) so it does not toggle on every row.
module bwf_filter #(
    parameter L = 150, parameter W = 6, parameter B = 4, parameter TH = 6,
    parameter SEMI = 1, parameter FREESTART = 1, parameter U = 1,
    parameter EARLY = 0                        // 1: stop when every band cell of the newest row exceeds TH (A7)
) (
    input  wire              clk,
    input  wire              rst,
    input  wire              start,
    input  wire [2*(W+1)-1:0] ref_init,
    input  wire [2*U-1:0]    rd_bases,
    input  wire [2*U-1:0]    rf_bases,
    output reg               done,
    output wire [B-1:0]      edist,
    output wire              accept
);
    localparam K = 2 * W + 1;
    localparam LR = SEMI ? L + W : L;
    localparam [B-1:0] SAT = {B{1'b1}};
    localparam IW = 9;                         // row counter width (L <= 255)

    reg  [B-1:0] prev [0:K-1];                 // band of row i-1
    reg  [1:0]   rwin [0:K-1];                 // rwin[k] = ref[i-1-W+k] = ref[j-1] for row i
    reg  [IW-1:0] row;                         // index of the next row to compute (1..L)
    reg          busy;

    // ---- U unrolled rows of combinational cells
    wire [B-1:0] band [0:U][0:K-1];            // band[0] = prev, band[u+1] = row row+u
    wire [1:0]   win  [0:U][0:K-1];            // reference window seen by row row+u
    genvar u, k;
    generate
        for (k = 0; k < K; k = k + 1) begin : g0
            assign band[0][k] = prev[k];
            assign win[0][k]  = rwin[k];
        end
        for (u = 0; u < U; u = u + 1) begin : grow
            wire [IW-1:0] i = row + u;
            wire [1:0] rd = rd_bases[2*u+1:2*u];
            for (k = 0; k < K; k = k + 1) begin : gcell
                // column of this cell: j = i - W + k (signed compare via offsets)
                wire j_neg  = (i + k) <  W;                  // j < 0
                wire j_zero = (i + k) == W;                  // j == 0
                wire j_big  = (i + k) >  (LR + W);           // j > LR
                wire [B-1:0] diag = band[u][k];
                wire [B-1:0] up   = (k < K - 1) ? band[u][(k < K - 1) ? k + 1 : k] : SAT;
                wire [B-1:0] left;
                if (k == 0) begin : gl0
                    assign left = SAT;
                end else begin : gl1
                    assign left = band[u + 1][k - 1];
                end
                wire mm = (rd != win[u][k]);
                wire [B:0]   dsum = {1'b0, diag} + {{B{1'b0}}, mm};
                wire [B-1:0] dval = dsum[B] ? SAT : dsum[B-1:0];
                wire [B-1:0] ul   = (up < left) ? up : left;
                wire [B-1:0] uinc = (ul == SAT) ? SAT : ul + 1'b1;
                wire [B-1:0] cval = (dval < uinc) ? dval : uinc;
                assign band[u + 1][k] = j_neg ? SAT : j_zero ? i[B-1:0] : j_big ? SAT : cval;
            end
            // window for the next row: shift left by one, new base at the top
            for (k = 0; k < K - 1; k = k + 1) begin : gw
                assign win[u + 1][k] = win[u][k + 1];
            end
            assign win[u + 1][K - 1] = rf_bases[2*u+1:2*u];
        end
    endgenerate

    // ---- early rejection (A7): distances only grow along any path, so if every in-band cell of the newest
    // row exceeds TH the final result exceeds TH. Then edist is a lower bound (> TH) and accept = 0.
    // A cell > TH is a constant compare (for B = 4, TH = 6: d[3] | (d[2] & d[1] & d[0])), so this costs K
    // small gates and one AND tree, not a min tree.
    wire [K-1:0] big;
    generate
        for (k = 0; k < K; k = k + 1) begin : gbig
            assign big[k] = (band[U][k] > TH);
        end
    endgenerate
    wire allbig = &big;

    // ---- state update
    integer t;
    always @(posedge clk) begin
        if (rst) begin
            busy <= 1'b0; done <= 1'b0; row <= 0;
        end else if (start) begin
            busy <= 1'b1; done <= 1'b0; row <= 1;
            for (t = 0; t < K; t = t + 1) begin
                // row 0: j = t - W
                if (t < W) prev[t] <= SAT;
                else prev[t] <= FREESTART ? {B{1'b0}} : (t - W);
                // rwin[t] = ref[t - W] for row 1 (ref[j-1] with j = 1 - W + t)
                if (t < W) rwin[t] <= 2'b00;
                else rwin[t] <= ref_init[2*(t-W) +: 2];
            end
        end else if (busy) begin
            for (t = 0; t < K; t = t + 1) begin
                prev[t] <= band[U][t];
                rwin[t] <= win[U][t];
            end
            row <= row + U;
            if (row + U > L || (EARLY && allbig)) begin busy <= 1'b0; done <= 1'b1; end
        end
    end

    // ---- result: D(L,L) (global) or min over the last row's band (free end)
    wire [B-1:0] iso [0:K-1];
    wire [B-1:0] mins [0:K-1];
    generate
        for (k = 0; k < K; k = k + 1) begin : giso
            assign iso[k] = prev[k] & {B{done}};
        end
        assign mins[0] = iso[0];
        for (k = 1; k < K; k = k + 1) begin : gmin
            assign mins[k] = (iso[k] < mins[k - 1]) ? iso[k] : mins[k - 1];
        end
    endgenerate
    assign edist = SEMI ? mins[K - 1] : iso[W];
    assign accept = (edist <= TH);
endmodule
