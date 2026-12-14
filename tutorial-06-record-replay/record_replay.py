"""Record four fixed exchanges and replay them against a fresh simulator."""

import argparse
import json
from pathlib import Path
import sys

IDENTITY = "VirtualBench,VI-001,SIM0001,1.0.0"
FREQUENCY_HZ = 1_000_000_000
READING = "0.125 V"
EXPECTED_EXCHANGES = (
    ("*IDN?", IDENTITY),
    ("CONF:FREQ 1.000e9", "OK"),
    ("*TRG", "OK"),
    ("READ?", READING),
)


class Simulator:
    def __init__(self):
        self.identified = False
        self.frequency_hz = None
        self.triggered = False
        self.commands = []

    def exchange(self, command):
        self.commands.append(command)
        if command == "*IDN?":
            self.identified = True
            return IDENTITY
        if command == "CONF:FREQ 1.000e9":
            if not self.identified:
                raise RuntimeError("configuration requires identification")
            self.frequency_hz = FREQUENCY_HZ
            return "OK"
        if command == "*TRG":
            if not self.identified or self.frequency_hz != FREQUENCY_HZ:
                raise RuntimeError("trigger requires identified 1 GHz session")
            self.triggered = True
            return "OK"
        if command == "READ?":
            if not self.triggered:
                raise RuntimeError("reading requires a triggered session")
            return READING
        raise RuntimeError(f"unsupported command: {command!r}")


def encode_transcript(exchanges):
    return "".join(
        json.dumps({"tx": command, "rx": response}, ensure_ascii=True,
                   separators=(",", ":")) + "\n"
        for command, response in exchanges
    )


def record(instrument):
    exchanges = []
    for command, _expected in EXPECTED_EXCHANGES:
        exchanges.append((command, instrument.exchange(command)))
    return exchanges


def load_transcript(path):
    exchanges = []
    with path.open("r", encoding="utf-8", newline="") as stream:
        for line_number, line in enumerate(stream, start=1):
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                raise RuntimeError(
                    f"transcript line {line_number} is invalid JSON: {exc.msg}"
                ) from exc
            if (not isinstance(item, dict) or set(item) != {"tx", "rx"}
                    or not isinstance(item["tx"], str)
                    or not isinstance(item["rx"], str)):
                raise RuntimeError(
                    f"transcript line {line_number} must contain string tx and rx"
                )
            exchanges.append((item["tx"], item["rx"]))
    return exchanges


def replay(instrument, transcript):
    for index, (command, expected_response) in enumerate(transcript, start=1):
        actual_response = instrument.exchange(command)
        if actual_response != expected_response:
            raise RuntimeError(
                f"exchange {index} response mismatch: "
                f"expected {expected_response!r}, got {actual_response!r}"
            )
    return len(transcript)


def final_state_is_valid(instrument):
    return (instrument.identified is True
            and instrument.frequency_hz == FREQUENCY_HZ
            and instrument.triggered is True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--transcript", type=Path,
        default=Path(__file__).resolve().with_name("transcript.jsonl"),
    )
    parser.add_argument("--replay-only", action="store_true")
    args = parser.parse_args(argv)

    if args.replay_only:
        transcript = load_transcript(args.transcript)
        instrument = Simulator()
        replay(instrument, transcript)
        if not final_state_is_valid(instrument):
            raise RuntimeError("replay completed with unexpected simulator state")
        return 0

    recorder = Simulator()
    exchanges = record(recorder)
    if exchanges != list(EXPECTED_EXCHANGES):
        raise RuntimeError("recorded exchanges differ from the fixed scenario")
    args.transcript.write_text(
        encode_transcript(exchanges), encoding="utf-8", newline=""
    )
    print(f"RECORD exchanges={len(exchanges)}")

    replay_instrument = Simulator()
    transcript = load_transcript(args.transcript)
    replayed = replay(replay_instrument, transcript)
    if not final_state_is_valid(replay_instrument):
        raise RuntimeError("replay completed with unexpected simulator state")
    print(f"REPLAY exchanges={replayed}")
    print("STATE identified=True frequency_hz=1000000000 triggered=True")
    print("PASS record replay")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except RuntimeError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        raise SystemExit(1)
