# Tutorial 2 · Single configuration-item write confirmation

This tutorial starts from a virtual session whose identification step is already complete. It sends exactly one configuration command, stores the configured frequency in the simulator, and receives one fixed confirmation.

## Locked specification

The client sends:

```text
CONF:FREQ 1.000e9
```

The simulator stores the value as `frequency_hz = 1_000_000_000` and returns `OK`. The normal run exits with code `0`. This tutorial has one normal fixed-behavior path.

The identification query, triggering, acquisition readings, timeout recovery, and record/replay are outside this step.

## Run locally

From this directory, use Python 3 and its standard library.

```text
python conf.py
```

Exit code: `0`.

```text
TX CONF:FREQ 1.000e9
RX OK
```

The reference transcript is [logs/normal.txt](logs/normal.txt).

## How the run works

`conf.py` creates a simulator with identification already complete. The client sends `CONF:FREQ 1.000e9` exactly once. The simulator stores the integer value `1_000_000_000`, places `OK` in its in-process reply queue, and the client consumes that confirmation. The client prints the two fixed transcript lines and exits with code `0`.

## Check the example

Run:

```text
python check_conf.py
```

A pass prints `PASS configuration write` and exits with code `0`.

The checker launches two fresh processes and compares stdout line by line with the reference log, including the final newline. It checks that stderr is empty, the exit code is `0`, and both process runs are identical. It also invokes the same configuration function in process to check that exactly one command was sent, the reply was consumed, and the final simulator state is `frequency_hz = 1_000_000_000`.
