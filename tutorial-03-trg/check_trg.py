"""Verify the trigger transcript and the state of the same virtual session."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import subprocess
import sys

from trg import Simulator, trigger


ROOT = Path(__file__).resolve().parent
EXPECTED_HZ = 1_000_000_000


def lines(data):
    return data.replace(b"\r\n", b"\n").splitlines(keepends=True)


def check_processes(expected):
    previous = None
    for run in (1, 2):
        try:
            result = subprocess.run(
                [sys.executable, str(ROOT / "trg.py")],
                capture_output=True,
                timeout=10,
            )
        except subprocess.TimeoutExpired:
            raise SystemExit(f"FAIL run {run}: process exceeded 10 s")
        actual = lines(result.stdout)
        if actual != expected:
            raise SystemExit(f"FAIL run {run}: expected {expected!r}, got {actual!r}")
        if result.stderr:
            raise SystemExit(f"FAIL run {run}: stderr {result.stderr!r}")
        if result.returncode != 0:
            raise SystemExit(f"FAIL run {run}: exit code {result.returncode}")
        if previous is not None and result.stdout != previous:
            raise SystemExit("FAIL: repeated runs produced different stdout")
        previous = result.stdout


def check_session(expected):
    instrument = Simulator()
    if instrument.identified is not True or instrument.frequency_hz != EXPECTED_HZ:
        raise SystemExit("FAIL: expected an identified session configured for 1 GHz")
    if instrument.triggered is not False:
        raise SystemExit("FAIL: triggered must start as False")
    if instrument.commands or not instrument.replies.empty():
        raise SystemExit("FAIL: expected an empty command list and reply queue")

    stdout = io.StringIO()
    stderr = io.StringIO()
    with redirect_stdout(stdout), redirect_stderr(stderr):
        code = trigger(instrument)

    if code != 0 or stderr.getvalue() or lines(stdout.getvalue().encode()) != expected:
        raise SystemExit("FAIL: unexpected in-process return code or output")
    if instrument.commands != ["*TRG"]:
        raise SystemExit(f"FAIL: expected one *TRG, got {instrument.commands!r}")
    if not instrument.replies.empty():
        raise SystemExit("FAIL: unconsumed reply")
    if instrument.triggered is not True:
        raise SystemExit("FAIL: triggered must end as True")
    if instrument.frequency_hz != EXPECTED_HZ:
        raise SystemExit(f"FAIL: frequency_hz changed to {instrument.frequency_hz!r}")


if __name__ == "__main__":
    reference = lines((ROOT / "logs" / "normal.txt").read_bytes())
    if reference != [b"TX *TRG\n", b"RX OK\n"]:
        raise SystemExit("FAIL: expected two newline-terminated lines in logs/normal.txt")
    check_processes(reference)
    check_session(reference)
    print("PASS trigger")
