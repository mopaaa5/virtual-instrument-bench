"""Check the two Step 1 runs against their reference logs."""

from pathlib import Path
import subprocess
import sys
from time import monotonic


ROOT = Path(__file__).resolve().parent


def check(mode, arguments, expected_code):
    expected = (ROOT / "logs" / (mode + ".txt")).read_text(encoding="ascii")
    start = monotonic()
    try:
        result = subprocess.run(
            [sys.executable, str(ROOT / "idn.py"), *arguments],
            capture_output=True,
            timeout=10,
        )
    except subprocess.TimeoutExpired:
        raise SystemExit(f"FAIL {mode}: process exceeded the 10 s check limit")
    elapsed = monotonic() - start
    stdout = result.stdout.replace(b"\r\n", b"\n")
    if stdout != expected.encode("ascii"):
        raise SystemExit(f"FAIL {mode}: expected {expected!r}, got {stdout!r}")
    if result.stderr:
        raise SystemExit(f"FAIL {mode}: unexpected stderr {result.stderr!r}")
    if result.returncode != expected_code:
        raise SystemExit(f"FAIL {mode}: expected exit {expected_code}, got {result.returncode}")
    if mode == "silent" and elapsed < 1.0:
        raise SystemExit(f"FAIL silent: process exited early after {elapsed:.3f} s")


if __name__ == "__main__":
    check("normal", [], 0)
    check("silent", ["--mode", "silent"], 1)
    print("PASS normal and silent")
