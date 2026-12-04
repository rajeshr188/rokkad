#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C

usage=$(df -P / | awk 'NR == 2 {sub(/%$/, "", $5); print $5}')
[[ $usage =~ ^[0-9]+$ ]] || { echo "Could not read root disk usage" >&2; exit 1; }
df -hP /
for directory in /var/lib/docker /var/lib/containerd /var/log/journal /home/rokkad/deploy; do
    if [[ -d $directory ]]; then
        timeout 30s du -shx -- "$directory" || echo "Inventory incomplete for $directory" >&2
    fi
done
timeout 20s docker system df || echo "Docker inventory unavailable" >&2
if (( usage >= 80 )); then
    echo "WARNING: root filesystem is ${usage}% full" >&2
    exit 1
fi
