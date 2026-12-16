"""Clear one simulated error without resetting the virtual session."""

from queue import Empty, Queue
import sys


INVALID_COMMAND = "CONF:BOGUS 1"
CLEAR_STATUS = "*CLS"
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
        self.cleared_errors = []
        self.cleared_count = 0

    def send(self, command):
        self.commands.append(command)
        if command == INVALID_COMMAND:
            self.errors.put_nowait(UNDEFINED_HEADER)
            self.error_events.append(UNDEFINED_HEADER)
            return
        if command == CLEAR_STATUS:
            while True:
                try:
                    error = self.errors.get_nowait()
                except Empty:
                    break
                self.cleared_errors.append(error)
                self.cleared_count += 1
            return
        if command == ERROR_QUERY:
            try:
                response = self.errors.get_nowait()
            except Empty:
                response = NO_ERROR
            self.replies.put_nowait(response)
            return
        raise ValueError(f"Unexpected command: {command!r}")


def run_clear_status(instrument):
    for command in (INVALID_COMMAND, CLEAR_STATUS, ERROR_QUERY):
        print(f"TX {command}", flush=True)
        instrument.send(command)

    response = instrument.replies.get_nowait()
    print(f"RX {response}", flush=True)
    print(
        f"STATE identified={instrument.identified} "
        f"frequency_hz={instrument.frequency_hz} "
        f"triggered={instrument.triggered} errors={instrument.errors.qsize()}"
    )
    return 0


def main():
    return run_clear_status(Simulator())


if __name__ == "__main__":
    # LF is part of the reference log format on every platform.
    sys.stdout.reconfigure(newline="\n")
    raise SystemExit(main())
