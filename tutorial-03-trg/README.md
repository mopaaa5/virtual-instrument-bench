# Tutorial 3 · Single trigger confirmation

Send `*TRG` once to a virtual instrument already configured for 1 GHz. The simulator sets `triggered` to `True` and returns `OK` as this tutorial's fixed acknowledgment.

## Starting state

Each run starts with one in-process simulator. Its initial state represents the session after identification and configuration. The client sends only the trigger command.

| Session field | Before sending `*TRG` | After receiving `OK` |
| --- | --- | --- |
| `identified` | `True` | `True` |
| `frequency_hz` | `1_000_000_000` | `1_000_000_000` |
| `triggered` | `False` | `True` |

## Run locally

From this directory, run the example with Python 3 and its standard library.

```sh
python trg.py
```

The process exits with code `0`, leaves stderr empty and writes exactly two lines to stdout.

```text
TX *TRG
RX OK
```

The simulator updates the flag before placing one `OK` in its `queue.Queue`. The client takes the reply from that queue and checks its value before printing the second line.

## Check the example

```sh
python check_trg.py
```

The checker starts two fresh processes. It compares each run line by line with [logs/normal.txt](logs/normal.txt), including the final newline. It accepts LF and CRLF, checks for empty stderr and exit code `0`, and compares both runs for identical output.

The checker then calls the same trigger function in process. It checks the starting state and verifies on the same simulator that the command list contains only one `*TRG`, the reply queue is empty, the flag is now `True`, and the frequency is still 1 GHz.

A successful check exits with code `0` and prints one line.

```text
PASS trigger
```
