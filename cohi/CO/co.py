'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Mon Feb 24 2020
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
import time

from cohi.CO.config_dictionary import ConfigDictionary 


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

    config_dictionary   =   ConfigDictionary(POD_CONFIG_PATH)

    #check to see if all nodes are present as per config
    if (set(co_network.scanner.nodes) != set (config_dictionary.can_ids)):
        absent_nodes = set (config_dictionary.can_ids) - set(co_network.scanner.nodes) 
        logging.warning (f"Not all nodes present on the bus, absent nodes are: {absent_nodes}")

    #add SM to network. add callbacks for tpdo
    eds_path = config_dictionary.configjson ["EDSPaths"]['SwitchModule']
    for nodes in config_dictionary.sm:
        this_node = canopen.RemoteNode (nodes, eds_path) 
        co_network.add_node (this_node)
    
        try:
            this_node.tpdo.read()
            this_node.tpdo[1].add_callback (config_dictionary.switch_module_cb1)
            this_node.tpdo[2].add_callback (config_dictionary.switch_module_cb2)
        except:
            logging.warning (f"Switch Module at {nodes} not available for TPDO mapping")        

    co_network.sync.start(CO_SYNC_INTERVAL)
    co_network.nmt.state = 'OPERATIONAL'

    time.sleep (10)