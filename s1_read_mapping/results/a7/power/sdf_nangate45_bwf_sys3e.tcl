read_liberty /opt/orfs22/flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib
read_verilog /opt/orfs22/flow/results/nangate45/bwf_sys3e/base/6_final.v
link_design bwf_sys3e
read_sdc /opt/orfs22/flow/results/nangate45/bwf_sys3e/base/6_final.sdc
read_spef /opt/orfs22/flow/results/nangate45/bwf_sys3e/base/6_final.spef
set_propagated_clock [all_clocks]
write_sdf -divider . -digits 4 results/a7/power/nangate45_bwf_sys3e_raw.sdf
report_checks -path_delay max -format end -group_path_count 1
