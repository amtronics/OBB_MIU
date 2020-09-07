'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Thu Apr 02 2020
Modified By: Amin Gholamzadeh
-----
Created Date: Wednesday, February 12th 2020, 2:37:04 pm

-----
HISTORY:
Date      	By	Comments
----------	---	----------------------------------------------------------
'''
# -*- coding:utf-8 -*-

import logging
import os
import logging.handlers
import canopen
import platform
import time
import queue
import os
import sys

from cohi.CO.config_dictionary import ConfigDictionary, HUMSMessage, rsetattr
from cohi.CO.nmt_manager import NMTManager
from cohi.pi_hal import GPIO, TempHumiditySensor, CurrentSense, LED
from cohi.CO.command_handler import CommandHandler


def log_config(queue, level):
    h = logging.handlers.QueueHandler(queue)  # Just the one handler needed
    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(h)
    logging.getLogger("canopen").setLevel(logging.WARNING)
    logging.getLogger("can").setLevel(logging.WARNING)


def process(queues, event, logLevel, paths):

    from_hums_queue = queues['fromHums']
    to_hums_queue = queues['toHums']
    log_queue = queues['log']

    config_path = paths['config']
    eds_dir_path = paths['eds']

    log_config(log_queue, logLevel)
    logging.info("Starting CANopen Process")

    # create dictionary and message objects
    hums_message = HUMSMessage()
    co_big_object = ConfigDictionary(config_path, hums_message)

    ####### GPIOs ##########
    can_pwr_led = LED('led4', mode='gpio')
    # this LED will mimick status of the bus_pwr GPIO
    can_pwr_led.set_gpio('6')
    bus_pwr = GPIO('6')
    temp_sensor = TempHumiditySensor(co_big_object.miu)
    current_sensor = CurrentSense(co_big_object.miu)
    bus_pwr.set_on()

    co_network = canopen.Network()

    # system specific packages
    _plat = platform.system()

    try:
        if _plat == 'Linux':
            co_network.connect(channel='can0', bustype='socketcan')
        elif _plat == 'Windows':
            co_network.connect(bustype='kvaser', channel=0, bitrate=500000)
    except OSError as k:
        logging.warning(k)
        return (1)

    command_handler = CommandHandler(co_network, co_big_object.rpdo_map)
    nmt_manager = NMTManager(co_network)

    nmt_manager.prepare_bus()

    for node_id, node_type in co_big_object.nodes_in_config.items():
        try:
            eds_file_name = co_big_object.eds_file[node_type]
            eds_full_path = os.path.join(eds_dir_path, eds_file_name)
            if not os.path.isfile(eds_full_path):
                raise FileNotFoundError
        except Exception as k:
            logging.warning(f'{k} for {node_type}')
            continue

        this_node = canopen.RemoteNode(node_id, eds_full_path)
        co_network.add_node(this_node)

        # Add the TPDO callbacks
        try:
            co_big_object.add_tpdo_callback(this_node)
            this_node.tpdo.read()
        except Exception:
            logging.warning(
                f'{node_type} at {node_id} not available for TPDO mapping')
        else:
            try:
                this_node.rpdo.read()
            except Exception:
                logging.warning(
                    f'{node_type} at {node_id} not available for RPDO mapping')

    nmt_manager.start_bus()
    command_handler.set_defaults()

    last = time.monotonic()
    # THE infinite loop
    while event.is_set():
        try:
            if (time.monotonic() - last) >= co_big_object.update_rate:
                last = time.monotonic()

                ### send protobuff to tohumsQ ###
                # Get Error Message
                errors = {}
                if nmt_manager.state == 'INITIALISED':
                    errors = nmt_manager.manage()
                else:
                    nmt_manager.prepare_bus()
                    nmt_manager.start_bus()
                    command_handler.set_defaults()

                if nmt_manager.reset_required:
                    logging.warning("Restarting the CAN bus")
                    bus_pwr.restart()

                # Update hums Message with error message
                rsetattr(hums_message, 'miu_errors', errors)

                # Update hums Message with miu_state
                temperature = temp_sensor.get_temp()  # get temp
                humidity = temp_sensor.get_humidity()  # get humidity
                current = current_sensor.get()  # get current

                rsetattr(hums_message, 'miu_state.temperature', temperature)
                rsetattr(hums_message, 'miu_state.humidity', humidity)
                rsetattr(hums_message, 'miu_state.can_current', current)

                # Get status message
                msg = hums_message.get_message()

                # Send Message
                to_hums_queue.put(msg)

                # clear the message; this clears it from co_big_object
                # This is so that we dont keep sending data from a 'dead' node
                hums_message.clear()

            try:
                hums_command = from_hums_queue.get_nowait()
            except queue.Empty:
                pass
            else:
                command_handler.process(hums_command)

            time.sleep(0.5)

        except Exception as k:
            logging.exception(k)
            break
        except KeyboardInterrupt:
            break

    logging.info("CO Stopped! - Disconnecting from CAN bus!")
    try:
        co_network.sync.stop()
        co_network.disconnect()
    except Exception:
        pass

    logging.info("Powering down CAN bus")
    bus_pwr.close()
