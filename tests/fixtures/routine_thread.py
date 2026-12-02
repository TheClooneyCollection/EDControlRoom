"""A deferred thread boundary: tests explicitly run or join the routine."""


class QueuedThread:
    def __init__(self, fn):
        self.fn = fn
        self.finished = False
        self.timeouts = []

    def run(self):
        if not self.finished:
            self.finished = True
            self.fn()

    def join(self, timeout=None):
        self.timeouts.append(timeout)
        self.run()
