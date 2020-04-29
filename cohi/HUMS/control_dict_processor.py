from threading import Lock
from cohi.HUMS.queue_listener import Handler
from cohi.HUMS.protobuf_util import compare_dicts


class LedProcessor(Handler):
    """
    Simple processor that takes an led as argument and flashes
    each time the process method is called
    """

    def __init__(self, led):
        super(LedProcessor, self).__init__()
        # Initialise comms led.
        self.led = led

    def process(self, item):
        """
        Flash the led on each item
        """
        # Whenever an item is passed to the process, flash the led
        self.led.flash()


class ControlDictProcessor(Handler):
    """
    """

    def __init__(self, output_queue):
        super(ControlDictProcessor, self).__init__()
        self.output_queue = output_queue
        self._latest_status = None

    @property
    def latest_status(self):
        with self._lock:
            return self._latest_status

    @latest_status.setter
    def latest_status(self, value):
        with self._lock:
            self._latest_status = value

    def process(self, item):
        # Compare deserialised message dict with latest status_message
        status_dict = self.latest_status
        diff = compare_dicts(status_dict, item)

        if diff:
            self.output_queue.put(diff, block=True, timeout=0.5)
