#!/bin/bash
set -eu -o pipefail
case "$2" in release|diagnose) ;; *) exit 2 ;; esac
mkdir -p build/logs
stamp=$(date +%Y%m%d-%H%M%S)
log="build/logs/build-$stamp-$$.log"
(set -C; : > "$log")
printf 'Build log: %s\n' "$log"
set +e
{ time "$1" --no-print-directory "$2" NKS_LOG_CHILD=1; } 2>&1 | tee -a "$log"
