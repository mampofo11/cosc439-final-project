def read_workload(path):
    processes = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split()
            if len(parts) != 3:
                raise ValueError(f"Each line must be: name arrival burst — got: {line!r}")
            name, arrival, burst = parts[0], int(parts[1]), int(parts[2])
            if arrival < 0 or burst < 1:
                raise ValueError(f"Arrival must be >= 0 and burst must be >= 1: {line!r}")
            processes.append({"name": name, "arrival": arrival, "burst": burst})
    if len({p["name"] for p in processes}) != len(processes):
        raise ValueError("Process names must be unique")
    return processes


def fcfs(processes):
    # Non-preemptive: run each process to completion in arrival order (ties by name)
    ordered = sorted(processes, key=lambda p: (p["arrival"], p["name"]))
    segments = []
    time = 0
    for p in ordered:
        time = max(time, p["arrival"])  # jump clock if CPU is idle
        segments.append((p["name"], time, time + p["burst"]))
        time += p["burst"]
    return segments


def round_robin(processes, q):
    # Sort all future arrivals by arrival time, ties broken by name
    future = sorted(processes, key=lambda p: (p["arrival"], p["name"]))
    remaining = {p["name"]: p["burst"] for p in processes}

    ready = []
    segments = []
    time = 0
    fi = 0  # index into future (not-yet-arrived processes)

    while ready or fi < len(future):
        # If queue is empty, jump clock to next arrival
        if not ready:
            time = max(time, future[fi]["arrival"])
            while fi < len(future) and future[fi]["arrival"] <= time:
                ready.append(future[fi])
                fi += 1

        process = ready.pop(0)
        run = min(q, remaining[process["name"]])
        start = time
        time += run
        remaining[process["name"]] -= run
        segments.append((process["name"], start, time))

        # Collect processes that arrived during this slice.
        # BOUNDARY RULE: arrival == time (slice end) enters BEFORE the preempted process.
        arriving = []
        while fi < len(future) and future[fi]["arrival"] <= time:
            arriving.append(future[fi])
            fi += 1
        arriving.sort(key=lambda p: (p["arrival"], p["name"]))
        ready.extend(arriving)

        # Preempted process (not finished) goes to the back
        if remaining[process["name"]] > 0:
            ready.append(process)

    return segments


def compute_metrics(processes, segments):
    first_start = {}
    completion = {}
    for name, start, end in segments:
        if name not in first_start:
            first_start[name] = start
        completion[name] = end  # last segment for a process = its completion time

    metrics = []
    for p in processes:
        name = p["name"]
        C = completion[name]
        T = C - p["arrival"]       # turnaround
        W = T - p["burst"]         # waiting
        R = first_start[name] - p["arrival"]  # response
        metrics.append({
            "name": name,
            "arrival": p["arrival"],
            "burst": p["burst"],
            "C": C, "T": T, "W": W, "R": R,
        })
    return metrics


def format_trace(segments):
    if not segments:
        return "start @0 | end @0"

    start_time = segments[0][1]
    end_time = segments[-1][2]

    # Merge consecutive segments belonging to the same process
    merged = []
    for name, start, end in segments:
        if merged and merged[-1][0] == name:
            merged[-1] = (name, merged[-1][1], end)
        else:
            merged.append((name, start, end))

    parts = [f"start @{start_time}"]
    for name, start, end in merged:
        parts.append(f"{name}+{end - start} @{end}")
    parts.append(f"end @{end_time}")
    return " | ".join(parts)


def context_switches(segments):
    # Count every time the CPU moves to a different process (first dispatch excluded)
    return sum(segments[i][0] != segments[i - 1][0] for i in range(1, len(segments)))
