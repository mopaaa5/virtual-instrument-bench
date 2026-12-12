"""Check the Step 4 single-reading operation."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import subprocess
import sys

from read import READ_COMMAND, READING_VALUE, Simulator, read_once


ROOT = Path(__file__).resolve().parent
EXPECTED_CODE = 0
LF = bytes([10])
CRLF = bytes([13, 10])


def normalized_lines(data):
    normalized = data.replace(CRLF, LF)
    if not normalized.endswith(LF):
        raise SystemExit("FAIL: stdout must end with a newline")
    return normalized.splitlines(keepends=True)


def check_processes():
    expected_lines = normalized_lines(
        (ROOT / "logs" / "normal.txt").read_bytes()
    )
    results = []

    for run_number in (1, 2):
        try:
            result = subprocess.run(
                [sys.executable, str(ROOT / "read.py")],
                capture_output=True,
                timeout=10,
            )
        except subprocess.TimeoutExpired:
            raise SystemExit("FAIL: process exceeded the 10 s check limit")

        actual_lines = normalized_lines(result.stdout)
        if actual_lines != expected_lines:
            raise SystemExit(
                f"FAIL run {run_number}: expected {expected_lines!r}, "
                f"got {actual_lines!r}"
            )
        if result.stderr:
            raise SystemExit(
                f"FAIL run {run_number}: unexpected stderr {result.stderr!r}"
            )
        if result.returncode != EXPECTED_CODE:
            raise SystemExit(
                f"FAIL run {run_number}: expected exit {EXPECTED_CODE}, "
                f"got {result.returncode}"
            )
        results.append((actual_lines, result.returncode))

    if results[0] != results[1]:
        raise SystemExit("FAIL: repeated runs differ")


def check_in_process_state():
    instrument = Simulator()
    initial_state = (
        instrument.identified,
        instrument.frequency_hz,
        instrument.triggered,
        list(instrument.commands),
        instrument.replies.qsize(),
    )
    expected_initial = (True, 1_000_000_000, True, [], 0)
    if initial_state != expected_initial:
        raise SystemExit(f"FAIL: unexpected initial state {initial_state!r}")

    captured_stdout = io.StringIO()
    captured_stderr = io.StringIO()
    with redirect_stdout(captured_stdout), redirect_stderr(captured_stderr):
        returncode = read_once(instrument)

    if returncode != EXPECTED_CODE:
        raise SystemExit(f"FAIL: in-process return code {returncode}")
    if captured_stderr.getvalue():
        raise SystemExit("FAIL: in-process stderr is not empty")

    expected_stdout = (ROOT / "logs" / "normal.txt").read_text(encoding="ascii")
    if captured_stdout.getvalue() != expected_stdout:
        raise SystemExit("FAIL: in-process stdout differs from reference log")
    if instrument.commands != [READ_COMMAND]:
        raise SystemExit(f"FAIL: commands were {instrument.commands!r}")
    if not instrument.replies.empty():
        raise SystemExit("FAIL: reply queue was not consumed")
    if instrument.identified is not True:
        raise SystemExit("FAIL: identified state changed")
    if instrument.frequency_hz != 1_000_000_000:
        raise SystemExit("FAIL: frequency_hz changed")
    if instrument.triggered is not True:
        raise SystemExit("FAIL: triggered state changed")
    if READING_VALUE != "0.125 V":
        raise SystemExit("FAIL: fixed illustrative reading changed")


if __name__ == "__main__":
    check_processes()
    check_in_process_state()
    print("PASS read")
