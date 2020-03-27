'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Fri Mar 27 2020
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
import time, queue, os, sys

from cohi.CO.config_dictionary import ConfigDictionary, HUMSMessage
from cohi.CO.error_handler import NmtHandler
from cohi.pi_hal import GPIO, TempHumiditySensor


## Putting CO Configs here  for now
CO_SYNC_INTERVAL = 0.5 #seconds

def log_config(queue, level):
    h = logging.handlers.QueueHandler(queue)  # Just the one handler needed
    root = logging.getLogger()
    root.setLevel(level)
    root.addHandler(h)
    logging.getLogger ("canopen").setLevel (logging.WARNING)


def process(queues, event, logLevel, paths):

    from_hums_queue = queues ['fromHums']
    to_hums_queue   = queues ['toHums']
    log_queue       = queues ['log']

    config_path     = paths ['config']
    eds_dir_path    = paths ['eds']
    

    log_config(log_queue, logLevel)
    logging.info ("Starting CANopen Process")

    ####### Bus CONTROL ##########
    bus_pwr = GPIO ('6')
    bus_pwr.set_on()

    co_network = canopen.Network()

    #system specific packages
    _plat = platform.system()

    try:
        if _plat == 'Linux':
            co_network.connect(channel='can0', bustype='socketcan')
        elif _plat == 'Windows':
            co_network.connect(bustype='kvaser', channel=0, bitrate=500000)

        logging.info ("sleeping for 2 seconds to scan the bus...")
        time.sleep (2)
    
    except OSError as k:
        logging.warning (k)
        return (1)

    
    hums_message    =   HUMSMessage ()
    co_big_object   =   ConfigDictionary(config_path, hums_message)
    nmt_handler     =   NmtHandler(co_network)
    temp_sensor     =   TempHumiditySensor ('0', co_big_object.miu)

    #check to see if all nodes are present as per config
    ids_in_config = [i for i in co_big_object.nodes_in_config]
    if (set(co_network.scanner.nodes) != set (ids_in_config)):
        absent_nodes = set (ids_in_config) - set(co_network.scanner.nodes) 
        logging.warning (f"Not all nodes present on the bus, absent nodes are: {absent_nodes}")

    process_commands.rpdo_map = co_big_object.rpdo_map  #get the FromHums RPDO mapping for the commands and pass it to the function
    process_commands.network = co_network

    for node_id, node_type in co_big_object.nodes_in_config.items():
        try:
            eds_file_name = co_big_object.eds_file [node_type]
            eds_full_path = os.path.join (eds_dir_path, eds_file_name)
            if not os.path.isfile(eds_full_path):
                raise FileNotFoundError
        except Exception as k:
            logging.warning (f'{k} for {node_type}')
            continue

        this_node = canopen.RemoteNode (node_id, eds_full_path) 
        co_network.add_node (this_node)
        
        # Add the TPDO callbacks         
        try:
            co_big_object.add_tpdo_callback (this_node)
            this_node.tpdo.read()
        except Exception:
            logging.warning (f'{node_type} at {node_id} not available for TPDO mapping')
        else:
            try:
                this_node.rpdo.read()
            except Exception:
                logging.warning (f'{node_type} at {node_id} not available for RPDO mapping')

    #updates list of nodes we monitor based on nodes added to the network
    #hence it needs to be called after all nodes are added to the network
    nmt_handler.update_node_list () 
    co_network.sync.start(CO_SYNC_INTERVAL)
    
    last = time.monotonic()

    #THE infinite loop
    while event.is_set():
        try:
            if (time.monotonic() - last) >= co_big_object.update_rate:
                last = time.monotonic()

                ### send protobuff to tohumsQ ###
                #Get Error Message
                errors = nmt_handler.check_for_errors()
                if nmt_handler.reset_requried:
                    logging.warning ('restarting the bus')
                    bus_pwr.restart ()

                #Update hums Message with error message
                hums_message.errors = errors

                #temp/humidity sensor
                temp_hum = temp_sensor.get_readings ()
                for param, value in temp_hum:
                    hums_message.add_fields (param, value)
        
                # Get status message
                msg = hums_message.get_message ()

                #Send Message
                to_hums_queue.put (msg)

                #clear the message; this clears it from co_big_object 
                #This is so that we dont keep sending data from a 'dead' node
                hums_message.clear ()

            try:
                hums_command = from_hums_queue.get_nowait ()
            except queue.Empty:
                pass
            else:
                process_commands (hums_command)
    
            time.sleep (0.5) 

        except Exception as k:
            logging.exception (k)
            break
        except KeyboardInterrupt:
            break
            
    logging.warning ("CO Stopped! - Disconnecting from CAN bus!")
    co_network.sync.stop()
    co_network.disconnect ()
    bus_pwr.close()
        
        

def process_commands (hums_command):
    '''
    Param @hums_command: a dictionary with name and value of channels to change
    '''
    #Create a dict of RPDOs that need to be sent after this:
    rpdos_to_transmit = {}

    rpdo_map = process_commands.rpdo_map
    network = process_commands.network 
    
    for command_name, command_value in hums_command.items():
        try:
            node_id = int (rpdo_map [command_name]['node'])
            channel_name = rpdo_map [command_name]['channel']
            rpdo_number = int (rpdo_map [command_name]['rpdo'])
        except Exception:
            logging.warning (f'[{command_name}] not in configuration')
            continue
        
        try:
            network [node_id].rpdo [rpdo_number][channel_name].raw = command_value
        except Exception:
            #unknown exception
            logging.debug (f'Node {node_id} RPDOs Not loaded, possibly because node is absent. Command is not processed')            
            continue
        else:
            if node_id not in rpdos_to_transmit:
                rpdos_to_transmit [node_id] = []

            if rpdo_number not in rpdos_to_transmit [node_id]:
                rpdos_to_transmit [node_id].append (rpdo_number)
       

    for node_id in rpdos_to_transmit:
        for rpdo_id in rpdos_to_transmit [node_id]:
            network [node_id].rpdo [rpdo_id].transmit () 
     
        
