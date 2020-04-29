import threading
from multiprocessing.queues import Empty


class Handler:
    """
    Handler class to be used with the QueueListener.
    Override the process method in a subclass
    """

    def __init__(self):
        self._lock = threading.RLock()

    def _acquire(self):
        if self._lock:
            self._lock.acquire()

    def _release(self):
        if self._lock:
            self._lock.release()

    def process(self, item):
        """
        Override in subclass
        """
        raise NotImplementedError("Process must be implemented by subclasses")

    def handle(self, item):
        """
        Called by the QueueListener
        """
        self._acquire()
        try:
            self.process(item)
        finally:
            self._release()


class QueueListener:
    """
    Similar to the logging queue handler from the standard library.
    This class implements an internal threaded listener which watches
    for items being added to a queue, removes them and processes them
    using the user supplied list of handlers.
    """
    _sentinel = None

    def __init__(self, queue, *handlers):
        """
        Initialise an instance with the specified queue and
        handlers.
        """
        self.queue = queue
        self.handlers = handlers
        self._thread = None

    def __enter__(self):
        self.start()
        return self

    def __exit__(self, *args):
        self.stop()

    def dequeue(self, block):
        """
        Dequeue an item and return it, optionally blocking.

        The base implementation uses get. You may want to override this method
        if you want to use timeouts or work with custom queue implementations.
        """
        return self.queue.get(block)

    def start(self):
        """
        Start the listener.

        This starts up a background thread to monitor the queue for
        items to process.
        """
        self._thread = t = threading.Thread(target=self._monitor, name="QueueListenerThread")
        t.daemon = True
        t.start()

    def prepare(self, item):
        """
        Prepare an item for handling.

        This method just returns the passed-in item. You may want to
        override this method if you need to do any custom marshalling or
        manipulation of the item before passing it to the handlers.
        """
        return item

    def handle(self, item):
        """
        Handle an item.

        This just loops through the handlers offering them the item
        to handle.
        """
        item = self.prepare(item)
        for handler in self.handlers:
            handler.handle(item)

    def _monitor(self):
        """
        Monitor the queue for items, and ask the handler
        to deal with them.

        This method runs on a separate, internal thread.
        The thread will terminate if it sees a sentinel object in the queue.
        """
        q = self.queue
        has_task_done = hasattr(q, 'task_done')
        while True:
            try:
                item = self.dequeue(True)
                if item is self._sentinel:
                    if has_task_done:
                        q.task_done()
                    break
                self.handle(item)
                if has_task_done:
                    q.task_done()
            except Empty:
                break

    def enqueue_sentinel(self):
        """
        This is used to enqueue the sentinel item.

        The base implementation uses put_nowait. You may want to override this
        method if you want to use timeouts or work with custom queue
        implementations.
        """
        self.queue.put_nowait(self._sentinel)

    def stop(self):
        """
        Stop the listener.

        This asks the thread to terminate, and then waits for it to do so.
        Note that if you don't call this before your application exits, there
        may be some items still left on the queue, which won't be processed.
        """
        self.enqueue_sentinel()
        self._thread.join()
        self._thread = None
