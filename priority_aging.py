"""
CampusConnect - Priority Scheduling with Aging.

Run:
    python3 priority_aging.py

Convention used throughout: HIGHER numeric priority value = HIGHER
scheduling priority (a priority of 5 runs before a priority of 1).

Scenario: a low-priority background job (P_LOW, priority 1) arrives
at t=0. New higher-priority request-handling processes (priority 5,
burst 1 each) keep arriving every 3 time units for the whole trace
window (t=0, 3, 6, 9, 12, 15, ...) -- this is the "continuing
arrivals" assumption the write-up requires: as long as new priority-5
work keeps showing up, a simple (non-aging) priority scheduler will
always prefer it over P_LOW, so P_LOW is starved indefinitely within
this window, not just delayed.

Scheduler behavior simulated here: preemptive priority scheduling,
one time unit at a time. At every tick, the ready process with the
highest CURRENT priority runs for that one tick (ties broken by
earliest arrival, then definition order). Aging: every process that
is ready but NOT running has its priority increased by +1 for every
AGING_INTERVAL ticks it has spent waiting.
"""

AGING_INTERVAL = 3       # ticks a process must wait before its priority is raised
TRACE_LENGTH = 24        # total ticks simulated
NEW_ARRIVAL_PERIOD = 1   # a new priority-5, burst-1 process arrives EVERY tick,
                          # so a priority-5 process is always ready and always
                          # outranks P_LOW's priority-1 -- this is what makes the
                          # starvation genuine rather than just occasional delay.


def build_arrivals():
    """Returns list of (pid, arrival_time, burst, base_priority, order)."""
    arrivals = [("P_LOW", 0, 5, 1, 0)]  # the low-priority job that must not starve
    order = 1
    for t in range(0, TRACE_LENGTH, NEW_ARRIVAL_PERIOD):
        arrivals.append((f"P_H{t + 1}", t, 1, 5, order))
        order += 1
    return arrivals


class Proc:
    def __init__(self, pid, arrival, burst, base_priority, order):
        self.pid = pid
        self.arrival = arrival
        self.remaining = burst
        self.priority = base_priority
        self.order = order
        self.wait_ticks_since_last_bump = 0
        self.completed_at = None


def simulate(use_aging: bool):
    arrivals = build_arrivals()
    procs = {a[0]: Proc(*a) for a in arrivals}
    trace_rows = []  # (time, P_LOW priority, P_LOW remaining burst, running_pid, running_priority)

    for t in range(TRACE_LENGTH):
        ready = [p for p in procs.values()
                 if p.arrival <= t and p.remaining > 0]
        if not ready:
            trace_rows.append((t, procs["P_LOW"].priority, procs["P_LOW"].remaining, None, None))
            continue

        # pick highest priority; tie -> earliest arrival; tie -> definition order
        running = max(ready, key=lambda p: (p.priority, -p.arrival, -p.order))
        running.remaining -= 1
        if running.remaining == 0:
            running.completed_at = t + 1

        # aging: every ready-but-not-running process accumulates wait ticks
        for p in ready:
            if p is running:
                p.wait_ticks_since_last_bump = 0
                continue
            if use_aging:
                p.wait_ticks_since_last_bump += 1
                if p.wait_ticks_since_last_bump >= AGING_INTERVAL:
                    p.priority += 1
                    p.wait_ticks_since_last_bump = 0

        low = procs["P_LOW"]
        trace_rows.append((t, low.priority, low.remaining, running.pid, running.priority))

    return procs, trace_rows


def print_trace(trace_rows, title):
    print(f"\n--- {title} ---")
    print(f"{'t':<4}{'P_LOW priority':<16}{'P_LOW remaining burst':<24}{'running':<10}{'running priority':<16}")
    for t, low_pri, low_rem, running_pid, running_pri in trace_rows:
        print(f"{t:<4}{low_pri:<16}{low_rem:<24}{(running_pid or '-'):<10}{(running_pri if running_pri is not None else '-'):<16}")


if __name__ == "__main__":
    print("=== WITHOUT aging ===")
    procs_no_aging, trace_no_aging = simulate(use_aging=False)
    print_trace(trace_no_aging, "Priority trace, no aging (higher number = higher priority)")
    low = procs_no_aging["P_LOW"]
    if low.completed_at is None:
        print(f"\nResult: P_LOW never completed within the {TRACE_LENGTH}-tick trace window "
              f"(remaining burst = {low.remaining}) -> STARVED, because a new priority-5 "
              f"process arrives every tick and always outranks it.")
    else:
        print(f"\nResult: P_LOW completed at t={low.completed_at}.")

    print("\n=== WITH aging (interval = {} ticks) ===".format(AGING_INTERVAL))
    procs_aging, trace_aging = simulate(use_aging=True)
    print_trace(trace_aging, f"Priority trace, aging every {AGING_INTERVAL} ticks")
    low2 = procs_aging["P_LOW"]
    if low2.completed_at is None:
        print(f"\nResult: P_LOW still did not complete (remaining burst = {low2.remaining}).")
    else:
        print(f"\nResult: P_LOW completed at t={low2.completed_at} -> aging resolved the starvation "
              f"seen in the no-aging run above.")
