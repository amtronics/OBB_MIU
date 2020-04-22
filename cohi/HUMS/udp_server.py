"""
UDP broadcast server
"""

import logging
import socket
import time


class UdpTransmitter:
    def __init__(self, address, sock):
        self.remote = address[0]
        self.port = address[1]
        self.socket = sock

        if "broadcast" in self.remote:
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)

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

    @classmethod
    def from_address(cls, address, transmit_address):
        # SOCK_DGRAM is the socket type to use for UDP sockets
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(transmit_address)
        sock.settimeout(0.2)

        return cls(address, sock)
