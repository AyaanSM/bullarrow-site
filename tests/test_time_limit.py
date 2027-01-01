"""Work that hangs is ended, and the next round starts. Each test runs in a process of its own, as signals belong to the whole process."""

import subprocess
import sys
import textwrap
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _run(code):
    began = time.monotonic()
    done = subprocess.run([sys.executable, "-c", textwrap.dedent(code)], cwd=ROOT, capture_output=True, text=True, timeout=60)
    return done, time.monotonic() - began


def test_a_helper_that_never_answers_ends_the_round_and_not_the_job():
    """As on 2026-12-28: a forked helper waits for a lock that nobody will ever open."""
    done, took = _run("""
        import multiprocessing, threading, time_limit
        lock = threading.Lock()
        def stuck(_):
            with lock: pass
        lock.acquire()
        try:
            with time_limit.within(2):
                with multiprocessing.get_context("fork").Pool(2) as pool:
                    try: pool.apply_async(stuck, (1,)).get()
                    except Exception: print("swallowed")
        except TimeoutError as error:
            print("ended:", error, "helpers left:", len(multiprocessing.active_children()))
        with time_limit.within(20):
            with multiprocessing.get_context("fork").Pool(2) as pool:
                print("next:", pool.apply_async(abs, (-3,)).get())
    """)
    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines() == ["ended: not done after 2 seconds helpers left: 0", "next: 3"]
    assert "in stuck" in done.stderr and "Its helper" in done.stderr  # the log says where it hung
    assert took < 20


def test_a_program_that_does_not_listen_is_ended_whole():
    done, took = _run("""
        import signal, time, time_limit
        with time_limit.within(1, spare=1):
            signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGALRM})
            time.sleep(40)
    """)
    assert done.returncode == 1 and "Timeout" in done.stderr and took < 20


def test_work_in_time_leaves_nothing_behind():
    done, _ = _run("""
        import time, time_limit
        with time_limit.within(1, spare=0):
            pass
        time.sleep(2)
        try:
            with time_limit.within(5): raise ValueError("its own")
        except ValueError as error: print(error)
    """)
    assert (done.returncode, done.stdout) == (0, "its own\n"), done.stderr
