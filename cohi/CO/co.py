'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Fri Mar 06 2020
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
from cohi.CO.error_handler import NmtHandler

## Putting CO Configs here  for now
CO_SYNC_INTERVAL = 0.5 #seconds
POD_CONFIG_PATH =  "C:/CodeRepository/NMT/NMT_MIU/config/pod_config.json"

def log_config(queue, level):
    h = logging.handlers.QueueHandler(queue)  # Just the one handler needed
    root = logging.getLogger()
    root.addHandler(h)
    # send all messages, for demo; no other level or filter logic applied.
    root.setLevel(level)

    logging.getLogger ("canopen").setLevel (logging.WARNING)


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

    logging.info ("sleeping for 5 seconds to scan the bus...")
    time.sleep (5)

    co_big_object   =   ConfigDictionary(POD_CONFIG_PATH)
    nmt_handler     =   NmtHandler(co_network)

    #check to see if all nodes are present as per config
    ids_in_config = [i for i in co_big_object.nodes_in_config]
    if (set(co_network.scanner.nodes) != set (ids_in_config)):
        absent_nodes = set (ids_in_config) - set(co_network.scanner.nodes) 
        logging.warning (f"Not all nodes present on the bus, absent nodes are: {absent_nodes}")


    for node_id, node_type in co_big_object.nodes_in_config.items():
        try:
            eds_path = co_big_object.eds_path [node_type]
        except Exception as k:
            logging.exception (k)
            continue

        this_node = canopen.RemoteNode (node_id, eds_path) 
        co_network.add_node (this_node)
        
        # Add the TPDO callbacks         
        try:
            co_big_object.add_tpdo_callback (this_node)
            this_node.tpdo.read()

        except Exception as k:
            logging.warning (f'{node_type} at {node_id} not available for TPDO mapping')
                
    #updates list of nodes we monitor based on nodes added to the network
    #hence it needs to be called after all nodes are added to the network
    nmt_handler.update_node_list () 
    co_network.sync.start(CO_SYNC_INTERVAL)
    
    last = time.monotonic()

    #THE infinite loop
    try:
        while True:

            if (time.monotonic() - last) >= co_big_object.update_rate:
                last = time.monotonic()
    
                ### send protobuff to tohumsQ ###
                # Get status message
                msg = co_big_object.status_message

                #Get Error Message
                error = nmt_handler.check_for_errors()

                #Update Status Message with error message
                msg.update (error)

                #Send Message
                tohumsQ.put (msg.copy())

                #clear the message; this clears it from co_big_object 
                #This is so that we dont keep sending data from a 'dead' node
                msg.clear ()

            try:
                hums_command = fromhumsQ.get_nowait ()
            except queue.Empty:
                pass
            else:
                #process this 
                #co_big_object.process_commands (hums_command)
                pass
            
            time.sleep (0.5) #relax, CPU!

    except Exception as k:
        logging.exception (k)
        logging.warning ("Unknown Error - Disconnecting from CAN bus!")
        co_network.sync.stop()
        co_network.disconnect ()
        

            
        