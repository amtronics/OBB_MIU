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

from cohi.HUMS.udp_client import AsyncReceiver, Receiver, ProtobufRequestHandler
from cohi.HUMS.udp_server import UdpTransmitter
from cohi.HUMS.config import load_config
from cohi.HUMS.type_utilities import load_type
from cohi.HUMS.protobuf_util import convert_dict_to_proto, create_miu_message


def log_config(queue, level):
    """
    Initialise the logger
    """
    h = logging.handlers.QueueHandler(queue)  # Just the one handler needed
    root = logging.getLogger()
    root.addHandler(h)
    # send all messages, for demo; no other level or filter logic applied.
    root.setLevel(level)

    return root


def process(queues, event, logLevel, paths):
    """
    Main process function.
    """
    transmit_queue = queues["toHums"]
    receive_queue = queues["fromHums"]
    log_queue = queues["log"]

    config_file_path = paths["config"]

    logger = log_config(log_queue, logLevel)

    logger.info("Starting TrueTrak Comms Process")

    # Load configuration
    config = load_config(config_file_path)
    config = config["TrueTrakComms"]
    message_config = config.messages

    serialiser = load_type(message_config.status_message_type)
    deserialiser = load_type(message_config.control_message_type)

    logger.info("Serialiser: %s", serialiser)
    logger.info("Deserialiser: %s", deserialiser)

    if not serialiser:
        logger.fatal("Could not load serialiser. Check configuration. Exiting")
        return
    if not deserialiser:
        logger.fatal(
            "Could not load deserialiser. Check configuration. Exiting")
        return

    with AsyncReceiver((config.local_host, int(config.local_port)), ProtobufRequestHandler, receive_queue, deserialiser) as receiver:
        def run_receiver():
            """
            Thread process function
            """
            try:
                receiver.serve_forever()
            except:
                logging.fatal("Failed to serve receiver")
            logger.debug("UDP Receiver thread complete")

        receiver_thread = th.Thread(
            target=run_receiver, name="UdpReceiverThread")
        receiver_thread.daemon = True
        receiver_thread.start()
        logger.debug("UDP Receiver started listening on %s",
                     receiver.socket.getsockname())

        with UdpTransmitter(("<broadcast>", int(config.remote_port)), receiver.socket) as transmitter:
            logger.debug("UDP Transmitter started on %s to %s",
                         transmitter.socket.getsockname(), (transmitter.remote, transmitter.port))

            # The main loop
            # Process until notified by external event or receiver is dead
            while event.is_set() and receiver_thread.is_alive():
                try:
                    # Get latest status message from transmit queue
                    status_msg = transmit_queue.get(True, 0.5)
                    logger.debug("Processing status message: %s", status_msg)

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
                except KeyboardInterrupt:
                    pass
                except:
                    err = sys.exc_info()
                    if len(err) > 0:
                        logger.debug("Unexpected exception: %s", err[0])
                    else:
                        logger.debug("Unexpected exception")

        receiver.shutdown()
        receiver_thread.join()
    logger.info("HUMS comms processing complete")
