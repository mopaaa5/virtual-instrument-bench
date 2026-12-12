# Tutorial 4 · Single reading

This tutorial starts from the same virtual session after identification, configuration, and triggering have completed. It performs exactly one reading query.

## Locked behavior

The initial simulator state is:

- `identified = True`
- `frequency_hz = 1_000_000_000`
- `triggered = True`
- command list is empty
- reply queue is empty

The client sends `READ?` exactly once. The in-process simulator returns the fixed illustrative value `0.125 V`, meaning a simulated voltage reading. This is not a real instrument measurement or a claim about a DUT.

## Run locally

Use Python 3 and its standard library:

```text
python read.py
```

Exit code: `0`.

Expected stdout:

```text
TX READ?
RX 0.125 V
```

The reference transcript is [logs/normal.txt](logs/normal.txt).

## Check the example

Run:

```text
python check_read.py
```

A pass prints `PASS read` and exits with code `0`.

The checker runs two fresh processes and compares stdout line by line with the reference transcript, including the final newline. It accepts LF and CRLF line endings, requires empty stderr and exit code `0`, and checks that both runs are identical. It then calls the same reading function in process and verifies the initial state, exactly one `READ?` command, a consumed reply queue, the fixed reading value, and unchanged identification, frequency, and trigger state.

This tutorial does not add repeated readings, averaging, re-identification, reconfiguration, retriggering, timeout recovery, or record/replay.
