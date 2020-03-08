'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Mon Mar 02 2020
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

from .udp_client import AsyncReceiver, Receiver, ProtobufRequestHandler
from .udp_server import UdpTransmitter
from .config import load_config
from .type_utilities import load_type


def log_config(queue, level):
    h = logging.handlers.QueueHandler(queue)  # Just the one handler needed
    root = logging.getLogger()
    root.addHandler(h)
    # send all messages, for demo; no other level or filter logic applied.
    root.setLevel(level)


def process(transmit_queue, receive_queue, log_queue, loglevel, config_file_path):
    log_config(log_queue, loglevel)
    logging.info("Starting HUMS Process")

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

    with Receiver(("", int(config.local_port)), ProtobufRequestHandler, receive_queue, deserialiser) as receiver:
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
            while True:
                try:
                    status_msg = transmit_queue.get(True, 0.5)
                    # process this
                    logging.debug("Processing status message: %s", status_msg)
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

    input_queue = mp.Queue()
    output_queue = mp.Queue()
    log_queue = mp.Queue()
    loglevel = logging.DEBUG

    log_handler = logging.StreamHandler()
    log_formatter = logging.Formatter(
        "%(asctime)s [%(threadName)-12.12s] [%(levelname)-5.5s]  %(message)s")
    log_handler.setFormatter(log_formatter)

    queue_listener = logging.handlers.QueueListener(log_queue, log_handler)

    # logger = logging.getLogger()
    # logger.addHandler(queue_listener)

    CONFIG_PATH = os.path.join("..", "..", "config")
    CONFIG_FILE_NAME = "true_trak.json"

    config_file_path = os.path.join(CONFIG_PATH, CONFIG_FILE_NAME)

    # process(input_queue, output_queue, log_queue, loglevel, config_file_path)
    p = mp.Process(target=process, args=(
        input_queue, output_queue, log_queue, loglevel, config_file_path))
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

    # if not output_queue.empty():
    #     print("Clearing output queue")
    # while not output_queue.empty():
    #     output_queue.get(False)

    # if not input_queue.empty():
    #     print("Clearing input queue")
    # while not input_queue.empty():
    #     input_queue.get(False)

    # if not log_queue.empty():
    #     print("Clearing log queue")
    # count = 0
    # while not log_queue.empty():
    #     print(count)
    #     log_queue.get(False)
    #     count+=1
        

    queue_listener.stop()
    print("Terminate:",p.join())
