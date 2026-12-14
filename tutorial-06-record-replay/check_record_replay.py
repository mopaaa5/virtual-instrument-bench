"""Accept the deterministic record/replay example and tamper detection."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile

from record_replay import (
    EXPECTED_EXCHANGES,
    FREQUENCY_HZ,
    Simulator,
    final_state_is_valid,
    load_transcript,
    replay,
)

ROOT = Path(__file__).resolve().parent


def check_two_processes():
    expected = (ROOT / "logs" / "normal.txt").read_bytes()
    results = []
    for run_number in (1, 2):
        try:
            result = subprocess.run(
                [sys.executable, str(ROOT / "record_replay.py")],
                cwd=ROOT, capture_output=True, timeout=10,
            )
        except subprocess.TimeoutExpired:
            raise SystemExit("FAIL: record/replay process exceeded 10 s")
        if result.stdout != expected:
            raise SystemExit(
                f"FAIL run {run_number}: stdout differs from reference log: "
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
        raise SystemExit("FAIL: independent process results differ")


def check_tamper_detection():
    original_path = ROOT / "transcript.jsonl"
    original_bytes = original_path.read_bytes()
    rows = [json.loads(line) for line in original_bytes.decode("utf-8").splitlines()]
    rows[1]["rx"] = "NOT-OK"
    tampered_bytes = "".join(
        json.dumps(row, ensure_ascii=True, separators=(",", ":")) + "\n"
        for row in rows
    ).encode("utf-8")

    with tempfile.TemporaryDirectory() as directory:
        copied_path = Path(directory) / "transcript-tampered.jsonl"
        copied_path.write_bytes(tampered_bytes)
        result = subprocess.run(
            [sys.executable, str(ROOT / "record_replay.py"),
             "--replay-only", "--transcript", str(copied_path)],
            cwd=ROOT, capture_output=True, timeout=10,
        )
        if result.returncode == 0:
            raise SystemExit("FAIL: tampered transcript unexpectedly succeeded")
        if b"exchange 2" not in result.stderr:
            raise SystemExit(
                "FAIL: tamper error did not identify exchange 2: "
                f"{result.stderr!r}"
            )
        if result.stdout:
            raise SystemExit(
                f"FAIL: tampered replay unexpectedly printed stdout {result.stdout!r}"
            )

    if original_path.read_bytes() != original_bytes:
        raise SystemExit("FAIL: repository transcript was modified")


def check_final_state():
    instrument = Simulator()
    transcript = load_transcript(ROOT / "transcript.jsonl")
    if transcript != list(EXPECTED_EXCHANGES):
        raise SystemExit("FAIL: transcript content differs from fixed exchanges")
    replayed = replay(instrument, transcript)
    if replayed != 4:
        raise SystemExit(f"FAIL: expected 4 replayed exchanges, got {replayed}")
    if instrument.commands != [item[0] for item in EXPECTED_EXCHANGES]:
        raise SystemExit(f"FAIL: command order differs: {instrument.commands!r}")
    if not final_state_is_valid(instrument):
        raise SystemExit("FAIL: final simulator state is incorrect")
    if instrument.frequency_hz != FREQUENCY_HZ:
        raise SystemExit("FAIL: frequency state is incorrect")


if __name__ == "__main__":
    check_two_processes()
    check_tamper_detection()
    check_final_state()
    print("PASS record replay")
