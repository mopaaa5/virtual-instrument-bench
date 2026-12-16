"""Check the exact transcript and the evidence for clearing one error."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import subprocess
import sys

from clear_status import Simulator, run_clear_status


ROOT = Path(__file__).resolve().parent
EXPECTED_LOG = (
    b"TX CONF:BOGUS 1\n"
    b"TX *CLS\n"
    b"TX SYST:ERR?\n"
    b'RX 0,"No error"\n'
    b"STATE identified=True frequency_hz=1000000000 triggered=True errors=0\n"
)
EXPECTED_STATE = (True, 1_000_000_000, True)


def require(condition, message):
    if not condition:
        raise SystemExit(f"FAIL clear status: {message}")


def session_state(instrument):
    return instrument.identified, instrument.frequency_hz, instrument.triggered


class ObservedSimulator(Simulator):
    """Observe the real workflow without changing commands or queue contents."""

    def __init__(self):
        super().__init__()
        self.queue_history = []
        self.state_history = []

    def send(self, command):
        super().send(command)
        self.queue_history.append(
            (command, self.errors.qsize(), self.replies.qsize(), self.cleared_count)
        )
        self.state_history.append(session_state(self))


def check_processes(reference):
    results = []
    for run_number in (1, 2):
        try:
            result = subprocess.run(
                [sys.executable, str(ROOT / "clear_status.py")],
                cwd=ROOT,
                capture_output=True,
                timeout=10,
            )
        except subprocess.TimeoutExpired:
            raise SystemExit("FAIL clear status: process exceeded the 10 s check limit")
        require(
            result.stdout == reference,
            f"run {run_number} stdout differs from the reference: {result.stdout!r}",
        )
        require(not result.stderr, f"run {run_number} stderr: {result.stderr!r}")
        require(result.returncode == 0, f"run {run_number} exit {result.returncode}")
        results.append((result.stdout, result.stderr, result.returncode))
    require(results[0] == results[1], "repeated runs differ")


def check_workflow(reference):
    instrument = ObservedSimulator()
    require(session_state(instrument) == EXPECTED_STATE, "unexpected initial state")
    require(instrument.commands == [], "initial command list is not empty")
    require(instrument.errors.empty(), "initial error queue is not empty")
    require(instrument.replies.empty(), "initial reply queue is not empty")
    require(instrument.error_events == [], "initial error history is not empty")
    require(instrument.cleared_errors == [], "initial cleared-error history is not empty")
    require(instrument.cleared_count == 0, "initial cleared count is not zero")

    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = run_clear_status(instrument)

    require(code == 0, f"in-process exit {code}")
    require(stdout.getvalue().encode("ascii") == reference, "in-process stdout differs")
    require(not stderr.getvalue(), "in-process stderr is not empty")
    require(
        instrument.commands == ["CONF:BOGUS 1", "*CLS", "SYST:ERR?"],
        f"unexpected commands: {instrument.commands!r}",
    )
    require(
        instrument.queue_history
        == [
            ("CONF:BOGUS 1", 1, 0, 0),
            ("*CLS", 0, 0, 1),
            ("SYST:ERR?", 0, 1, 1),
        ],
        f"unexpected queue transitions: {instrument.queue_history!r}",
    )
    require(
        instrument.error_events == ['-113,"Undefined header"'],
        f"unexpected error history: {instrument.error_events!r}",
    )
    require(instrument.cleared_count == 1, "clear-status did not remove exactly one error")
    require(
        instrument.cleared_errors == ['-113,"Undefined header"'],
        f"unexpected cleared errors: {instrument.cleared_errors!r}",
    )
    require(instrument.errors.empty(), "final error queue is not empty")
    require(instrument.replies.empty(), "final reply queue is not empty")
    require(
        instrument.state_history == [EXPECTED_STATE] * 3,
        f"session state changed during a command: {instrument.state_history!r}",
    )
    require(session_state(instrument) == EXPECTED_STATE, "final session state changed")


def check_pending_reply_is_preserved():
    # A separate fixture checks queue isolation, without timing or late arrivals.
    instrument = Simulator()
    instrument.replies.put_nowait("pending reply")
    instrument.send("*CLS")
    require(instrument.commands == ["*CLS"], "isolation check sent extra commands")
    require(instrument.cleared_count == 0, "empty error queue gave a nonzero clear count")
    require(instrument.cleared_errors == [], "empty error queue gave a cleared error")
    require(instrument.error_events == [], "isolation check created an error event")
    require(instrument.errors.empty(), "isolation check left an error")
    require(instrument.replies.qsize() == 1, "clear-status changed the pending reply queue")
    require(instrument.replies.get_nowait() == "pending reply", "pending reply changed")
    require(instrument.replies.empty(), "isolation check left an extra reply")
    require(session_state(instrument) == EXPECTED_STATE, "isolation check changed state")


def main():
    reference = (ROOT / "logs" / "normal.txt").read_bytes()
    require(reference == EXPECTED_LOG, "reference log differs from the locked transcript")
    check_processes(reference)
    check_workflow(reference)
    check_pending_reply_is_preserved()
    print("PASS clear status")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(newline="\n")
    raise SystemExit(main())
