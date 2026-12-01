#!/bin/bash
# Sequential queue for the PQ Gasper batch publishing + disciplined IWANT study (Nov 24): a copy of
# runs/specs1024-queue.sh for runs/queue-batchiwant.txt. Lines "NAME HOSTS SLOTS THREADS extra-flags..." (re-read before
# each run; '#' lines skipped; names whose run dir exists skipped). Waits while runs/STOP-night exists (set by
# stop-run.sh, the watchdog and runs/pq1600-guard.py). Each run: run_pq1600.sh (the Q2048x20-m1600-s1 stack) with
# --binary bin/cf3/wbsim before the line's flags, then .amp-out/pq1600.py (plain, SPLIT=access, SPLITCPU=1), specs.py,
# pqdiag.py, late.py, specs1024-slotcounts.py and batchiwant.py into .amp-out/*-NAME.txt, then the 'post NAME done' line
# that stop-run.sh waits for. After a watchdog memory stop ("STOPPED NAME (mem)" in runs/realistic.log) the partial
# output is analysed as usual, the line is commented out so it does not rerun, and the queue resumes unless the
# half-budget guard holds it (runs/HALF-pq1600). Stops for another user (otheruser) keep the line, so the run starts
# again from scratch once the guard lets the queue go on.
# Start: nohup setsid taskset -c 48-95 nice -n 19 bash runs/batchiwant-queue.sh > /dev/null 2>&1 < /dev/null &
cd /home/yann/p2p-ministry-gossip2000
Q=runs/queue-batchiwant.txt
while true; do
  [ -e runs/STOP-night ] && { sleep 30; continue; }
  line=$(while read -r n h s t rest; do [ -z "$n" ] || [ "${n:0:1}" = "#" ] && continue; [ -e runs/$n ] || { echo "$n $h $s $t $rest"; break; }; done < $Q)
  [ -z "$line" ] && { sleep 30; continue; }
  set -- $line; n=$1; h=$2; s=$3; t=$4; shift 4
  touch runs/nofallback-$n
  echo "$(date +%H:%M) start $n $h x $s ($t threads): $*" >> runs/realistic.log
  bash runs/run_pq1600.sh $n $h $s $t --binary /home/yann/p2p-ministry-gossip2000/bin/cf3/wbsim "$@"
  (ulimit -v $((150*1048576))
   POOL=12 python3 -I .amp-out/pq1600.py $n --per-slot > .amp-out/pq1600-$n.txt 2>&1
   SPLIT=access POOL=12 python3 -I .amp-out/pq1600.py $n > .amp-out/pq1600split-access-$n.txt 2>&1
   SPLITCPU=1 POOL=12 python3 -I .amp-out/pq1600.py $n > .amp-out/pq1600cpu-$n.txt 2>&1
   POOL=12 python3 -I .amp-out/specs.py $n > .amp-out/specs-$n.txt 2>&1
   python3 .amp-out/pqdiag.py $n --per-slot > .amp-out/pqdiag-$n.txt 2>&1
   python3 .amp-out/late.py $n > .amp-out/late-$n.txt 2>&1
   SPLIT=access SPLITCPU=1 POOL=12 python3 -I .amp-out/specs1024-slotcounts.py $n > .amp-out/slotcounts-$n.txt 2>&1
   POOL=12 python3 -I .amp-out/batchiwant.py $n > .amp-out/batchiwant-$n.txt 2>&1)
  mem=0; grep -q "STOPPED $n (mem)" runs/realistic.log && mem=1
  echo "$(date +%H:%M) post $n done" >> runs/realistic.log
  if [ $mem = 1 ]; then
    python3 - "$n" "$Q" <<'EOF'
import os, sys, time
n, p = sys.argv[1], sys.argv[2]
lines = open(p).read().splitlines(keepends=True)
out = [f"# {time.strftime('%b %d %H:%M')} stopped (mem), partial output in runs/stopped-{n}-mem: {l}"
       if l.startswith(n + " ") else l for l in lines]
open(p + ".tmp", "w").writelines(out)
os.replace(p + ".tmp", p)
EOF
    for i in $(seq 240); do [ -e runs/$n ] || break; sleep 15; done
    [ -e runs/HALF-pq1600 ] || rm -f runs/STOP-night
    echo "$(date +%H:%M:%S) MEMRESUME $n stopped for memory: queue line commented out; queue $([ -e runs/STOP-night ] && echo 'still paused (guard)' || echo resumed)" >> runs/realistic.log
  fi
done
