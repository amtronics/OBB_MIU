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
from multiprocessing import Queue
import threading as th

from cohi.HUMS.udp_client import AsyncReceiver, Receiver, ProtobufRequestHandler
from cohi.HUMS.udp_server import UdpTransmitter
from cohi.HUMS.config import load_config
from cohi.HUMS.type_utilities import load_type
from cohi.HUMS.protobuf_util import convert_dict_to_proto, create_miu_message

from cohi.HUMS.queue_listener import QueueListener
from cohi.HUMS.control_dict_processor import ControlDictProcessor, LedProcessor
from cohi.pi_hal import LED


def configure_root_logger(queue, level):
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
    HUMS_QUEUE = "toHums"
    RECEIVE_QUEUE = "fromHums"
    LOG_QUEUE = "log"

    try:
        transmit_queue = queues[HUMS_QUEUE]
    except KeyError:
        logging.fatal("HUMS queue not present in queues argument")
        return

    try:
        receive_queue = queues[RECEIVE_QUEUE]
    except KeyError:
        logging.fatal("Receiver queue not present in queues argument")
        return

    try:
        log_queue = queues[LOG_QUEUE]
    except KeyError:
        logging.fatal("Log queue not present in queues argument")
        return

    try:
        config_file_path = paths["config"]
    except KeyError:
        logging.fatal(
            "File path of configuration was not provided in paths argument")
        return

    logger = configure_root_logger(log_queue, logLevel)

    logger.info("Starting UDP Comms Process")

    # Load configuration
    config = load_config(config_file_path)
    config = config.UdpComms
    message_config = config.messages
    endpoint = (config.local_host, int(config.local_port))

    serialiser = load_type(message_config.status_message_type)
    deserialiser = load_type(message_config.control_message_type)

    if not serialiser:
        logger.fatal("Could not load serialiser. Check configuration. Exiting")
        return
    if not deserialiser:
        logger.fatal(
            "Could not load deserialiser. Check configuration. Exiting")
        return

    logger.info("Using protobuf serialiser: %s", serialiser)
    logger.info("Using protobuf deserialiser: %s", deserialiser)

    intermediate_queue = Queue()

    dict_processor = ControlDictProcessor(receive_queue)
    led_processor = LedProcessor(LED(name='com', mode='oneshot'))
    with QueueListener(intermediate_queue, dict_processor, led_processor) as receive_queue_listener:
        # Create async receiver
        # Bind to local host and port
        # Use the following as the handler class for each request
        # The queue on which to place received messages
        # Deserialiser to use for incoming messages
        with AsyncReceiver(endpoint, ProtobufRequestHandler, intermediate_queue, deserialiser) as receiver:
            def run_receiver():
                """
                Thread process function
                """
                try:
                    receiver.serve_forever()
                except:
                    err = sys.exc_info()
                    if len(err) > 0:
                        logging.fatal(
                            "Receiver failed to start correctly.", exc_info=err)
                    else:
                        logging.fatal("Receiver failed to start correctly.")
                    return
                logger.debug("UDP Receiver thread complete")

            # Create the receiver thread.
            receiver_thread = th.Thread(
                target=run_receiver, name="UdpReceiverThread")
            # Receiver thread is a daemon to prevent process hanging
            receiver_thread.daemon = True
            # Start the receiver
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
                        logger.debug(
                            "Processing status message: %s", status_msg)

                        # Update receiver with latest status message for comparison
                        dict_processor.latest_status = status_msg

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
    logger.info("UDP Comms processing complete")
