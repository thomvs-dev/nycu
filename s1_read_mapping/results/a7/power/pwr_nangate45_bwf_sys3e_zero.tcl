read_liberty /opt/orfs22/flow/platforms/nangate45/lib/NangateOpenCellLibrary_typical.lib
read_verilog /opt/orfs22/flow/results/nangate45/bwf_sys3e/base/6_final.v
link_design bwf_sys3e
read_sdc /opt/orfs22/flow/results/nangate45/bwf_sys3e/base/6_final.sdc
read_spef /opt/orfs22/flow/results/nangate45/bwf_sys3e/base/6_final.spef
set_propagated_clock [all_clocks]
read_vcd -scope tb/dut results/a7/power/nangate45_bwf_sys3e_zero.vcd
report_power -digits 6
