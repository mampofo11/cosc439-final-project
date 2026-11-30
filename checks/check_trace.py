import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sim.scheduler import read_workload


def check_trace(processes, segments, q=None):
    """
    Verify a schedule trace against 5 invariants.
    Returns (True, "PASS") or (False, "FAIL: <reason>").
    q is required for RR checks (rule e); pass None for FCFS.
    """
    # a. Total CPU time must equal sum of all bursts
    total_burst = sum(p["burst"] for p in processes)
    total_run = sum(end - start for _, start, end in segments)
    if total_run != total_burst:
        return False, f"FAIL: total CPU time {total_run} != total burst {total_burst}"

    # b. No two segments may overlap in time
    sorted_segs = sorted(segments, key=lambda s: s[1])
    for i in range(1, len(sorted_segs)):
        _, _, prev_end = sorted_segs[i - 1]
        _, curr_start, _ = sorted_segs[i]
        if curr_start < prev_end:
            return False, f"FAIL: overlap — segment ending @{prev_end} overlaps one starting @{curr_start}"

    # c. No process may run before its arrival time
    arrivals = {p["name"]: p["arrival"] for p in processes}
    for name, start, end in segments:
        if start < arrivals[name]:
            return False, f"FAIL: {name} ran @{start} before arrival @{arrivals[name]}"

    # d. Each process must receive exactly its burst (no more, no less)
    runs = {}
    for name, start, end in segments:
        runs[name] = runs.get(name, 0) + (end - start)
    for p in processes:
        got = runs.get(p["name"], 0)
        if got != p["burst"]:
            return False, f"FAIL: {p['name']} ran for {got} but burst is {p['burst']}"

    # e. For RR, no individual (unmerged) slice may exceed q
    if q is not None:
        for name, start, end in segments:
            if (end - start) > q:
                return False, f"FAIL: {name} slice of {end - start} > q={q} at @{start}–@{end}"

    return True, "PASS"


if __name__ == "__main__":
    # CLI usage: python3 checks/check_trace.py <workload.txt> <trace.txt> [q]
    if len(sys.argv) < 3:
        print("Usage: check_trace.py <workload.txt> <trace_segments.txt> [q]")
        sys.exit(1)

    processes = read_workload(sys.argv[1])
    q = int(sys.argv[3]) if len(sys.argv) > 3 else None

    # Trace file format: one segment per line — name start end
    segments = []
    with open(sys.argv[2]) as f:
        for line in f:
            parts = line.strip().split()
            if len(parts) == 3:
                try:
                    segments.append((parts[0], int(parts[1]), int(parts[2])))
                except ValueError:
                    pass  # skip header/non-segment lines

    ok, msg = check_trace(processes, segments, q)
    print(msg)
    sys.exit(0 if ok else 1)
