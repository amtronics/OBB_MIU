"""
UDP broadcast server
"""

import logging
import socket
import time


class UdpTransmitter:
    def __init__(self, address, transmit_port=None):
        # SOCK_DGRAM is the socket type to use for UDP sockets
        self.remote = address[0]
        self.port = address[1]
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.transmit_port = transmit_port

        if self.transmit_port:
            self.socket.bind((socket.gethostname(), self.transmit_port))

        if "broadcast" in self.remote:
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.socket.settimeout(0.2)

    def send(self, data):
        logging.debug("Sending: %s to %s:%s", data, self.remote, self.port)
        self.socket.sendto(data, (self.remote, self.port))

    def server_close(self):
        self.socket.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.server_close()
        logging.info("Shutting down UDP Transmitter")


def create_protobuf_message(serialiser, property_dict):
    descriptor = serialiser.DESCRIPTOR
    msg = serialiser()

    for (k, v) in property_dict.items():
        field_type = descriptor.fields_by_name
        if isinstance(v, dict):
            pass
        elif isinstance(v, dict):
            pass

    return msg
