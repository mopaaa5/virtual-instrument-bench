# Tutorial 6 · Deterministic record and replay

This tutorial records four fixed command/response exchanges from an in-process virtual instrument, writes a deterministic JSON Lines transcript, then replays that transcript against a fresh simulator and checks every response exactly.

## Scope and limitations

- Python 3 standard library only.
- No real transport: no socket, serial port, or VISA.
- One simulator session and four exchanges only.
- No wall-clock timestamps, timing/delay replay, binary payloads, multiple sessions, or compression.
- `0.125 V` is a fixed illustrative simulated reading, not a real instrument measurement.
- Replay verifies only the command/response sequence and the simulator state represented by this example. It does not guarantee real-instrument timing, state side effects, buffering behavior, or transport semantics.

## Transcript format

`transcript.jsonl` is UTF-8 JSON Lines: exactly one JSON object per exchange, in order. Each object has exactly two string fields:

- `tx`: command sent by the client.
- `rx`: expected response.

There are no timestamps, generated identifiers, or other nondeterministic fields. The four exchanges are:

1. `*IDN?` → `VirtualBench,VI-001,SIM0001,1.0.0`
2. `CONF:FREQ 1.000e9` → `OK`
3. `*TRG` → `OK`
4. `READ?` → `0.125 V`

## Run locally

Use Python 3 and its standard library:

```text
python record_replay.py
```

The default run records the four exchanges to `transcript.jsonl`, creates a fresh simulator, replays the transcript against it, and verifies each response.

Exit code: `0`. Exact stdout:

```text
RECORD exchanges=4
REPLAY exchanges=4
STATE identified=True frequency_hz=1000000000 triggered=True
PASS record replay
```

stderr is empty. The reference output is [logs/normal.txt](logs/normal.txt).

To replay an existing transcript without rewriting it:

```text
python record_replay.py --replay-only --transcript transcript.jsonl
```

A mismatch exits nonzero and identifies the one-based exchange number. For example, if the third response differs, the error includes `exchange 3`.

## Check the example

Run:

```text
python check_record_replay.py
```

A pass prints `PASS record replay` and exits with code `0`.

The checker:
- runs the default program in two fresh processes;
- compares stdout byte-for-byte with the reference log, including the final newline;
- requires empty stderr and exit code `0`, and checks both runs are identical;
- copies the transcript to a temporary directory, changes one `rx` value, and runs replay-only against that copy;
- requires the tampered replay to fail nonzero and identify the mismatching exchange;
- confirms the repository transcript bytes were not modified; and
- independently checks the successful replay's final simulator state.

The transcript is a deterministic protocol fixture, not a recording of physical instrument traffic.
