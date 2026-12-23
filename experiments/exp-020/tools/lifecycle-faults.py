#!/usr/bin/env python3
"""lifecycle-faults: how long S-CORE's launch manager takes to react to a fault in a supervised app.

Runs upstream's drive replay showcase in the score-platform image and injects faults into its
warning function, warn_app, from outside: `crash` is SIGKILL, `hang` is SIGUSR1, which stops the
app's heartbeat as upstream's own showcase does. The state manager restores the app 3 s later, by
its own configuration, and the next fault follows once the app's supervision is OK again.

Times are from the signal (CLOCK_MONOTONIC here) to the launch manager's own log lines, whose third
column is the same clock in units of 0.1 ms. So a value's resolution is 0.1 ms, and it includes the
signal's delivery. `hang` is dominated by the configured supervision window and tolerance, and is
timed to the fallback: S-CORE 1.0.0 does not always log the app's termination before it.

Usage: lifecycle-faults.py IMAGE CPUS N_CRASH N_HANG OUT.csv [CONDITION]
"""
import csv, os, re, signal, subprocess, sys, time, threading

image, cpus, n_crash, n_hang, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
cond = sys.argv[6] if len(sys.argv) > 6 else "idle"
NAME = "exp020-lifecycle"
STAMP = re.compile(r"^\S+ \S+ (\d+) \d+ ECU1 LM LM log \w+ verbose \d+ (.*)")
WANT = {
    "detected": re.compile(r"Component: warn_app pid: (\d+) terminated while ready \(unexpected\)"),
    "fallback": re.compile(r"Completed the request for Run Target fallback_run_target"),
    "ready": re.compile(r"Component: warn_app pid: (\d+) is ready"),
    "ok": re.compile(r"Alive Supervision \( warn_app \) switched to OK"),
}
events, cv = [], threading.Condition()
p = subprocess.Popen(["podman", "run", "--rm", "--name", NAME, "--cpuset-cpus", cpus, "-w", "/showcases/data/drive_replay",
                      "--entrypoint", "/usr/bin/launch_manager", image], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                     text=True, errors="replace")


def read():
    for line in p.stdout:
        m = STAMP.match(re.sub(r"\x1b\[[0-9;]*m", "", line))
        if m:
            for k, rx in WANT.items():
                if rx.search(m[2]):
                    with cv:
                        events.append((k, int(m[1]) / 10))
                        cv.notify_all()


threading.Thread(target=read, daemon=True).start()


def wait(kind, start, timeout):
    """The first event of this kind at or after index `start`."""
    end = time.monotonic() + timeout
    with cv:
        while True:
            for i in range(start, len(events)):
                if events[i][0] == kind:
                    return i, events[i][1]
            left = end - time.monotonic()
            if left <= 0:
                raise TimeoutError(f"no '{kind}' within {timeout} s; saw {events[start:]}")
            cv.wait(left)


def warn_pid():
    r = subprocess.run(["podman", "top", NAME, "hpid", "comm"], capture_output=True, text=True, check=True).stdout
    return next(int(l.split()[0]) for l in r.splitlines()[1:] if l.split()[1] == "warn_app")


rows, i = [], 0
try:
    i, _ = wait("ok", 0, 20)
    for n in range(n_crash + n_hang):
        kind = "crash" if n < n_crash else "hang"
        time.sleep(0.5 + (n * 37 % 100) / 100)  # spread the fault over the supervision window
        pid, i0 = warn_pid(), len(events)
        t = time.monotonic_ns() / 1e6
        os.kill(pid, signal.SIGKILL if kind == "crash" else signal.SIGUSR1)
        if kind == "crash":
            d, td = wait("detected", i0, 15)
            f, tf = wait("fallback", d, 5)
        else:  # a hang is answered by the fallback; S-CORE 1.0.0 does not always log a termination first
            f, tf = wait("fallback", i0, 15)
            td = next((e[1] for e in events[i0:f] if e[0] == "detected"), float("nan"))
        r, tr = wait("ready", f, 10)
        i, to = wait("ok", r, 10)
        rows.append([cond, kind, n, round(td - t, 1), round(tf - t, 1), round(tr - t, 1), round(to - t, 1)])
        print(*rows[-1], flush=True)
finally:
    subprocess.run(["podman", "stop", "-t", "5", NAME], capture_output=True)
    new = not os.path.exists(out)
    with open(out, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["condition", "fault", "n", "detected_ms", "fallback_ms", "ready_ms", "supervised_ms"])
        w.writerows(rows)
