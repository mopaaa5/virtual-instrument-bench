# Tutorial 7 - Error queue

This tutorial demonstrates one small error-queue workflow in an in-process virtual instrument. It begins with the session state inherited from the earlier tutorials and sends exactly three commands.

## Locked scenario

The initial state is:

    identified=True
    frequency_hz=1000000000
    triggered=True
    commands=[]
    errors=0
    replies=0

The client then performs this fixed sequence:

1. CONF:BOGUS 1 is an undefined command header. It produces no direct response and places exactly one simulated error in the error queue.
2. The first SYST:ERR? returns -113,"Undefined header" and removes that error.
3. The second SYST:ERR? returns 0,"No error" because the queue is empty.

The final session state remains identified, configured at 1 GHz, and triggered. Both the error queue and the reply queue are empty.

The error code and queue behavior are simulator conventions for this tutorial. Real instruments use device-specific error codes, queue depth, overflow rules, and clearing semantics. Consult the instrument manual before applying this pattern to real equipment.

## Run locally

Use Python 3 and its standard library:

    python error_queue.py

The process exits with code 0, leaves stderr empty, and prints exactly:

    TX CONF:BOGUS 1
    TX SYST:ERR?
    RX -113,"Undefined header"
    TX SYST:ERR?
    RX 0,"No error"
    STATE identified=True frequency_hz=1000000000 triggered=True errors=0

The reference transcript is logs/normal.txt.

## Check the example

Run:

    python check_error_queue.py

A pass prints PASS error queue and exits with code 0.

The checker starts two fresh processes using the ordinary Python executable and compares stdout byte-for-byte with the fixed reference log. It checks that stderr is empty, the exit code is 0, and both runs are identical. It then runs the same workflow in process and checks the initial state, exact command order, exactly one undefined-header event, both queues empty, and unchanged session state.

The error queue is the only topic in this tutorial. This step does not add *CLS, *ESR?, multiple readings, transport abstraction, real instrument or DUT measurement, timing, randomness, or network access.
