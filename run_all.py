import os
import csv
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
from sim.scheduler import (
    read_workload, fcfs, round_robin,
    compute_metrics, format_trace, context_switches,
)
from checks.check_trace import check_trace

WORKLOADS_DIR = "workloads"
TRACES_DIR    = "traces"
RESULTS_DIR   = "results"
QUANTUMS      = [1, 2, 4, 8]


def policy_header(workload_name, policy_label):
    if policy_label == "FCFS":
        return f"Workload: {workload_name}  Policy: FCFS"
    q = policy_label.split("q")[1]
    return f"Workload: {workload_name}  Policy: RR q={q}"


def run_policy(workload_name, processes, segments, policy_label, q=None):
    """Print results, run checker, save trace file. Returns a CSV row dict."""
    metrics  = compute_metrics(processes, segments)
    n        = len(metrics)
    avg_W    = sum(m["W"] for m in metrics) / n
    avg_T    = sum(m["T"] for m in metrics) / n
    avg_R    = sum(m["R"] for m in metrics) / n
    switches = context_switches(segments)
    header   = policy_header(workload_name, policy_label)

    # --- console output ---
    print(header)
    print(format_trace(segments))
    print(f"{'Name':<6} {'Arrival':<8} {'Burst':<6} {'C':<5} {'T':<5} {'W':<5} {'R':<5}")
    for m in sorted(metrics, key=lambda x: x["name"]):
        print(f"{m['name']:<6} {m['arrival']:<8} {m['burst']:<6} "
              f"{m['C']:<5} {m['T']:<5} {m['W']:<5} {m['R']:<5}")
    print(f"Average: W={avg_W:.3f}  T={avg_T:.3f}  R={avg_R:.3f}")
    print(f"Context switches: {switches}")

    ok, msg = check_trace(processes, segments, q)
    print(f"Checker: {msg}")
    if not ok:
        raise RuntimeError(f"{header}: {msg}")
    print()

    # --- save trace ---
    os.makedirs(TRACES_DIR, exist_ok=True)
    trace_path = os.path.join(TRACES_DIR, f"{workload_name}_{policy_label}.txt")
    with open(trace_path, "w") as f:
        f.write(header + "\n")
        f.write(format_trace(segments) + "\n")
        # raw segments (name start end) so check_trace.py can re-read them
        for name, start, end in segments:
            f.write(f"{name} {start} {end}\n")
        f.write(f"Average: W={avg_W:.3f}  T={avg_T:.3f}  R={avg_R:.3f}\n")
        f.write(f"Context switches: {switches}\n")

    return {
        "Policy":            header.split("Policy: ")[1],
        "Avg W":             f"{avg_W:.3f}",
        "Avg T":             f"{avg_T:.3f}",
        "Avg R":             f"{avg_R:.3f}",
        "Context switches":  switches,
    }


def run_workload(workload_path):
    workload_name = os.path.splitext(os.path.basename(workload_path))[0]
    processes     = read_workload(workload_path)
    csv_rows      = []

    # FCFS
    segs = fcfs(processes)
    csv_rows.append(run_policy(workload_name, processes, segs, "FCFS"))

    # Round Robin q = 1, 2, 4, 8
    for q in QUANTUMS:
        segs = round_robin(processes, q)
        csv_rows.append(run_policy(workload_name, processes, segs, f"RR_q{q}", q=q))

    # Save CSV
    os.makedirs(RESULTS_DIR, exist_ok=True)
    csv_path = os.path.join(RESULTS_DIR, f"{workload_name}.csv")
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["Policy", "Avg W", "Avg T", "Avg R", "Context switches"]
        )
        writer.writeheader()
        writer.writerows(csv_rows)
    print(f"Saved {csv_path}\n{'─' * 60}\n")


if __name__ == "__main__":
    # Generate w5_random.txt from the generator script
    w5_script = os.path.join(WORKLOADS_DIR, "w5_random.py")
    if os.path.exists(w5_script):
        subprocess.run([sys.executable, w5_script], check=True)
        print()

    # Run every .txt workload in sorted order
    workload_files = sorted(
        os.path.join(WORKLOADS_DIR, f)
        for f in os.listdir(WORKLOADS_DIR)
        if f.endswith(".txt")
    )

    for wf in workload_files:
        run_workload(wf)

    print("All workloads complete.")
