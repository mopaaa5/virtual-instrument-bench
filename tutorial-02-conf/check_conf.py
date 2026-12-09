"""Check the Step 2 configuration write and confirmation."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import subprocess
import sys

from conf import CONFIGURATION_COMMAND, FREQUENCY_HZ, Simulator, configure


ROOT = Path(__file__).resolve().parent
EXPECTED_CODE = 0


def normalized_lines(data):
    normalized = data.replace(b"\r\n", b"\n")
    if not normalized.endswith(b"\n"):
        raise SystemExit("FAIL: stdout must end with a newline")
    return normalized.splitlines(keepends=True)


def check_process():
    expected = (ROOT / "logs" / "normal.txt").read_bytes()
    expected_lines = normalized_lines(expected)
    results = []
    for _ in range(2):
        try:
            result = subprocess.run(
                [sys.executable, str(ROOT / "conf.py")],
                capture_output=True,
                timeout=10,
            )
        except subprocess.TimeoutExpired:
            raise SystemExit("FAIL: process exceeded the 10 s check limit")
        actual_lines = normalized_lines(result.stdout)
        if actual_lines != expected_lines:
            raise SystemExit(
                f"FAIL: expected stdout lines {expected_lines!r}, got {actual_lines!r}"
            )
        if result.stderr:
            raise SystemExit(f"FAIL: unexpected stderr {result.stderr!r}")
        if result.returncode != EXPECTED_CODE:
            raise SystemExit(
                f"FAIL: expected exit {EXPECTED_CODE}, got {result.returncode}"
            )
        results.append((actual_lines, result.returncode))
    if results[0] != results[1]:
        raise SystemExit("FAIL: repeated runs differ")


def check_final_state():
    instrument = Simulator(identified=True)
    captured_stdout = io.StringIO()
    captured_stderr = io.StringIO()
    with redirect_stdout(captured_stdout), redirect_stderr(captured_stderr):
        returncode = configure(instrument)
    if returncode != EXPECTED_CODE:
        raise SystemExit(f"FAIL: in-process return code {returncode}")
    if captured_stderr.getvalue():
        raise SystemExit("FAIL: in-process stderr is not empty")
    expected_stdout = (ROOT / "logs" / "normal.txt").read_text(encoding="ascii")
    if captured_stdout.getvalue() != expected_stdout:
        raise SystemExit("FAIL: in-process stdout differs from the reference log")
    if instrument.commands != [CONFIGURATION_COMMAND]:
        raise SystemExit(f"FAIL: commands were {instrument.commands!r}")
    if instrument.frequency_hz != FREQUENCY_HZ:
        raise SystemExit(
            f"FAIL: expected frequency_hz={FREQUENCY_HZ}, got {instrument.frequency_hz!r}"
        )
    if not instrument.replies.empty():
        raise SystemExit("FAIL: reply queue was not consumed")


if __name__ == "__main__":
    check_process()
    check_final_state()
    print("PASS configuration write")
