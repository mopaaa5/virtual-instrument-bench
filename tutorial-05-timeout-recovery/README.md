# Tutorial 5 · Bounded timeout recovery

This tutorial starts from the completed Step 4 session state: identification is complete, the frequency is configured to 1 GHz, and triggering is complete. It demonstrates one timed-out reading query, a simulator-defined stale-reply discard, and exactly one retry.

## Locked behavior

Initial state:

- `identified = True`
- `frequency_hz = 1_000_000_000`
- `triggered = True`
- command list and reply queue are empty

The client sends `READ?` once and waits up to `1.000 s`. The simulator deliberately provides no reply during that wait. At the timeout boundary, the simulator makes one stale reply (`0.125 V`) available to model a reply arriving too late. Recovery discards that one stale reply before the client retries `READ?` exactly once. The retry receives the fixed illustrative reading `0.125 V`.

Expected stdout, including the final newline:

```text
TX READ?
TIMEOUT READ? after 1.000 s
RECOVER discarded 1 stale reply
TX READ?
RX 0.125 V
```

The reading is simulated and does not represent a real instrument or DUT measurement.

## Recovery boundary and limitations

The stale-reply injection and `discard_stale_replies()` operation are deterministic simulator conventions. They demonstrate the important ordering rule: do not issue the retry until the old query's response has been removed from the response queue. They do not claim that every real SCPI instrument, VISA backend, serial adapter, or transport supports a universal queue-flush operation with these semantics.

`*CLS` is intentionally not used: it clears instrument status structures and is not a universal transport/query-response resynchronization command. The tutorial does not model a real late asynchronous response, transport-specific device clear, session close/reopen, or a second timeout. If the one retry also timed out, this tutorial's policy would be to stop and report failure rather than retry again; that failure path is not demonstrated here.

## Run locally

Use Python 3 and its standard library:

```text
python recovery.py
```

Successful recovery exits with code `0`.

## Check the example

Run:

```text
python check_recovery.py
```

A pass prints `PASS timeout recovery` and exits with code `0`.

The checker starts two fresh processes, compares stdout byte-for-byte with `logs/normal.txt` (accepting LF or CRLF), checks empty stderr and exit code `0`, requires each process to take at least `1.000 s` and no more than `4.000 s`, and confirms both runs are identical. It also exercises the same recovery function in process and checks the initial state, exactly two `READ?` commands, no other commands, one stale reply discarded, an empty final reply queue, and unchanged identification, frequency, and trigger state.

This step does not add record/replay, real sockets or serial/VISA transport, repeated readings or averaging, unlimited retries, or reimplementation of Steps 1–4.
