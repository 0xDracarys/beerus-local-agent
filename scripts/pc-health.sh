#!/bin/bash
LOG="$HOME/hunt-labs/health.log"
mkdir -p "$HOME/hunt-labs"
ts=$(date '+%F %T')
ram=$(free -m | awk '/Mem:/{printf "%d/%dMB %d%%",$3,$2,$3*100/$2}')
swap=$(free -m | awk '/Swap:/{printf "%d/%dMB",$3,$2}')
cpu=$(awk '/^cpu /{t=0;for(i=2;i<=NF;i++)t+=$i;printf "%d%%",($2+$4)*100/t}' /proc/stat)
load=$(cut -d' ' -f1-3 /proc/loadavg)
gpu=$(nvidia-smi --query-gpu=memory.used,memory.total,utilization.gpu,temperature.gpu,power.draw --format=csv,noheader 2>/dev/null || echo none)
disk=$(df -h / | awk 'NR==2{printf "%s/%s %s",$3,$2,$5}')
echo "$ts RAM $ram swap $swap CPU $cpu load $load GPU $gpu disk $disk" >> "$LOG"
tail -n 2000 "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"
