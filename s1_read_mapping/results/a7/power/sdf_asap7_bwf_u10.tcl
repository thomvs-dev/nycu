read_liberty /opt/orfs22/flow/objects/asap7/bwf_u10/base/lib/asap7sc7p5t_AO_RVT_FF_nldm_201020.lib
read_liberty /opt/orfs22/flow/objects/asap7/bwf_u10/base/lib/asap7sc7p5t_INVBUF_RVT_FF_nldm_201020.lib
read_liberty /opt/orfs22/flow/objects/asap7/bwf_u10/base/lib/asap7sc7p5t_OA_RVT_FF_nldm_201020.lib
read_liberty /opt/orfs22/flow/objects/asap7/bwf_u10/base/lib/asap7sc7p5t_SEQ_RVT_FF_nldm_201020.lib
read_liberty /opt/orfs22/flow/objects/asap7/bwf_u10/base/lib/asap7sc7p5t_SIMPLE_RVT_FF_nldm_201020.lib
read_verilog /opt/orfs22/flow/results/asap7/bwf_u10/base/6_final.v
link_design bwf_u10
read_sdc /opt/orfs22/flow/results/asap7/bwf_u10/base/6_final.sdc
read_spef /opt/orfs22/flow/results/asap7/bwf_u10/base/6_final.spef
set_propagated_clock [all_clocks]
write_sdf -divider . -digits 4 results/a7/power/asap7_bwf_u10_raw.sdf
report_checks -path_delay max -format end -group_path_count 1
