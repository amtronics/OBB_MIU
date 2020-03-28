"""
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Sun Mar 22 2020
Modified By: Amin Gholamzadeh
-----
Created Date: Wednesday, February 12th 2020, 2:31:55 pm

-----
HISTORY:
Date      	By	Comments
----------	---	----------------------------------------------------------
"""

# -*- coding:utf-8 -*-

import logging
import logging.handlers
import os
import sys
import time
from multiprocessing.queues import Empty
import threading as th

from cohi.HUMS.udp_client import AsyncReceiver, ProtobufRequestHandler
from cohi.HUMS.udp_server import UdpTransmitter
from cohi.HUMS.config import load_config
from cohi.HUMS.type_utilities import load_type
from cohi.HUMS.protobuf_util import convert_dict_to_proto, create_miu_message


def log_config(queue, level):
    h = logging.handlers.QueueHandler(queue)  # Just the one handler needed
    root = logging.getLogger()
    root.addHandler(h)
    # send all messages, for demo; no other level or filter logic applied.
    root.setLevel(level)


def process(queues, event, logLevel, paths):
    transmit_queue = queues["toHums"]
    receive_queue = queues["fromHums"]
    log_queue = queues["log"]

    config_file_path = paths["config"]

    log_config(log_queue, logLevel)

    logging.info("Starting HUMS Process")

    # Load configuration
    config = load_config(config_file_path)
    config = config["TrueTrakComms"]
    message_config = config.messages

    serialiser = load_type(message_config.status_message_type)
    deserialiser = load_type(message_config.control_message_type)

    logging.debug("Serialiser: %s", serialiser)
    logging.debug("Deserialiser: %s", deserialiser)

    if not serialiser:
        logging.fatal("Could not load serialiser. Check configuration")
        return
    if not deserialiser:
        logging.fatal("Could not load deserialiser. Check configuration")
        return

    with AsyncReceiver(("", int(config.local_port)), ProtobufRequestHandler, receive_queue, deserialiser) as receiver:
        def run_receiver():
            """
            Thread process function
            """
            try:
                receiver.serve_forever()
            except:
                pass
            logging.debug("UDP Receiver thread complete")

        receiver_thread = th.Thread(target=run_receiver)
        receiver_thread.daemon = True
        receiver_thread.start()
        logging.debug("UDP Receiver started")

        with UdpTransmitter(("<broadcast>", int(config.remote_port)), transmit_port=int(config.local_port)) as transmitter:
            logging.debug("UDP Transmitter started")

            # The main loop
            while event.is_set():  # Process until notified by external event
                try:
                    # Get latest status message from transmit queue
                    status_msg = transmit_queue.get(True, 0.5)
                    logging.debug("Processing status message: %s", status_msg)

                    # Update receiver with latest status message for comparison
                    receiver.latest_status = status_msg

                    # Create protobuf status message from dictionary
                    status_to_transmit = convert_dict_to_proto(
                        status_msg, serialiser)

                    # Wrap status in MIU message
                    miu_message = create_miu_message(status_to_transmit)

                    # Send status message
                    transmitter.send(miu_message.SerializeToString())
                except Empty:
                    pass
                except:
                    logging.debug("Unexpected exception: %s",
                                  sys.exc_info()[0])

        receiver.shutdown()
        receiver_thread.join()
    logging.debug("HUMS comms processing complete")


if __name__ == "__main__":
    import multiprocessing as mp
    from sys import argv
    import random as rd

    def generator():
        def msg_func():
            return {
                "router_power_state": True,
                "router_power_current": 0.6,
                "rs232_unit_power_state": True,
                "rs232_unit_power_current": 0.5,
                "pc_power_state": True,
                "pc_power_current": 0.4,
                "ugms_power_state": True,
                "ugms_power_current": 0.3,
                "glass_pod_heater_on_lamp": True,
                "camera_heater_on_lamp": True,
                "mru_power_on_lamp": True,
                "comms_ok_lamp": True,
                "maintenance_required_lamp": True,
                "system_fault_lamp": True,
                "ups_support_lamp": True,
                "ups_status": True,
                "sm1_temperature": 0.2,
                "sm1_voltage": 0.1,
                "miu_errors": [],
            }

        while True:
            yield msg_func()

    input_queue = mp.Queue()
    output_queue = mp.Queue()
    log_queue = mp.Queue()

    queues = {}
    queues["toHums"] = input_queue
    queues["fromHums"] = output_queue
    queues["log"] = log_queue

    log_level = logging.DEBUG

    sync_event = mp.Event()

    log_handler = logging.StreamHandler()
    log_formatter = logging.Formatter(
        "%(asctime)s [%(threadName)-12.12s] [%(levelname)-5.5s]  %(message)s")
    log_handler.setFormatter(log_formatter)

    queue_listener = logging.handlers.QueueListener(log_queue, log_handler)

    if len(argv) < 2:
        CONFIG_PATH = os.path.join("..", "..", "config")
        CONFIG_FILE_NAME = "pod_config.json"
        config_file_path = os.path.join(CONFIG_PATH, CONFIG_FILE_NAME)
    else:
        config_file_path = argv[1]

    kwargs = {
        "queues": queues,
        "logLevel": log_level,
        "event": sync_event,
        "paths": {'config': config_file_path}
    }

    p = mp.Process(target=process, kwargs=kwargs)
    sync_event.set()
    p.start()

    msg_gen = generator()
    queue_listener.start()
    while True:
        try:
            item = output_queue.get(True, 1)
            print(f"Item:{item} and type:{type(item)}")
        except KeyboardInterrupt:
            print("Ending")
            break
        except:
            pass

        try:
            transmit_msg = next(msg_gen)
            print(transmit_msg)
            input_queue.put(transmit_msg, block=True, timeout=0.1)
        except KeyboardInterrupt:
            print("Ending")
            break
        except:
            pass

    sync_event.clear()
    logging.info("Terminated:", p.join())
    queue_listener.stop()
