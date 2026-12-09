"""Run one identity query against a local virtual instrument."""

import argparse
from queue import Empty, Queue


IDENTITY = "VirtualBench,VI-001,SIM0001,1.0.0"
REPLY_TIMEOUT_S = 1.0


class Simulator:
    def __init__(self, mode):
        self.mode = mode
        self.replies = Queue()

    def send(self, command):
        if command != "*IDN?":
            raise ValueError(f"Unexpected command: {command!r}")
        if self.mode == "normal":
            self.replies.put_nowait(IDENTITY)


def identify(instrument):
    command = "*IDN?"
    instrument.send(command)
    print(f"TX {command}", flush=True)
    try:
        identity = instrument.replies.get(timeout=REPLY_TIMEOUT_S)
    except Empty:
        print(f"TIMEOUT {command} after {REPLY_TIMEOUT_S:.3f} s")
        return 1
    print(f"RX {identity}")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--mode", choices=("normal", "silent"), default="normal")
    args = parser.parse_args()
    return identify(Simulator(args.mode))


if __name__ == "__main__":
    raise SystemExit(main())
