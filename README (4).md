# CampusConnect — CPU Scheduling, Synchronization & Deadlock Analysis

## Repository layout

```
scheduler.py       -- FCFS, SJF (non-preemptive), Round Robin
priority_aging.py   -- priority scheduling with aging, starvation demo
sync_demo.py        -- barrier-forced race condition, then lock-based fix
README.md           -- this file
```

## How to run

```bash
python3 scheduler.py         # FCFS, SJF, Round Robin on a 5-process dataset
python3 priority_aging.py    # starvation without aging, resolved with aging
python3 sync_demo.py         # unsynchronized (guaranteed race) vs. lock-synchronized
```

---

## Task 1: Scheduling simulator — tie-breaking and ordering rules

These rules are applied consistently across FCFS, SJF, and Round Robin, so results are reproducible:

- **Same arrival time:** processes are ordered by their position in the input list (definition order), used as the tiebreak.
- **SJF, equal burst time:** ties are broken first by earlier arrival time, then by definition order.
- **Round Robin, on preemption:** when a process is preempted at the end of its quantum, any processes that arrived during that quantum are enqueued **before** the just-preempted process is re-enqueued at the back of the ready queue.

**Dataset used (5 processes):**

| PID | Arrival | Burst |
|---|---|---|
| P1 | 0 | 5 |
| P2 | 1 | 3 |
| P3 | 2 | 8 |
| P4 | 3 | 6 |
| P5 | 4 | 2 |

**Results (verified by running `scheduler.py`):**

FCFS — avg waiting time 8.20, avg turnaround time 13.00
SJF — avg waiting time 5.60, avg turnaround time 10.40
Round Robin (quantum = 3) — avg waiting time 9.60, avg turnaround time 14.40

Full per-process waiting/turnaround times for all three algorithms are printed by running `scheduler.py`.

---

## Task 2: Priority scheduling with aging

**Convention used throughout:** a **higher** numeric priority value means **higher** scheduling priority (priority 5 always outranks priority 1).

**Starvation scenario:** `P_LOW` (priority 1, burst 5) arrives at t=0. To satisfy the "continuing arrivals" requirement — genuine indefinite starvation within the trace window, not just a longer wait — a new priority-5, burst-1 process arrives **every single tick** for the entire 24-tick simulated window. Because a priority-5 process is therefore always ready, a plain (non-aging) priority scheduler always prefers it over `P_LOW`'s priority of 1, and `P_LOW` never runs at all across the full window (confirmed by running `priority_aging.py`: `P_LOW` remains at 5/5 burst remaining through t=23).

**Aging interval chosen: 3 ticks.** Every process that is ready but not running has its priority raised by +1 after 3 ticks of continuous waiting.

**Priority values changing over time (excerpt from the full run):**

| t | P_LOW priority | P_LOW remaining burst | Running process | Running priority |
|---|---|---|---|---|
| 0 | 1 | 5 | P_H1 | 5 |
| 2 | 2 | 5 | P_H3 | 5 |
| 5 | 3 | 5 | P_H6 | 5 |
| 8 | 4 | 5 | P_H9 | 5 |
| 11 | 5 | 5 | P_H12 | 5 |
| **12** | **5** | **4** | **P_LOW** | **5** |
| 13 | 5 | 3 | P_LOW | 5 |
| 14 | 5 | 2 | P_LOW | 5 |
| 18 | 6 | 1 | P_LOW | 6 |
| 19 | 6 | 0 | P_LOW | 6 |

`P_LOW`'s priority climbs 1 → 2 → 3 → 4 → 5 as it waits (one step every 3 ticks), and once it reaches priority 5 it ties with the incoming priority-5 arrivals; the tiebreak rule (earliest arrival wins ties, same rule stated in Task 1) favors `P_LOW`, since it arrived at t=0 — earlier than any of the continuously-arriving higher-priority processes. From t=12 onward `P_LOW` starts winning the CPU and completes at **t=20**, resolving the starvation that the no-aging run demonstrated.

**Process that would have starved without aging:** `P_LOW`.

---

## Task 3: Synchronization fix

**Unsynchronized ("before") design:** both threads increment a shared counter `INCREMENTS_PER_THREAD = 100,000` times each. A `threading.Barrier(2)` is placed between the READ and WRITE steps of every single increment: both threads read the counter, then rendezvous at the barrier, and only after both have arrived does either thread write back its computed value. Since both threads therefore always compute `value + 1` from the *same* stale `value`, exactly one increment out of the pair is lost on **every** iteration — not probabilistically, but by construction.

**Result across 5 separate runs:** final counter value was **100,000** every single time (expected correct total is 200,000) — exactly half the increments were lost, every run, confirming the race is deterministic rather than merely likely.

**Synchronized ("after") design:** the same two-thread increment, but the entire read-modify-write is wrapped in a single `threading.Lock()`, and the Barrier is removed entirely (keeping both would deadlock — one thread could acquire the lock, read, and then block at the barrier waiting for the second thread, which can never reach the barrier without first acquiring the same lock). With the lock alone, each read-modify-write is atomic.

**Result across 5 separate runs:** final counter value was **200,000** every single time — the correct total, matching expectations every run.

---

## Task 4: Deadlock analysis

**Scenario:** CampusConnect's backend has three concurrent request-handling processes — P1, P2, P3 — and three shared resources: R1 (a database connection), R2 (a file lock on a course-roster file), and R3 (a cache lock).

- P1 holds R1 and requests R2.
- P2 holds R2 and requests R3.
- P3 holds R3 and requests R1.

**How each of the four necessary conditions holds:**

- **Mutual exclusion:** each of R1, R2, and R3 (a database connection, a file lock, and a cache lock) can only be held by one process at a time, so no two processes can use the same resource simultaneously.
- **Hold-and-wait:** each process is holding one resource while simultaneously blocked waiting to acquire another (e.g. P1 holds R1 while waiting on R2), rather than releasing what it holds before requesting more.
- **No preemption:** none of R1, R2, or R3 can be forcibly taken away from the process holding it — a database connection, file lock, or cache lock can only be released voluntarily by the process that holds it.
- **Circular wait:** the chain P1 → R2 → P2 → R3 → P3 → R1 → P1 forms a closed cycle, where each process is waiting on a resource held by the next process in the cycle.

**Resource allocation graph (directed edges, text form):**

```
R1 -> P1 (allocated)
P1 -> R2 (requested)
R2 -> P2 (allocated)
P2 -> R3 (requested)
R3 -> P3 (allocated)
P3 -> R1 (requested)
```

**Edge to remove to break the circular wait:** removing the edge `P3 -> R1 (requested)` — i.e., if P3 did not request R1 (for example, if P3 released R3 and completed without ever needing the database connection, or if it requested a different, non-cyclic resource instead) — the cycle P1 → R2 → P2 → R3 → P3 → R1 → P1 would no longer close, and the deadlock would not occur.

**Deadlock prevention strategy: impose resource ordering.** Assign a global order to resources (e.g., R1 < R2 < R3) and require every process to request resources only in increasing order. Under this rule, P3 — which holds R3 — would not be permitted to request R1 (a lower-ordered resource) without first releasing R3, which breaks the circular-wait condition entirely, since no process can ever hold a higher-ordered resource while waiting on a lower-ordered one.

**One limitation of this strategy:** it requires every process to know and follow the global resource order in advance, which can be impractical if a process only discovers it needs an additional resource dynamically at runtime (e.g., a request handler that doesn't know until partway through whether it will need the cache lock) — forcing an artificial ordering can also mean a process has to acquire resources earlier than it actually needs them (holding R1 just in case R3 is needed later), reducing concurrency and resource utilization.
