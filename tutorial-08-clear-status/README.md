# Tutorial 8 - Clear status

This tutorial clears one deliberately injected error with `*CLS`. It preserves the virtual session's configuration and trigger state. The implementation uses Python 3 and its standard library, with an in-process simulator and separate `queue.Queue` instances for errors and replies.

## Locked scenario

The initial state represents the completed earlier steps. Creating this fixture does not resend identification, configuration, or trigger commands.

```text
identified=True
frequency_hz=1000000000
triggered=True
commands=[]
errors=0
replies=0
error_events=[]
cleared_errors=[]
cleared_count=0
```

The client sends exactly three commands, once each, in this order.

| Command | Simulator behavior | Direct response |
| --- | --- | --- |
| `CONF:BOGUS 1` | Enqueue exactly one `-113,"Undefined header"` error | None |
| `*CLS` | Remove that error from the error queue | None |
| `SYST:ERR?` | Query the now-empty error queue | `0,"No error"` |

Both queues are empty after the client consumes the final reply. `identified`, `frequency_hz`, and `triggered` retain their initial values throughout the three commands.

The simulator retains `error_events == ['-113,"Undefined header"']` as test evidence. `cleared_errors` records the values actually removed by `*CLS` and must end with that same single error. The `cleared_count` increases only after an error has actually been removed, ending at `1`. These attributes are host-side test evidence, not simulated SCPI status registers or a record/replay feature. Clearing the error queue does not erase this evidence.

## Run locally

From this directory, run:

```sh
python clear_status.py
```

The process exits with code `0`, leaves stderr empty, and prints exactly five lines:

```text
TX CONF:BOGUS 1
TX *CLS
TX SYST:ERR?
RX 0,"No error"
STATE identified=True frequency_hz=1000000000 triggered=True errors=0
```

The reference is `logs/normal.txt`. Its byte format is ASCII with LF line endings, including one final LF. The entry point sets stdout's newline policy to LF for exact comparison across platforms. The `STATE` line is formatted from the actual simulator fields.

## Check the example

```sh
python check_clear_status.py
```

A pass prints exactly `PASS clear status` followed by LF, leaves stderr empty, and exits `0`. A failed check exits nonzero with a diagnostic.

The checker performs these checks:

1. Read the reference as bytes and compare it to an independent fixed transcript, including the final newline.
2. Run two fresh processes with `[sys.executable, str(ROOT / "clear_status.py")]`. Compare each stdout byte-for-byte with the reference, require empty stderr and exit `0`, and compare both results. A 10-second subprocess limit only guards against a hung check; it is not simulator timing.
3. Call the same `run_clear_status()` function in process. Check the initial state, exact three-command list, stdout, stderr, return code, final state, and both queues empty.
4. Observe the simulator immediately after each command without modifying its queues. Require `(errors, replies, cleared_count)` to be `(1, 0, 0)`, then `(0, 0, 1)`, then `(0, 1, 1)`. After the client reads the reply, the reply queue must be empty. Require exactly one recorded undefined-header event, the same error value actually removed by `*CLS`, and unchanged session state at every observation.
5. In a separate test fixture, place one pending reply in the reply queue and call `*CLS` with an empty error queue. Require the reply to be preserved, the cleared count to stay zero, and the session state to remain unchanged. This auxiliary check adds no commands or lines to the tutorial's normal run and does not simulate a delayed arrival.

The intermediate observations matter: an empty final error queue alone cannot prove that an error was queued or that `*CLS` removed it.

## Meaning and limits

These exact error strings and queue behaviors are simulator conventions. This step models only the error-queue part of clear status. It does not implement event registers or the full SCPI status system.

`*CLS` clears status structures; `*RST` resets device functions to defined defaults. They serve different purposes. In this simulator, `*CLS` preserves the three session fields above. Real instruments define their own clearing scope and reset behavior, so consult the instrument's programming manual. See [Keysight's common-command descriptions](https://helpfiles.keysight.com/IO_Libraries_Suite/English/IOLS_Windows/Interactive_IO/Content/Command_Query.htm).

In this simulator, `*CLS` never consumes the reply queue. This local contract must not be generalized into a claim that all real instruments preserve every output queue under all circumstances. For example, the [Keysight PV8900 guide, page 200](https://www.keysight.com/cg/en/assets/9018-70075/service-manuals/9018-70075.pdf#page=200) documents conditional output-queue clearing when `*CLS` immediately follows a program-message terminator. This tutorial provides no guarantee of late-response disposal or transport resynchronization, and adds no timeout-recovery mechanism to Tutorial 5.

Clearing a real error queue discards diagnostic information. Here the single injected error is known in advance, so deliberately discarding it is the exercise. This is not a recommendation to clear unexplained errors before investigating them.

This step does not add `*RST`, `*ESR?`, `*STB?`, identification/configuration/trigger replay, readings, averaging, transport abstraction, queue-depth or overflow rules, record/replay, real instrument or DUT measurements, sockets, serial links, VISA, timing, randomness, or network access.

## Files

- `README.md`
- `clear_status.py`
- `check_clear_status.py`
- `logs/normal.txt`
