import sys


def read_workload(path):
    processes = []

    with open(path, "r") as file:
        for line in file:
            line = line.strip()
            if not line or line.startswith("#"):
                continue

            parts = line.split()
            if len(parts) != 3:
                raise ValueError("Workload line must contain: name arrival burst")

            name = parts[0]
            arrival = int(parts[1])
            burst = int(parts[2])
            if arrival < 0 or burst < 1:
                raise ValueError("Arrival must be nonnegative and burst must be positive")

            processes.append({
                "name": name,
                "arrival": arrival,
                "burst": burst,
                "remaining": burst,
                "first_start": None,
                "completion": None,
            })

    if len({p["name"] for p in processes}) != len(processes):
        raise ValueError("Process names must be unique")

    return processes


def copy_processes(processes):
    return [
        {
            "name": p["name"],
            "arrival": p["arrival"],
            "burst": p["burst"],
            "remaining": p["burst"],
            "first_start": None,
            "completion": None,
        }
        for p in processes
    ]


def format_trace(trace, start_time):
    parts = [f"start @{start_time}"]
    for name, duration, end_time in trace:
        parts.append(f"{name} +{duration} @{end_time}")
    end_time = trace[-1][2] if trace else start_time
    parts.append(f"end @{end_time}")
    return " | ".join(parts)


def fcfs(processes):
    processes = copy_processes(processes)
    processes.sort(key=lambda p: (p["arrival"], p["name"]))

    time = 0
    trace = []
    for process in processes:
        time = max(time, process["arrival"])
        if process["first_start"] is None:
            process["first_start"] = time

        start = time
        time += process["burst"]
        process["remaining"] = 0
        process["completion"] = time
        trace.append((process["name"], time - start, time))

    return trace, processes


def round_robin(processes, quantum):
    processes = copy_processes(processes)
    future = sorted(processes, key=lambda p: (p["arrival"], p["name"]))
    ready = []
    trace = []
    time = 0
    future_index = 0

    while ready or future_index < len(future):
        if not ready:
            time = max(time, future[future_index]["arrival"])
            while future_index < len(future) and future[future_index]["arrival"] <= time:
                ready.append(future[future_index])
                future_index += 1

        process = ready.pop(0)
        if process["first_start"] is None:
            process["first_start"] = time

        run = min(quantum, process["remaining"])
        start = time
        time += run
        process["remaining"] -= run
        trace.append((process["name"], run, time))

        arriving = []
        while future_index < len(future) and future[future_index]["arrival"] <= time:
            arriving.append(future[future_index])
            future_index += 1
        arriving.sort(key=lambda p: (p["arrival"], p["name"]))
        ready.extend(arriving)

        if process["remaining"] > 0:
            process["completion"] = None
            ready.append(process)
        else:
            process["completion"] = time

    return trace, processes


def calculate_metrics(processes):
    metrics = []
    for process in processes:
        turnaround = process["completion"] - process["arrival"]
        waiting = turnaround - process["burst"]
        response = process["first_start"] - process["arrival"]
        metrics.append({
            "name": process["name"],
            "completion": process["completion"],
            "turnaround": turnaround,
            "waiting": waiting,
            "response": response,
        })
    return metrics


def context_switches(trace):
    if not trace:
        return 0
    return sum(
        trace[index][0] != trace[index - 1][0]
        for index in range(1, len(trace))
    )


def print_result(label, trace, processes, start_time=0):
    print(label)
    print(format_trace(trace, start_time))

    metrics = calculate_metrics(processes)
    for process in sorted(metrics, key=lambda m: m["name"]):
        print(
            f"{process['name']} C={process['completion']} "
            f"T={process['turnaround']} W={process['waiting']} R={process['response']}"
        )

    count = len(metrics)
    print(
        f"Average: W={sum(m['waiting'] for m in metrics) / count:.3f} "
        f"T={sum(m['turnaround'] for m in metrics) / count:.3f} "
        f"R={sum(m['response'] for m in metrics) / count:.3f}"
    )
    print(f"Context switches: {context_switches(trace)}")


def invariant_check(original, trace):
    total_burst = sum(p["burst"] for p in original)
    segments = [segment for segment in trace]
    total_run = sum(segment[1] for segment in segments)

    if total_run != total_burst:
        raise RuntimeError("Invariant failed: total CPU time does not equal total burst")

    previous_end = None
    for name, duration, end in segments:
        start = end - duration
        if previous_end is not None and start < previous_end:
            raise RuntimeError("Invariant failed: trace has overlapping segments")
        previous_end = end

    arrivals = {p["name"]: p["arrival"] for p in original}
    for name, duration, end in segments:
        start = end - duration
        if start < arrivals[name]:
            raise RuntimeError("Invariant failed: process ran before arrival")

    runs = {}
    for name, duration, end in segments:
        runs[name] = runs.get(name, 0) + duration
    bursts = {p["name"]: p["burst"] for p in original}
    if runs != bursts:
        raise RuntimeError("Invariant failed: process did not receive exactly its burst")


if __name__ == "__main__":
    workload_path = sys.argv[1] if len(sys.argv) > 1 else "workloads/test0.txt"
    original = read_workload(workload_path)

    fcfs_trace, fcfs_processes = fcfs(original)
    invariant_check(original, fcfs_trace)
    print_result("FCFS", fcfs_trace, fcfs_processes)

    for quantum in (1, 2, 4, 8):
        rr_trace, rr_processes = round_robin(original, quantum)
        invariant_check(original, rr_trace)
        print_result(f"Round Robin q={quantum}", rr_trace, rr_processes)
