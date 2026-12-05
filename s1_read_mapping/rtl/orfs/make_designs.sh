#!/bin/bash
# Writes ORFS (905c1bc, Mar 2022) design configs for the bwf filter tops. Usage: make_designs.sh FLOW_DIR RTL_DIR
FLOW=$1; RTL=$2
mkdir -p $FLOW/designs/src/bwf && cp $RTL/bwf_filter.v $RTL/bwf_systolic.v $RTL/bwf_tops.v $FLOW/designs/src/bwf/
# name platform period(ns for nangate45, ps for asap7) utilisation
for spec in "bwf_u1 nangate45 7.5 40" "bwf_u10 nangate45 16.0 40" "bwf_u1 asap7 5000 40" "bwf_u10 asap7 9500 40" "bwf_sys nangate45 1.1 40" "bwf_sys asap7 750 40" "bwf_sys3 nangate45 1.1 40" "bwf_u1e nangate45 7.5 40" "bwf_u10e nangate45 16.0 40" "bwf_u1e asap7 5000 40" "bwf_u10e asap7 9500 40" "bwf_sys3e nangate45 1.1 40"; do
  set -- $spec; D=$FLOW/designs/$2/$1; mkdir -p $D
  cat > $D/config.mk <<CFG
export DESIGN_NAME = $1
export DESIGN_NICKNAME = $1
export PLATFORM = $2
export VERILOG_FILES = ./designs/src/bwf/bwf_filter.v ./designs/src/bwf/bwf_systolic.v ./designs/src/bwf/bwf_tops.v
export SDC_FILE = ./designs/$2/$1/constraint.sdc
export CORE_UTILIZATION = $4
export CORE_ASPECT_RATIO = 1
export CORE_MARGIN = 2
export PLACE_DENSITY_LB_ADDON = 0.20
export ABC_AREA = 1
CFG
  if [ "$1" = "bwf_sys" ] && [ "$2" = "asap7" ]; then echo "export HOLD_SLACK_MARGIN = 30" >> $D/config.mk; fi   # 2022 flow left an 8 ps hold race
  cat > $D/constraint.sdc <<SDC
current_design $1
set clk_period $3
create_clock -name core_clock -period \$clk_period [get_ports clk]
set non_clock_inputs [lsearch -inline -all -not -exact [all_inputs] [get_ports clk]]
set_input_delay  [expr \$clk_period * 0.05] -clock core_clock \$non_clock_inputs
set_output_delay [expr \$clk_period * 0.05] -clock core_clock [all_outputs]
SDC
done
