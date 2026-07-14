"""
CampusConnect - Synchronization fix demo.

Run:
    python3 sync_demo.py

Part A ("before"): two threads increment a shared counter using a
threading.Barrier(2) placed between the READ and WRITE steps of the
read-modify-write increment. This forces both threads to read the
same stale value on every single increment, so exactly one increment
out of every pair is lost -- deterministically, every run, not just
"likely."

Part B ("after"): the same two-thread increment, but protected by a
threading.Lock() around the entire read-modify-write, with the
Barrier removed entirely (mixing the two would deadlock: one thread
could grab the lock, read, and then block at the barrier waiting for
the second thread, which can never reach the barrier because it can't
acquire the same lock first). With the lock alone, each
read-modify-write is atomic, so the final count is correct every run.
"""

import threading

INCREMENTS_PER_THREAD = 100_000
EXPECTED_TOTAL = INCREMENTS_PER_THREAD * 2


# ------------------------------------------------------------------
# Part A: unsynchronized version, race guaranteed via a Barrier.
# ------------------------------------------------------------------
def run_unsynchronized():
    counter = 0
    barrier = threading.Barrier(2)

    def worker():
        nonlocal counter
        for _ in range(INCREMENTS_PER_THREAD):
            value = counter          # READ
            barrier.wait()           # rendezvous: neither thread proceeds
                                      # to WRITE until BOTH have READ, so
                                      # both threads compute their new value
                                      # from the same stale `value`.
            counter = value + 1      # WRITE (based on the stale read)
            barrier.wait()           # rendezvous again before the next
                                      # iteration's READ, so iterations
                                      # don't overlap across the barrier.

    t1 = threading.Thread(target=worker)
    t2 = threading.Thread(target=worker)
    t1.start(); t2.start()
    t1.join(); t2.join()
    return counter


# ------------------------------------------------------------------
# Part B: synchronized version using a Lock. No Barrier here -- the
# lock alone makes each read-modify-write atomic.
# ------------------------------------------------------------------
def run_synchronized():
    counter = 0
    lock = threading.Lock()

    def worker():
        nonlocal counter
        for _ in range(INCREMENTS_PER_THREAD):
            with lock:               # atomic read-modify-write
                value = counter
                counter = value + 1

    t1 = threading.Thread(target=worker)
    t2 = threading.Thread(target=worker)
    t1.start(); t2.start()
    t1.join(); t2.join()
    return counter


if __name__ == "__main__":
    print(f"Each thread increments the counter {INCREMENTS_PER_THREAD} times.")
    print(f"Expected correct total: {EXPECTED_TOTAL}\n")

    print("--- Part A: UNSYNCHRONIZED (Barrier forces a lost update every run) ---")
    before = run_unsynchronized()
    lost = EXPECTED_TOTAL - before
    print(f"Final counter value: {before}")
    print(f"Lost increments:     {lost}")
    if before != EXPECTED_TOTAL:
        print(f"Result: INCORRECT, as expected -- {lost} increment(s) were lost "
              f"because both threads were forced to read the same stale value "
              f"at least once via the Barrier rendezvous.")
    else:
        print("Result: unexpectedly correct -- this should not happen with the Barrier in place.")

    print("\n--- Part B: SYNCHRONIZED (Lock, no Barrier) ---")
    after = run_synchronized()
    print(f"Final counter value: {after}")
    if after == EXPECTED_TOTAL:
        print(f"Result: CORRECT -- matches expected total {EXPECTED_TOTAL}. "
              f"The lock made each read-modify-write atomic, so no updates were lost.")
    else:
        print(f"Result: INCORRECT -- expected {EXPECTED_TOTAL}, got {after}.")
