"""
CampusConnect - CPU Scheduling Simulator (FCFS, SJF, Round Robin).

Run:
    python3 scheduler.py

Tie-breaking / ordering rules used throughout (see README.md for the
same statement):
  - If two or more processes share the same arrival time, they are
    ordered by their position in the input list (definition order /
    process ID) as the tiebreak.
  - SJF: if two ready processes have equal burst time, the tiebreak is
    (1) earlier arrival time, then (2) definition order.
  - Round Robin: when a process is preempted at the end of its
    quantum, any processes that arrived during that quantum are
    enqueued BEFORE the just-preempted process is re-enqueued at the
    back of the ready queue.
"""

from dataclasses import dataclass, field


@dataclass
class Process:
    pid: str
    arrival: int
    burst: int
    order: int  # definition order in the input list; used for tiebreaks


def make_dataset():
    """5-process dataset used for all three algorithms."""
    raw = [
        ("P1", 0, 5),
        ("P2", 1, 3),
        ("P3", 2, 8),
        ("P4", 3, 6),
        ("P5", 4, 2),
    ]
    return [Process(pid=pid, arrival=arr, burst=burst, order=i)
            for i, (pid, arr, burst) in enumerate(raw)]


def print_results(algo_name: str, results: dict):
    """results: {pid: (waiting_time, turnaround_time)}, in completion or PID order."""
    print(f"\n--- {algo_name} ---")
    print(f"{'PID':<6}{'Waiting':<10}{'Turnaround':<12}")
    total_wait = 0
    total_turn = 0
    for pid, (wt, tat) in results.items():
        print(f"{pid:<6}{wt:<10}{tat:<12}")
        total_wait += wt
        total_turn += tat
    n = len(results)
    print(f"Average waiting time:    {total_wait / n:.2f}")
    print(f"Average turnaround time: {total_turn / n:.2f}")


# ------------------------------------------------------------------
# FCFS: order strictly by arrival time; tiebreak = definition order.
# ------------------------------------------------------------------
def fcfs(processes):
    order = sorted(processes, key=lambda p: (p.arrival, p.order))
    results = {}
    clock = 0
    for p in order:
        start = max(clock, p.arrival)
        completion = start + p.burst
        waiting = start - p.arrival
        turnaround = completion - p.arrival
        results[p.pid] = (waiting, turnaround)
        clock = completion
    return results


# ------------------------------------------------------------------
# SJF, non-preemptive: at each point the CPU is free, pick the
# arrived-and-not-yet-run process with the smallest burst time;
# tiebreak = (arrival time, definition order).
# ------------------------------------------------------------------
def sjf(processes):
    remaining = list(processes)
    results = {}
    clock = 0
    while remaining:
        arrived = [p for p in remaining if p.arrival <= clock]
        if not arrived:
            # CPU idle until the next process arrives.
            clock = min(p.arrival for p in remaining)
            arrived = [p for p in remaining if p.arrival <= clock]
        chosen = min(arrived, key=lambda p: (p.burst, p.arrival, p.order))
        start = max(clock, chosen.arrival)
        completion = start + chosen.burst
        waiting = start - chosen.arrival
        turnaround = completion - chosen.arrival
        results[chosen.pid] = (waiting, turnaround)
        clock = completion
        remaining.remove(chosen)
    return results


# ------------------------------------------------------------------
# Round Robin with a configurable time quantum.
# On preemption: processes that arrived during the quantum just used
# are enqueued first, then the preempted process goes to the back.
# ------------------------------------------------------------------
def round_robin(processes, quantum: int):
    procs = sorted(processes, key=lambda p: (p.arrival, p.order))
    remaining_burst = {p.pid: p.burst for p in procs}
    arrival = {p.pid: p.arrival for p in procs}
    completion = {}

    clock = 0
    ready_queue = []
    not_arrived = list(procs)  # still waiting to arrive, in arrival/order order

    # seed the ready queue with anything arriving at time 0
    def admit_arrivals(up_to_time):
        nonlocal not_arrived
        newly_arrived = [p for p in not_arrived if p.arrival <= up_to_time]
        for p in newly_arrived:
            ready_queue.append(p)
        not_arrived = [p for p in not_arrived if p.arrival > up_to_time]

    admit_arrivals(clock)

    while ready_queue or not_arrived:
        if not ready_queue:
            # CPU idle until next arrival
            clock = not_arrived[0].arrival
            admit_arrivals(clock)
            continue

        current = ready_queue.pop(0)
        run_time = min(quantum, remaining_burst[current.pid])
        clock += run_time
        remaining_burst[current.pid] -= run_time

        # Admit anyone who arrived during this slice BEFORE re-enqueuing
        # the just-preempted process (explicit ordering rule).
        admit_arrivals(clock)

        if remaining_burst[current.pid] > 0:
            ready_queue.append(current)
        else:
            completion[current.pid] = clock

    results = {}
    for p in procs:
        turnaround = completion[p.pid] - arrival[p.pid]
        waiting = turnaround - p.burst
        results[p.pid] = (waiting, turnaround)
    return results


if __name__ == "__main__":
    dataset = make_dataset()
    print("Dataset (PID, arrival, burst):")
    for p in dataset:
        print(f"  {p.pid}: arrival={p.arrival}, burst={p.burst}")

    print_results("FCFS", fcfs(dataset))
    print_results("SJF (non-preemptive)", sjf(dataset))
    print_results("Round Robin (quantum=3)", round_robin(dataset, quantum=3))
