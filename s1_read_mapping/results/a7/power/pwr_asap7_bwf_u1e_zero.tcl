read_liberty /opt/orfs22/flow/objects/asap7/bwf_u1e/base/lib/asap7sc7p5t_AO_RVT_FF_nldm_201020.lib
read_liberty /opt/orfs22/flow/objects/asap7/bwf_u1e/base/lib/asap7sc7p5t_INVBUF_RVT_FF_nldm_201020.lib
read_liberty /opt/orfs22/flow/objects/asap7/bwf_u1e/base/lib/asap7sc7p5t_OA_RVT_FF_nldm_201020.lib
read_liberty /opt/orfs22/flow/objects/asap7/bwf_u1e/base/lib/asap7sc7p5t_SEQ_RVT_FF_nldm_201020.lib
read_liberty /opt/orfs22/flow/objects/asap7/bwf_u1e/base/lib/asap7sc7p5t_SIMPLE_RVT_FF_nldm_201020.lib
read_verilog /opt/orfs22/flow/results/asap7/bwf_u1e/base/6_final.v
link_design bwf_u1e
read_sdc /opt/orfs22/flow/results/asap7/bwf_u1e/base/6_final.sdc
read_spef /opt/orfs22/flow/results/asap7/bwf_u1e/base/6_final.spef
set_propagated_clock [all_clocks]
read_vcd -scope tb/dut results/a7/power/asap7_bwf_u1e_zero.vcd
report_power -digits 6
