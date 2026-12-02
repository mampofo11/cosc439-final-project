# COSC 439 Final Project — FCFS vs Round Robin Simulator

**Authors:** Marvin Ampofo & Peace Enweriku

## Quick start

```
python run_all.py
```

On systems where Python 3 is invoked as `python3`, use `python3 run_all.py`.

That single command:
1. Generates `workloads/w5_random.txt` (reproducible, seed = 42)
2. Runs every `.txt` file in `workloads/` with FCFS and RR q = 1, 2, 4, 8
3. Verifies every trace with the invariant checker
4. Saves formatted traces to `traces/`
5. Writes a summary CSV to `results/`

## Folder layout

```
workloads/   Input workload files (name arrival burst, one process per line)
sim/         scheduler.py — read_workload, fcfs, round_robin, compute_metrics, format_trace
checks/      check_trace.py — invariant checker (5 rules, prints PASS or FAIL)
traces/      One .txt trace file per workload × policy (created at runtime)
results/     One .csv summary per workload (created at runtime)
notes/       Hand-traced FCFS and RR q=2 examples with metrics
run_all.py   Entry point — runs everything with one command
```

## Workloads

| File | Description |
|------|-------------|
| test0.txt | 3-process reference case (used for hand-trace validation) |
| w1_short.txt | 4 processes, all arrive at t=0, short bursts |
| w2_mixed.txt | 4 processes, t=0, mixed burst lengths (convoy effect visible) |
| w3_staggered.txt | 4 processes, staggered arrivals |
| w4_convoy.txt | 4 processes — one long job blocks short ones (classic convoy) |
| w5_random.txt | 20 processes, randomly generated (seed 42, reproducible) |

## Scheduling rules

- **FCFS**: non-preemptive, arrival order (ties by name), clock jumps on idle CPU.
- **RR**: FIFO queue, quantum q. At slice end, newly arrived processes (including boundary arrivals at exactly the slice end time) enter the queue *before* the preempted process.
- **RR traces**: show each quantum slice separately, including consecutive slices by the same process.

## Output format

```
Workload: test0  Policy: RR q=2
start @0 | A+2 @2 | B+2 @4 | C+1 @5 | A+2 @7 | B+1 @8 | A+1 @9 | end @9
Name   Arrival  Burst  C     T     W     R
A      0        5      9     9     4     0
B      1        3      8     7     4     1
C      2        1      5     3     2     2
Average: W=3.333  T=6.333  R=1.000
Context switches: 5
Checker: PASS
```

## Context switch definition

A context switch is counted each time the CPU moves to a **different** process. The first dispatch at time 0 does not count. A process that continues running after its own quantum (because nobody else is waiting) also does not count — only transitions between two distinct process names are counted.

## Requirements

Python 3.8+. No external libraries — standard library only.
