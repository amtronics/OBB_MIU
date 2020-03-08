"""
UDP broadcast server
"""

import logging
import socket
import time

class UdpTransmitter:
    def __init__(self, address, transmit_port = None):
        # SOCK_DGRAM is the socket type to use for UDP sockets
        self.remote = address[0]
        self.port = address[1]
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.transmit_port = transmit_port
        
        if self.transmit_port:
            self.socket.bind(("localhost", self.transmit_port))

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

import miu_message_pb2 as miu
from ch20.ch20_emru_control_pb2 import Ch20EmruControl
import random as rd

def msg_func():
    ctrl_msg = Ch20EmruControl()

    ctrl_msg.router_power_state.value = rd.choice([True, False])
    ctrl_msg.rs232_unit_power_state.value = rd.choice([True, False])
    ctrl_msg.pc_power_state.value = rd.choice([True, False])
    ctrl_msg.ugms_power_state.value = rd.choice([True, False])
    ctrl_msg.glass_pod_heater_on_lamp.value = rd.choice([True, False])
    ctrl_msg.camera_heater_on_lamp.value = rd.choice([True, False])
    ctrl_msg.mru_power_on_lamp.value = rd.choice([True, False])
    ctrl_msg.comms_ok_lamp.value = rd.choice([True, False])
    ctrl_msg.maintenance_required_lamp.value = rd.choice([True, False])
    ctrl_msg.system_fault_lamp.value = rd.choice([True, False])
    ctrl_msg.ups_support_lamp.value = rd.choice([True, False])

    return ctrl_msg

def generator():
    while True:
        control_msg = msg_func()

        # msg = {
        #     'camera_heater_on_lamp': True,
        #     'comms_ok_lamp': True,
        #     'glass_pod_heater_on_lamp': True,
        #     'maintenance_required_lamp': True,
        #     'miu_errors': True,
        #     'mru_power_on_lamp': True,
        #     'pc_power_current': True,
        #     'pc_power_state': True,
        #     'router_power_current': True,
        #     'router_power_state': True,
        #     'rs232_unit_power_current': True,
        #     'rs232_unit_power_state': True,
        #     'sm1_temperature': True,
        #     'sm1_voltage': True,
        #     'system_fault_lamp': True,
        #     'ugms_power_current': True,
        #     'ugms_power_state': True,
        #     'ups_status': True,
        #     'ups_support_lamp': True,
        # }

        msg = miu.MiuMessage()
        msg.message.Pack(control_msg)

        yield msg
        # data = msg.SerializeToString()


        # count += 1
        # print(f"Message:{count}", end="\r")
