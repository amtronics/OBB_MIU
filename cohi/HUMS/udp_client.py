import logging
import socketserver as ss
from multiprocessing.queues import Full

import miu_message_pb2 as miu

class Receiver(ss.UDPServer):
    """
    Simple synchronous UDP Receiver
    """

    def __init__(self, address, request_handler, request_queue, deserialiser_type, bind_and_activate=True):
        """
        Constructor
        """
        self.allow_reuse_address = True # Allow the same address to be reused
        self.timeout = 5 # Receive timeout
        self.request_queue = request_queue # Queue 
        self.deserialiser_type = deserialiser_type
        super(Receiver, self).__init__(address, request_handler, bind_and_activate)

    def handle_timeout(self):
        print("Timed out")
    
    def server_close(self):
        super(Receiver, self).server_close()
        logging.info("Shutting down UDP Reciever")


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
        logging.info(deserialiser_type)

        data, socket = self.request
        ip, port = self.client_address

        logging.debug("Request on %s from (%s:%s)", socket, ip, port)

        # Create the base message
        msg = miu.MiuMessage()
        # Fill message from byte string
        msg.ParseFromString(data)
        
        try:
            if msg.message.Is(deserialiser_type.DESCRIPTOR):
                obj = unpack_proto_any_object(msg.message, deserialiser_type)
                if obj:
                    queue.put(obj, block = True, timeout = 0.5)
            else:
                logging.debug("Message [%s] is not of expected type %s", msg.message.type_url, deserialiser_type)
        except Full:
            logging.debug("Failed to enqueue request. Queue full")
        except Exception:
            logging.error("Failed to unpack message as %s", deserialiser_type.DESCRIPTOR.name)

def unpack_proto_any_object(proto_object, msg_type):
    """
    Given a message type, attempt to unpack it from the proto_object
    """
    msg = msg_type()
    unpack = proto_object.Unpack(msg)
    if unpack:
        return msg
    raise Exception()