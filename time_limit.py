"""Ends work that hangs, for the jobs that follow a market. No Streamlit here.

On 2026-12-28 the job behind the fast site waited half an hour for a page that one of its processes never finished. GitHub still
called it running, so nothing took its place, and visitors saw old prices. With a limit the round fails and the next one starts.
"""

import contextlib
import faulthandler
import multiprocessing
import os
import signal
import sys
import time

SPARE = 60  # seconds after the limit, when even that didn't end the work and the whole program has to go


class _Up(BaseException):
    """Not an Exception, or the many places that catch those would swallow it and the work would go on."""


def _show_where(processes):
    """Writes to the job's log where each process stands, so that the reason can be found."""
    print("Took too long. The main process:", file=sys.stderr, flush=True)
    faulthandler.dump_traceback(sys.__stderr__, all_threads=True)
    for process in processes:
        print(f"Its helper {process.pid}:", file=sys.stderr, flush=True)
        with contextlib.suppress(OSError):
            os.kill(process.pid, signal.SIGUSR1)
        time.sleep(0.3)  # or they write through each other


@contextlib.contextmanager
def within(seconds, spare=SPARE):
    """Raises a TimeoutError in the work when it takes longer. For the main thread, on Linux and a Mac.

    Where that doesn't help, the whole program ends with 1 after some more seconds, and the workflow starts it again."""
    def up(*_):
        _show_where(multiprocessing.active_children())
        raise _Up  # on its way out the pool ends its helpers. Killed here, they would keep its locks, and the pool would hang too

    faulthandler.register(signal.SIGUSR1, sys.__stderr__, all_threads=True)  # the helpers get this from the process that they come from
    before = signal.signal(signal.SIGALRM, up)
    faulthandler.dump_traceback_later(seconds + spare, exit=True, file=sys.__stderr__)  # works even where Python itself is stuck
    signal.alarm(seconds)
    try:
        yield
    except _Up:
        raise TimeoutError(f"not done after {seconds} seconds") from None
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, before)
        faulthandler.cancel_dump_traceback_later()
