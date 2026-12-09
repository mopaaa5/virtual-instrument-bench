"""Write one configuration item to a local virtual instrument."""

from queue import Queue


CONFIGURATION_COMMAND = "CONF:FREQ 1.000e9"
FREQUENCY_HZ = 1_000_000_000
CONFIRMATION = "OK"


class Simulator:
    def __init__(self, identified):
        self.identified = identified
        self.frequency_hz = None
        self.commands = []
        self.replies = Queue()

    def send(self, command):
        if not self.identified:
            raise RuntimeError("Identification must be complete before configuration")
        if command != CONFIGURATION_COMMAND:
            raise ValueError(f"Unexpected command: {command!r}")
        self.commands.append(command)
        self.frequency_hz = FREQUENCY_HZ
        self.replies.put_nowait(CONFIRMATION)


def configure(instrument):
    command = CONFIGURATION_COMMAND
    instrument.send(command)
    print(f"TX {command}", flush=True)
    confirmation = instrument.replies.get_nowait()
    if confirmation != CONFIRMATION:
        raise RuntimeError(f"Unexpected confirmation: {confirmation!r}")
    print(f"RX {confirmation}")
    return 0


def main():
    instrument = Simulator(identified=True)
    return configure(instrument)


if __name__ == "__main__":
    raise SystemExit(main())
