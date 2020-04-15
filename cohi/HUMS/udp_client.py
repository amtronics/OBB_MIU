import logging
import socketserver as ss
from threading import Lock
from multiprocessing.queues import Full

from cohi.HUMS.protobuf_util import unpack_proto_any_object, compare_dicts, convert_proto_to_dict

import miu_message_pb2 as miu


class Receiver(ss.UDPServer):
    """
    Simple synchronous UDP Receiver
    """

    def __init__(self, address, request_handler, request_queue,
                 deserialiser_type, bind_and_activate=True, logger=None):
        """
        Constructor
        """
        self.allow_reuse_address = True  # Allow the same address to be reused
        self.timeout = 5  # Receive timeout
        self.request_queue = request_queue  # Queue
        self.deserialiser_type = deserialiser_type
        self._latest_status = None
        self._status_lock = Lock()

        if logger:
            self._logger = logger
        else:
            self._logger = logging.getLogger()
        super(Receiver, self).__init__(
            address, request_handler, bind_and_activate)

    @property
    def latest_status(self):
        with self._status_lock:
            return self._latest_status

    @latest_status.setter
    def latest_status(self, value):
        with self._status_lock:
            self._latest_status = value

    def handle_timeout(self):
        self._logger.info("Receiver timed out")

    def server_close(self):
        super(Receiver, self).server_close()
        self._logger.info("Shutting down UDP Receiver")


class AsyncReceiver(ss.ThreadingMixIn, Receiver):
    """
    Simple asynchronous UDP Receiver that spawns a new thread
    for each request
    """
    pass


class ProtobufRequestHandler(ss.BaseRequestHandler):
    """
    Incoming request handler that attempts to deserialise a protobuf message
    using the given message type. If successful, it adds the message object
    to a queue
    """

    def handle(self):
        """
        Handles the incoming request
        """
        queue = self.server.request_queue
        deserialiser_type = self.server.deserialiser_type
        self.server._logger.info(deserialiser_type)

        data, socket = self.request
        ip, port = self.client_address

        self.server._logger.debug(
            "Request on %s from (%s:%s)", socket, ip, port)

        # Create the base message
        msg = miu.MiuMessage()

        try:
            # Fill message from byte string
            msg.ParseFromString(data)
            if msg.message.Is(deserialiser_type.DESCRIPTOR):
                obj = unpack_proto_any_object(msg.message, deserialiser_type)
                if obj:
                    # Convert message to dict
                    control_dict = convert_proto_to_dict(obj)

                    # Compare deserialised message dict with latest status_message
                    status_dict = self.server.latest_status
                    diff = compare_dicts(status_dict, control_dict)

                    if diff:
                        queue.put(diff, block=True, timeout=0.5)
            else:
                self._logger.debug(
                    "Message [%s] is not of expected type %s", msg.message.type_url, deserialiser_type)
        except Full:
            self.server._logger.debug("Failed to enqueue request. Queue full")
        except Exception:
            self.server._logger.error("Failed to unpack message as %s",
                                      deserialiser_type.DESCRIPTOR.name)
