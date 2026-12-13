"""Demonstrate one timed-out query and one bounded recovery retry."""

from queue import Empty, Queue


READ_COMMAND = "READ?"
READING_VALUE = "0.125 V"
REPLY_TIMEOUT_S = 1.0


class Simulator:
    def __init__(self):
        self.identified = True
        self.frequency_hz = 1_000_000_000
        self.triggered = True
        self.commands = []
        self.replies = Queue()
        self.stale_replies_discarded = 0
        self.read_attempts = 0

    def send(self, command):
        if not self.identified or self.frequency_hz != 1_000_000_000 or not self.triggered:
            raise RuntimeError("Session is not in the required post-trigger state")
        if command != READ_COMMAND:
            raise ValueError(f"Unexpected command: {command!r}")
        self.commands.append(command)
        self.read_attempts += 1
        if self.read_attempts == 1:
            # No reply is available during the first query's timeout window.
            return
        if self.read_attempts == 2:
            self.replies.put_nowait(READING_VALUE)
            return
        raise RuntimeError("More than one retry is not permitted")

    def make_late_reply_available(self):
        # Deterministic model: the first query's reply arrives only after timeout.
        self.replies.put_nowait(READING_VALUE)

    def discard_stale_replies(self):
        discarded = 0
        while True:
            try:
                self.replies.get_nowait()
            except Empty:
                break
            discarded += 1
        self.stale_replies_discarded += discarded
        return discarded


def read_with_one_recovery(instrument):
    command = READ_COMMAND
    instrument.send(command)
    print(f"TX {command}", flush=True)
    try:
        reading = instrument.replies.get(timeout=REPLY_TIMEOUT_S)
    except Empty:
        print(f"TIMEOUT {command} after {REPLY_TIMEOUT_S:.3f} s", flush=True)
        instrument.make_late_reply_available()
        discarded = instrument.discard_stale_replies()
        print(f"RECOVER discarded {discarded} stale reply", flush=True)
        if discarded != 1:
            raise RuntimeError(f"Expected to discard one stale reply, got {discarded}")
        instrument.send(command)
        print(f"TX {command}", flush=True)
        try:
            reading = instrument.replies.get(timeout=REPLY_TIMEOUT_S)
        except Empty as exc:
            raise RuntimeError("The single retry timed out; stopping without another retry") from exc

    if reading != READING_VALUE:
        raise RuntimeError(f"Unexpected reading: {reading!r}")
    print(f"RX {reading}")
    return 0


def main():
    return read_with_one_recovery(Simulator())


if __name__ == "__main__":
    raise SystemExit(main())
