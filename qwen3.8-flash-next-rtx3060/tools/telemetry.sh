#!/usr/bin/env bash
# Log CPU and GPU telemetry every 2 s to the CSV given as $1 until killed.
# CPU busy % comes from /proc/stat deltas (locale-independent), clock = mean of all cores.
out=${1:?usage: telemetry.sh <out.csv>}
echo "time_s,cpu_tctl_c,cpu_busy_pct,cpu_mhz_avg,cpu_mhz_max,gpu_temp_c,gpu_power_w,gpu_fan_pct,gpu_util_pct" > "$out"
read -r _ a b c d e f g h _ < /proc/stat; prev_idle=$((d+e)); prev_tot=$((a+b+c+d+e+f+g+h)); t0=$(date +%s)
while sleep 2; do
  read -r _ a b c d e f g h _ < /proc/stat; idle=$((d+e)); tot=$((a+b+c+d+e+f+g+h))
  busy=$(( 100 * ( (tot-prev_tot) - (idle-prev_idle) ) / (tot-prev_tot) )); prev_idle=$idle; prev_tot=$tot
  tctl=$(LC_ALL=C sensors k10temp-pci-00c3 2>/dev/null | awk '/Tctl/{gsub(/[+°C]/,"",$2); print $2}')
  mhz=$(LC_ALL=C awk '/^cpu MHz/{s+=$4; n++; if($4>m)m=$4} END{printf "%.0f,%.0f", s/n, m}' /proc/cpuinfo)
  gpu=$(nvidia-smi --query-gpu=temperature.gpu,power.draw,fan.speed,utilization.gpu --format=csv,noheader,nounits | tr -d ' ')
  echo "$(( $(date +%s) - t0 )),$tctl,$busy,$mhz,$gpu" >> "$out"
done
