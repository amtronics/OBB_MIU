'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Mon Mar 02 2020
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


## Putting CO Configs here  for now
CO_SYNC_INTERVAL = 0.5 #seconds
POD_CONFIG_PATH =  "C:/CodeRepository/NMT/NMT_MIU/config/pod_config.json"
CO_HEARTBEAT_TIMEOUT_PERIOD = 10 #in seconds

def log_config(queue, level):
    h = logging.handlers.QueueHandler(queue)  # Just the one handler needed
    root = logging.getLogger()
    root.addHandler(h)
    # send all messages, for demo; no other level or filter logic applied.
    root.setLevel(level)

def check_nmt_states (network):
    
    for node in network:        
        ts = network [node].nmt.timestamp
        state = network [node].nmt.state 
        report = {'errors': []}

        #try:
        #    last_ts     = check_nmt_states.last_states [node]['timestamp'] 
        #    last_state  = check_nmt_states.last_states [node]['state'] 
        #except AttributeError:
        #    check_nmt_states.last_states [node]['timestamp'] = ts
        #    check_nmt_states.last_states [node]['state'] = state
        #    continue
        

        if (state == 'OPERATIONAL'):
            if (ts is not None):
                #last state was Operational 
                if (time.time() - ts) > CO_HEARTBEAT_TIMEOUT_PERIOD: 
                    #WE've lost a node that was working before; report it!
                    report ['errors'].append ({'timestamp': time.ctime(), 'message': f' No heartbeat from node[{node}] for {CO_HEARTBEAT_TIMEOUT_PERIOD}'})

        else:
            network [node].state = 'OPERATIONAL'


        logging.info (f'{state} received at {ts} for {node}')
        #TODO: If last timestamp is older than heartbeat_timeout_period,
        # send a error message and perhaps nmt_restart the node? if it still doesn't register, 
        # restart the whole CAN bus
        # TODO:  if heartbeat   not operational, set to operational; 
        # If there has been an error, the node WILL NOT go to operational. so report the error 
        # and nmt_restart the node.      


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
                    pass
                else:
                    logging.warning (f'No TPDO callbacks are available for {module_type}')


            except:
                logging.warning (f'{module_type} at {node} not available for TPDO mapping')

    co_network.sync.start(CO_SYNC_INTERVAL)
    co_network.nmt.state = 'OPERATIONAL'
   
    last = time.monotonic()
    #THE infinite loop
    while True:

        #check node NMT states 
        check_nmt_states (co_network)
        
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
        

            
        