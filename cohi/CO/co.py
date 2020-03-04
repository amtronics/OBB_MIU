'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Wed Mar 04 2020
Modified By: Amin Gholamzadeh
-----
Created Date: Wednesday, February 12th 2020, 2:37:04 pm

-----
HISTORY:
Date      	By	Comments
----------	---	----------------------------------------------------------
'''
# -*- coding:utf-8 -*-

import logging, os, logging.handlers
import canopen, platform
import time, queue

from cohi.CO.config_dictionary import ConfigDictionary 
from cohi.CO.error_handler import ErrorHandler

## Putting CO Configs here  for now
CO_SYNC_INTERVAL = 0.5 #seconds
POD_CONFIG_PATH =  "C:/CodeRepository/NMT/NMT_MIU/config/pod_config.json"

def log_config(queue, level):
    h = logging.handlers.QueueHandler(queue)  # Just the one handler needed
    root = logging.getLogger()
    root.addHandler(h)
    # send all messages, for demo; no other level or filter logic applied.
    root.setLevel(level)


def process(tohumsQ, fromhumsQ, logQ, loglevel):
    log_config(logQ, loglevel)
    logging.info ("Starting CANopen Process")

    co_network = canopen.Network()

    #system specific packages
    _plat = platform.system()
    if _plat == 'Linux':
        co_network.connect(channel='can0', bustype='socketcan')
    elif _plat == 'Windows':
        co_network.connect(bustype='kvaser', channel=0, bitrate=500000)

    co_big_object   =   ConfigDictionary(POD_CONFIG_PATH)

    #check to see if all nodes are present as per config
    if (set(co_network.scanner.nodes) != set (co_big_object.can_ids)):
        absent_nodes = set (co_big_object.can_ids) - set(co_network.scanner.nodes) 
        logging.warning (f"Not all nodes present on the bus, absent nodes are: {absent_nodes}")

    for module_type in co_big_object.modules:
        try:
            eds_path = co_big_object.eds_path [module_type]
        except Exception as k:
            logging.exception (k)

        for node in co_big_object.modules [module_type]:
            this_node = canopen.RemoteNode (node, eds_path) 
            co_network.add_node (this_node)
            #this_node.nmt.add_hearbeat_callback (co_big_object.nmt_heartbeat_cb) 
        
            try:
                this_node.tpdo.read()

                if module_type == "SwitchModule":
                    this_node.tpdo[1].add_callback (co_big_object.switch_module_cb)
                    this_node.tpdo[2].add_callback (co_big_object.switch_module_cb)
                
                elif module_type == "EnableControlUnit":
                    this_node.tpdo[1].add_callback (co_big_object.enable_control_unit_cb)
                    this_node.tpdo[2].add_callback (co_big_object.enable_control_unit_cb) 
                elif module_type == "CameraLaserModule":
                    this_node.tpdo[1].add_callback (co_big_object.camera_laser_unit_cb_default)
                    this_node.tpdo[2].add_callback (co_big_object.camera_laser_unit_cb_default) 
                else:
                    logging.warning (f'No TPDO callbacks are available for {module_type}')


            except Exception as k:
                logging.warning (f'{module_type} at {node} not available for TPDO mapping')

    co_network.sync.start(CO_SYNC_INTERVAL)
    #co_network.nmt.state = 'OPERATIONAL'
    time.sleep (5)
   
    nmt_handler = ErrorHandler(co_network)

    last = time.monotonic()
    #THE infinite loop
    while True:

        #check node NMT states
        nmt_handler.check_for_errors()
        
        if (time.monotonic() - last) >= co_big_object.update_rate:
            last = time.monotonic()
            
            #send protobuff to tohumsQ
            msg = co_big_object.get_hums_message ()
            tohumsQ.put (msg)

        try:
            hums_command = fromhumsQ.get_nowait ()
        except queue.Empty:
            pass
        else:
            #process this 
            #co_big_object.process_commands (hums_command)
            pass
        
        time.sleep (0.5) #relax, CPU!
        

            
        