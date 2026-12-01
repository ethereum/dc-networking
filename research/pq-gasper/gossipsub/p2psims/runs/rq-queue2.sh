#!/bin/bash
# Sequential queue for the PQ Gasper research-questions study (Nov 26, coordinator T-01a20ea8): runs/rq-queue.sh (a copy of
# runs/batchiwant-queue.sh for runs/queue-rq.txt; each line gives its own --binary, run_pq1600.sh default: bin/cf2) plus a
# half-budget mode (Nov 26 19:1x). While runs/STOP-night exists the queue waits, except when the half-budget guard holds
# it (runs/HALF-pq1600, another user active): then it runs the first active line with at most 512 hosts, which fits the
# half budget (512 x 20 runs peak near 40-60 GiB; the half budget is 117 GiB), on CPUs 72-95: the queue sets its own
# affinity, which gen_config and the analyses inherit, and pins shadow and wbsim every 5 s for the first 3 minutes
# (run_lever.sh starts Shadow on 48-95; the guard re-pins every 60 s and moves them back to 48-95 when it goes quiet).
# Without runs/STOP-night: the first active line in file order, as before.
# Lines "NAME HOSTS SLOTS THREADS extra-flags..." (re-read before
# each run; '#' lines skipped; names whose run dir exists skipped). Waits while runs/STOP-night exists (set by
# stop-run.sh, the watchdog and runs/pq1600-guard.py). Each run: run_pq1600.sh (the Q2048x20-m1600-s1 stack) with
# the line flags, then .amp-out/pq1600.py (plain, VCLASS=1, SPLIT=access, SPLITCPU=1), specs.py, pqdiag.py, late.py,
# batchiwant.py, rq4.py and rq2.py into .amp-out/*-NAME.txt, then the "post NAME done" line
# that stop-run.sh waits for. After a watchdog memory stop ("STOPPED NAME (mem)" in runs/realistic.log) the partial
# output is analysed as usual, the line is commented out so it does not rerun, and the queue resumes unless the
# half-budget guard holds it (runs/HALF-pq1600). Stops for another user (otheruser) keep the line, so the run starts
# again from scratch once the guard lets the queue go on.
# Start: nohup setsid taskset -c 48-95 nice -n 19 bash runs/rq-queue2.sh > /dev/null 2>&1 < /dev/null &
cd /home/yann/p2p-ministry-gossip2000
Q=runs/queue-rq.txt
while true; do
  half=0
  if [ -e runs/STOP-night ]; then
    [ -e runs/HALF-pq1600 ] || { sleep 30; continue; }
    half=1
  fi
  line=$(while read -r n h s t rest; do [ -z "$n" ] || [ "${n:0:1}" = "#" ] && continue; [ -e runs/$n ] && continue
         [ $half = 1 ] && [ "$h" -gt 512 ] && continue; echo "$n $h $s $t $rest"; break; done < $Q)
  [ -z "$line" ] && { sleep 30; continue; }
  set -- $line; n=$1; h=$2; s=$3; t=$4; shift 4
  cpus=48-95; [ $half = 1 ] && cpus=72-95
  taskset -p -c $cpus $$ > /dev/null
  touch runs/nofallback-$n
  echo "$(date +%H:%M) start $n $h x $s ($t threads)$([ $half = 1 ] && echo ', half budget, CPUs 72-95'): $*" >> runs/realistic.log
  if [ $half = 1 ]; then
    (for i in $(seq 36); do
       [ -e runs/HALF-pq1600 ] || break
       for p in $(pgrep -u $(id -u) -x 'shadow|wbsim'); do taskset -a -p -c 72-95 $p > /dev/null 2>&1; done
       sleep 5
     done) &
  fi
  bash runs/run_pq1600.sh $n $h $s $t "$@"
  (ulimit -v $((150*1048576))
   POOL=12 python3 -I .amp-out/pq1600.py $n --per-slot > .amp-out/pq1600-$n.txt 2>&1
   VCLASS=1 POOL=12 python3 -I .amp-out/pq1600.py $n --per-slot > .amp-out/pq1600vclass-$n.txt 2>&1
   SPLIT=access POOL=12 python3 -I .amp-out/pq1600.py $n > .amp-out/pq1600split-access-$n.txt 2>&1
   SPLITCPU=1 POOL=12 python3 -I .amp-out/pq1600.py $n > .amp-out/pq1600cpu-$n.txt 2>&1
   POOL=12 python3 -I .amp-out/specs.py $n > .amp-out/specs-$n.txt 2>&1
   python3 .amp-out/pqdiag.py $n --per-slot > .amp-out/pqdiag-$n.txt 2>&1
   python3 .amp-out/late.py $n > .amp-out/late-$n.txt 2>&1
   POOL=12 python3 -I .amp-out/batchiwant.py $n > .amp-out/batchiwant-$n.txt 2>&1
   POOL=12 python3 -I .amp-out/rq4.py $n > .amp-out/rq4-$n.txt 2>&1
   POOL=12 python3 -I .amp-out/rq2.py $n > .amp-out/rq2-$n.txt 2>&1)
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
