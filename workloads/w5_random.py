import random
import os

# Fixed seed so the workload is reproducible every run
random.seed(42)

names = list("ABCDEFGHIJKLMNOPQRST")  # 20 processes
processes = []
for name in names:
    arrival = random.randint(0, 10)
    burst = random.randint(1, 10)
    processes.append((name, arrival, burst))

# Sort by arrival, ties by name, for readability
processes.sort(key=lambda p: (p[1], p[0]))

out_path = os.path.join(os.path.dirname(__file__), "w5_random.txt")
with open(out_path, "w") as f:
    for name, arrival, burst in processes:
        f.write(f"{name} {arrival} {burst}\n")

print(f"Generated {out_path}")
for name, arrival, burst in processes:
    print(f"  {name} {arrival} {burst}")
