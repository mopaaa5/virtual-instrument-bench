"""Check the bounded timeout-recovery demonstration."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import subprocess
import sys
from time import monotonic

from recovery import (
    READ_COMMAND,
    Simulator,
    read_with_one_recovery,
)


ROOT = Path(__file__).resolve().parent
EXPECTED_CODE = 0
MIN_ELAPSED_S = 1.0
MAX_ELAPSED_S = 4.0
LF = bytes([10])
CRLF = bytes([13, 10])


def normalized_lines(data):
    normalized = data.replace(CRLF, LF)
    if not normalized.endswith(LF):
        raise SystemExit("FAIL: stdout must end with a newline")
    return normalized.splitlines(keepends=True)


def check_processes():
    expected_lines = normalized_lines((ROOT / "logs" / "normal.txt").read_bytes())
    results = []
    for run_number in (1, 2):
        start = monotonic()
        try:
            result = subprocess.run(
                [sys.executable, str(ROOT / "recovery.py")],
                capture_output=True,
                timeout=5,
            )
        except subprocess.TimeoutExpired:
            raise SystemExit(f"FAIL run {run_number}: process exceeded 5 s")
        elapsed = monotonic() - start

        actual_lines = normalized_lines(result.stdout)
        if actual_lines != expected_lines:
            raise SystemExit(
                f"FAIL run {run_number}: expected {expected_lines!r}, got {actual_lines!r}"
            )
        if result.stderr:
            raise SystemExit(f"FAIL run {run_number}: unexpected stderr {result.stderr!r}")
        if result.returncode != EXPECTED_CODE:
            raise SystemExit(
                f"FAIL run {run_number}: expected exit {EXPECTED_CODE}, got {result.returncode}"
            )
        if not MIN_ELAPSED_S <= elapsed <= MAX_ELAPSED_S:
            raise SystemExit(
                f"FAIL run {run_number}: elapsed {elapsed:.3f} s outside "
                f"[{MIN_ELAPSED_S:.3f}, {MAX_ELAPSED_S:.3f}] s"
            )
        results.append((actual_lines, result.returncode))

    if results[0] != results[1]:
        raise SystemExit("FAIL: repeated runs differ")


def check_in_process_state():
    instrument = Simulator()
    initial = (
        instrument.identified,
        instrument.frequency_hz,
        instrument.triggered,
        list(instrument.commands),
        instrument.replies.qsize(),
    )
    if initial != (True, 1_000_000_000, True, [], 0):
        raise SystemExit(f"FAIL: unexpected initial state {initial!r}")

    stdout = io.StringIO()
    stderr = io.StringIO()
    start = monotonic()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        returncode = read_with_one_recovery(instrument)
    elapsed = monotonic() - start

    expected = (ROOT / "logs" / "normal.txt").read_text(encoding="ascii")
    if stdout.getvalue() != expected:
        raise SystemExit("FAIL: in-process stdout differs from reference log")
    if stderr.getvalue():
        raise SystemExit("FAIL: in-process stderr is not empty")
    if returncode != EXPECTED_CODE:
        raise SystemExit(f"FAIL: in-process return code {returncode}")
    if not MIN_ELAPSED_S <= elapsed <= MAX_ELAPSED_S:
        raise SystemExit(f"FAIL: in-process elapsed {elapsed:.3f} s outside bounds")
    if instrument.commands != [READ_COMMAND, READ_COMMAND]:
        raise SystemExit(f"FAIL: unexpected command sequence {instrument.commands!r}")
    if instrument.read_attempts != 2:
        raise SystemExit(f"FAIL: expected two attempts, got {instrument.read_attempts}")
    if instrument.stale_replies_discarded != 1:
        raise SystemExit("FAIL: exactly one stale reply must be discarded")
    if not instrument.replies.empty():
        raise SystemExit("FAIL: final reply queue is not empty")
    if (instrument.identified, instrument.frequency_hz, instrument.triggered) != (
        True, 1_000_000_000, True
    ):
        raise SystemExit("FAIL: session state changed during recovery")


if __name__ == "__main__":
    check_processes()
    check_in_process_state()
    print("PASS timeout recovery")
