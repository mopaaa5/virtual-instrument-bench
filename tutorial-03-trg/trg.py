"""Send one trigger to an identified, configured virtual instrument."""

from queue import Queue


TRIGGER_COMMAND = "*TRG"
FREQUENCY_HZ = 1_000_000_000
CONFIRMATION = "OK"


class Simulator:
    def __init__(self, identified=True, frequency_hz=FREQUENCY_HZ):
        self.identified = identified
        self.frequency_hz = frequency_hz
        self.triggered = False
        self.commands = []
        self.replies = Queue()

    def send(self, command):
        if not self.identified or self.frequency_hz != FREQUENCY_HZ:
            raise RuntimeError("Trigger requires identification and a 1 GHz configuration")
        if command != TRIGGER_COMMAND:
            raise ValueError(f"Unexpected command: {command!r}")
        self.commands.append(command)
        self.triggered = True
        self.replies.put_nowait(CONFIRMATION)


def trigger(instrument):
    instrument.send(TRIGGER_COMMAND)
    print(f"TX {TRIGGER_COMMAND}", flush=True)
    confirmation = instrument.replies.get_nowait()
    if confirmation != CONFIRMATION:
        raise RuntimeError(f"Unexpected confirmation: {confirmation!r}")
    print(f"RX {confirmation}")
    return 0


def main():
    return trigger(Simulator())


if __name__ == "__main__":
    raise SystemExit(main())
