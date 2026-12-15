"""Check the simulated error queue workflow."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import subprocess
import sys

from error_queue import (
    Simulator,
    run_error_queue,
)


ROOT = Path(__file__).resolve().parent
EXPECTED_LOG = (
    "TX CONF:BOGUS 1\n"
    "TX SYST:ERR?\n"
    'RX -113,"Undefined header"\n'
    "TX SYST:ERR?\n"
    'RX 0,"No error"\n'
    "STATE identified=True frequency_hz=1000000000 triggered=True errors=0\n"
)


def check_processes():
    expected = EXPECTED_LOG.encode("ascii")
    results = []
    for run_number in (1, 2):
        try:
            result = subprocess.run(
                [sys.executable, str(ROOT / "error_queue.py")],
                cwd=ROOT,
                capture_output=True,
                timeout=10,
            )
        except subprocess.TimeoutExpired:
            raise SystemExit("FAIL: process exceeded the 10 s check limit")
        if result.stdout != expected:
            raise SystemExit(
                f"FAIL run {run_number}: stdout differs from the fixed log: "
                f"{result.stdout!r}"
            )
        if result.stderr:
            raise SystemExit(
                f"FAIL run {run_number}: unexpected stderr {result.stderr!r}"
            )
        if result.returncode != 0:
            raise SystemExit(
                f"FAIL run {run_number}: expected exit 0, got {result.returncode}"
            )
        results.append((result.stdout, result.returncode))
    if results[0] != results[1]:
        raise SystemExit("FAIL: repeated runs differ")


def check_state_and_queue():
    instrument = Simulator()
    initial_state = (
        instrument.identified,
        instrument.frequency_hz,
        instrument.triggered,
        list(instrument.commands),
        instrument.errors.qsize(),
        instrument.replies.qsize(),
    )
    if initial_state != (True, 1_000_000_000, True, [], 0, 0):
        raise SystemExit(f"FAIL: unexpected initial state {initial_state!r}")

    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = run_error_queue(instrument)

    if code != 0:
        raise SystemExit(f"FAIL: in-process exit code {code}")
    if stdout.getvalue() != EXPECTED_LOG:
        raise SystemExit("FAIL: in-process stdout differs from the fixed log")
    if stderr.getvalue():
        raise SystemExit("FAIL: in-process stderr is not empty")
    expected_commands = ["CONF:BOGUS 1", "SYST:ERR?", "SYST:ERR?"]
    if instrument.commands != expected_commands:
        raise SystemExit(f"FAIL: command order differs: {instrument.commands!r}")
    if instrument.error_events != ['-113,"Undefined header"']:
        raise SystemExit(
            f"FAIL: expected one undefined-header event, got {instrument.error_events!r}"
        )
    if not instrument.errors.empty():
        raise SystemExit("FAIL: error queue is not empty")
    if not instrument.replies.empty():
        raise SystemExit("FAIL: reply queue is not empty")
    if (
        instrument.identified is not True
        or instrument.frequency_hz != 1_000_000_000
        or instrument.triggered is not True
    ):
        raise SystemExit("FAIL: session state changed")
    if EXPECTED_LOG.splitlines()[4] != 'RX 0,"No error"':
        raise SystemExit("FAIL: no-error response changed")


if __name__ == "__main__":
    reference = (ROOT / "logs" / "normal.txt").read_text(encoding="ascii")
    if reference != EXPECTED_LOG:
        raise SystemExit("FAIL: reference log differs from the fixed transcript")
    check_processes()
    check_state_and_queue()
    print("PASS error queue")
