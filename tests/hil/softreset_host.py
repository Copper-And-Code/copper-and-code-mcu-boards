#!/usr/bin/env python3
"""Host side of tests/hil/t14_lvgl_softreset.py: does LVGL start afresh after every soft reset,
however the program before left it? Read only: the board script runs from the raw REPL, nothing
is written to the board's filesystem.

    tests/hil/softreset_host.py --port PORT [--rounds 3] [--dtr 0] [--boot-wait 5] [--log docs/log/x.txt]

A round goes through every mode, in another order each time, so that each state is followed by
others; a last run, "running", looks at what the last reset left. The board must answer after each
reset: a hang or a restart (a panic on the ESP32) is a failure. --dtr 0 for the ESP32 boards, as
in scripts/uart_run.py. Exit status: 0 if every run printed "RESULT: OK".
"""
import argparse
import os
import random
import re
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "scripts"))
from uart_run import RAW_PROMPT, enter_raw, open_port, read_until, soft_reset  # noqa: E402

MODES = ["none", "bare", "running", "deinit", "churn", "inside"]
FREE_RE = re.compile(rb"free (\d+) ->")
RESTART = (b"Guru Meditation", b"rst:0x", b"Rebooting", b"panic", b"HARD FAULT", b"FATAL")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", required=True)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--dtr", type=int, default=1)
    ap.add_argument("--boot-wait", type=float, default=3.0)
    ap.add_argument("--reset-wait", type=float, default=40, help="seconds for a soft reset, boot.py included")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--log")
    a = ap.parse_args()
    log = open(a.log, "w") if a.log else None

    def out(line):
        print(line, flush=True)
        if log:
            log.write(line + "\n")
            log.flush()

    rnd = random.Random(a.seed)
    runs = []
    for _ in range(a.rounds):
        runs += rnd.sample(MODES, len(MODES))
    runs.append("running")
    code = open(os.path.join(os.path.dirname(__file__), "t14_lvgl_softreset.py"), "rb").read()

    s = open_port(a.port, 115200, bool(a.dtr))
    enter_raw(s, a.boot_wait)
    s.write(b"import os; print(os.uname().machine, '|', os.uname().version)\x04")
    board = read_until(s, b"\x04\x04", 5).split(b"OK", 1)[1].split(b"\x04")[0]
    out("# %s port=%s rounds=%d seed=%d" % (time.strftime("%Y-%m-%d %H:%M:%S"), a.port, a.rounds, a.seed))
    out("# board: " + board.decode(errors="replace").strip())
    soft_reset(s)
    bad, free = 0, []
    for k, mode in enumerate(runs, 1):
        text = b'MODE = "%s"\n' % mode.encode() + code
        for i in range(0, len(text), 256):
            s.write(text[i : i + 256])
            time.sleep(0.01)
        s.write(b"\x04")
        buf, why = b"", ""
        try:
            buf = read_until(s, b"OK", 10).split(b"OK", 1)[1]
            if mode == "inside":  # it resets by itself
                if RAW_PROMPT not in buf:
                    buf += read_until(s, RAW_PROMPT, 30 + a.reset_wait)
            else:
                if buf.count(b"\x04") < 2:
                    buf += read_until(s, b"\x04>", 30)
                t0 = time.time()
                s.write(b"\x04")
                after = read_until(s, RAW_PROMPT, a.reset_wait)
                buf += after
                if b"soft reboot" not in after:
                    why = "no soft reboot"
                out_ms = (time.time() - t0) * 1000
        except TimeoutError as e:
            why = "the board does not answer: %s" % e
        if any(r in buf for r in RESTART):
            why = why or "the board restarted"
        if b"Traceback" in buf:
            why = why or "an exception"
        if b"RESULT: OK" not in buf:
            why = why or "no RESULT: OK"
        lines = [x.strip() for x in buf.replace(b"\x04", b"\n").decode(errors="replace").splitlines()]
        m = FREE_RE.search(buf)
        if m:
            free.append(int(m.group(1)))
        said = next((x for x in lines if " free " in x), "")
        out("%2d/%d %s%s" % (k, len(runs), said or mode, "" if not why else "  <-- " + why))
        if mode != "inside" and not why:
            out("      reset to prompt %.0f ms" % out_ms) if k == 1 else None
        if why:
            bad += 1
            for x in lines:
                if x and " free " not in x:
                    out("      | " + x[:160])
            if "does not answer" in why:
                break
    if free:
        out("# free memory at the start of a run: %d to %d" % (min(free), max(free)))
    done = len(runs) if not bad else k
    ok = bad == 0
    out("RESULT: %s, %d runs, %d failed" % ("OK" if ok else "FAILED", done, bad))
    s.write(b"\x02")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
