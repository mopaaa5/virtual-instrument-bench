"""Perform one fixed illustrative reading on a local virtual instrument."""

from queue import Queue


READ_COMMAND = "READ?"
READING_VALUE = "0.125 V"


class Simulator:
    def __init__(self):
        self.identified = True
        self.frequency_hz = 1_000_000_000
        self.triggered = True
        self.commands = []
        self.replies = Queue()

    def send(self, command):
        if not self.identified:
            raise RuntimeError("Identification must be complete before reading")
        if self.frequency_hz != 1_000_000_000:
            raise RuntimeError("The configured frequency must remain 1 GHz")
        if not self.triggered:
            raise RuntimeError("The session must be triggered before reading")
        if command != READ_COMMAND:
            raise ValueError(f"Unexpected command: {command!r}")
        self.commands.append(command)
        self.replies.put_nowait(READING_VALUE)


def read_once(instrument):
    command = READ_COMMAND
    instrument.send(command)
    print(f"TX {command}", flush=True)
    reading = instrument.replies.get_nowait()
    if reading != READING_VALUE:
        raise RuntimeError(f"Unexpected reading: {reading!r}")
    print(f"RX {reading}")
    return 0


def main():
    instrument = Simulator()
    return read_once(instrument)


if __name__ == "__main__":
    raise SystemExit(main())
