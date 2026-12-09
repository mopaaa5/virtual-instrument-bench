# Tutorial 1 · One identity query

Send `*IDN?` once and identify a virtual instrument. Run the same client against a silent simulator to see exactly which query timed out. Each invocation starts with an empty reply queue and ends after the result.

## Run locally

From this directory, use Python 3 and its standard library. The commands below use `python` as the Python 3 launcher. Use `python3` or `py -3` if needed.

## Normal run

`python idn.py` selects the default mode. The explicit spelling is `python idn.py --mode normal`. Exit code `0`.

```text
TX *IDN?
RX VirtualBench,VI-001,SIM0001,1.0.0
```

The identity fields are manufacturer `VirtualBench`, model `VI-001`, serial number `SIM0001`, and firmware version `1.0.0`. The simulator supplies all four values. [Identification query field order](https://helpfiles.keysight.com/csg/wcdma/wcdma_conf_ident.html)

## Silent run

`python idn.py --mode silent` selects the silent simulator. Exit code `1`.

```text
TX *IDN?
TIMEOUT *IDN? after 1.000 s
```

## How the two runs work

The client sends the same string to the in-process simulator in both runs. In normal mode the simulator puts the identity in a fresh reply queue before returning. In silent mode it returns with the queue empty. The client writes the TX line and calls `Queue.get(timeout=1.0)` once. A queued identity completes the call immediately. An empty queue at expiry raises `queue.Empty`. The client then reports the command and the configured reply-wait interval and exits. Process startup and scheduling can add to elapsed wall time. [Python queue documentation](https://docs.python.org/3/library/queue.html#queue.Queue.get)

## Check the example

Run `python check_idn.py`. A pass prints `PASS normal and silent` and exits with code `0`.

The checker starts one fresh process per mode. Each process must produce exactly the two ASCII stdout lines shown for its mode, ending with a newline, and leave stderr empty. The checker compares against the reference logs, allowing LF and CRLF line endings. It checks the exit codes and verifies that the silent process ran for at least one second. Its ten-second process limit catches a hung example.

The two reference transcripts are [logs/normal.txt](logs/normal.txt) and [logs/silent.txt](logs/silent.txt).
