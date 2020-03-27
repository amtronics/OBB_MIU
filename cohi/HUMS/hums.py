'''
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
'''

# -*- coding:utf-8 -*-

import logging
import logging.handlers
import os
import time
from multiprocessing.queues import Empty
import threading as th

from cohi.HUMS.udp_client import AsyncReceiver, ProtobufRequestHandler
from cohi.HUMS.udp_server import UdpTransmitter
from cohi.HUMS.config import load_config
from cohi.HUMS.type_utilities import load_type


def log_config(queue, level):
    h = logging.handlers.QueueHandler(queue)  # Just the one handler needed
    root = logging.getLogger()
    root.addHandler(h)
    # send all messages, for demo; no other level or filter logic applied.
    root.setLevel(level)


def process(queues, sync_event, log_level, config_file_path):
    log_config(log_queue, log_level)
   
    transmit_queue = queues ['fromHums']
    receive_queue = queues ['toHums']
    log_queue = queues ['log']

    logging.info ("Starting HUMS Process")

    # Load configuration
    config = load_config(config_file_path)
    message_config = config.messages

    status_message = message_config.status_message_type
    control_message = message_config.control_message_type

    serialiser = load_type(status_message)
    deserialiser = load_type(control_message)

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
            receiver.serve_forever()
            logging.debug("UDP Receiver thread complete")

        receiver_thread = th.Thread(target=run_receiver)
        receiver_thread.daemon = True
        receiver_thread.start()
        logging.debug("UDP Receiver started")

        with UdpTransmitter(("<broadcast>", int(config.remote_port)), transmit_port=int(config.local_port)) as transmitter:
            logging.debug("UDP Transmitter started")
            # The infinite loop
            while event.is_set():
                try:
                    status_msg = transmit_queue.get(True, 0.5)
                    logging.debug("Processing status message: %s", status_msg)

                    # Update receiver with latest status message for comparison
                    receiver.latest_status = status_message

                    # Populate status message from dictionary
                    
                    transmitter.send(status_msg.SerializeToString())
                except Empty:
                    pass
                except KeyboardInterrupt:
                    break

        receiver.shutdown()
        receiver_thread.join()
    logging.debug("HUMS comms processing complete")

if __name__ == "__main__":
    import multiprocessing as mp
    from udp_server import generator
    from sys import argv

    input_queue = mp.Queue()
    output_queue = mp.Queue()
    log_queue = mp.Queue()

    queues = {}
    queues ['fromHums'] = input_queue
    queues ['toHums'] = output_queue
    queues ['log'] = log_queue


    log_level = logging.DEBUG

    log_handler = logging.StreamHandler()
    log_formatter = logging.Formatter(
        "%(asctime)s [%(threadName)-12.12s] [%(levelname)-5.5s]  %(message)s")
    log_handler.setFormatter(log_formatter)

    queue_listener = logging.handlers.QueueListener(log_queue, log_handler)

    if len(argv) < 2:
        CONFIG_PATH = os.path.join("..", "..", "config")
        CONFIG_FILE_NAME = "true_trak.json"
        config_file_path = os.path.join(CONFIG_PATH, CONFIG_FILE_NAME)
    else:
        config_file_path = argv[1]

    p = mp.Process(target=process, args=(
        input_queue, output_queue, log_queue, log_level, config_file_path))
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
        except Exception:
            pass

        try:
            transmit_msg = next(msg_gen)
            print(transmit_msg)
            input_queue.put(transmit_msg, block=True, timeout=0.1)
        except KeyboardInterrupt:
            print("Ending")
            break
        except Exception:
            pass

    logging.info("Terminate:",p.join())
    queue_listener.stop()
