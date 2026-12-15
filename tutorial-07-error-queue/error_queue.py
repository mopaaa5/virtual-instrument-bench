"""Query a local virtual instrument's simulated error queue."""

from queue import Empty, Queue


INVALID_COMMAND = "CONF:BOGUS 1"
ERROR_QUERY = "SYST:ERR?"
UNDEFINED_HEADER = '-113,"Undefined header"'
NO_ERROR = '0,"No error"'


class Simulator:
    def __init__(self):
        self.identified = True
        self.frequency_hz = 1_000_000_000
        self.triggered = True
        self.commands = []
        self.replies = Queue()
        self.errors = Queue()
        self.error_events = []

    def send(self, command):
        self.commands.append(command)
        if command == INVALID_COMMAND:
            self.errors.put_nowait(UNDEFINED_HEADER)
            self.error_events.append(UNDEFINED_HEADER)
            return
        if command == ERROR_QUERY:
            try:
                response = self.errors.get_nowait()
            except Empty:
                response = NO_ERROR
            self.replies.put_nowait(response)
            return
        raise ValueError(f"Unexpected command: {command!r}")


def run_error_queue(instrument):
    instrument.send(INVALID_COMMAND)
    print(f"TX {INVALID_COMMAND}", flush=True)

    for _ in range(2):
        instrument.send(ERROR_QUERY)
        print(f"TX {ERROR_QUERY}", flush=True)
        response = instrument.replies.get_nowait()
        print(f"RX {response}", flush=True)

    print(
        "STATE identified=True frequency_hz=1000000000 "
        f"triggered=True errors={instrument.errors.qsize()}"
    )
    return 0


def main():
    return run_error_queue(Simulator())


if __name__ == "__main__":
    raise SystemExit(main())
