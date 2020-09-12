'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Thu Apr 02 2020
Modified By: Amin Gholamzadeh
-----
Created Date: Wednesday, April 1st 2020, 6:12:48 pm

-----
HISTORY:
Date      	By	Comments
----------	---	----------------------------------------------------------
'''
# -*- coding:utf-8 -*-
import logging
import canopen
from collections.abc import MutableMapping

class CommandHandler (object):
    def __init__(self, network, rpdo_map):
        self.network = network
        self.map = rpdo_map

    def set_defaults (self):
        '''
        send defautls from the config file to the process method
        '''
        initialise_cmd = {}
        logging.info ("Setting default settings on slaves")

        for command_name in self.map:
            command_value = self.map [command_name]['default']
            initialise_cmd [command_name] = command_value

        self.process (initialise_cmd)


    def process (self, hums_command):
        '''
        Param @hums_command: a dictionary with name and value of channels to change
        {'command1': 'value', 'laserx': {'command2: value2, command3: value3} ...}
        ''' 

        rpdos_to_update = []

        for k, v in hums_command.items():
            if isinstance (v, MutableMapping):
                cmd = {}
                for _k, _v in v.items():
                    cmd [str(k)+'.'+str(_k)] = _v
                
                self.process (cmd)
                continue
            
            try:
                settings = self.map [k] 
            except Exception:
                logging.warning (f'[{k}] not in configuration')
                continue

            try:
                node_id = int (settings['node'])
                channel_name = settings['channel']
                rpdo_number = int (settings['rpdo'])
            except Exception:
                logging.warning (f'settings for [{k}] are wrong in configuration')
                continue
            
            try:
                self.network [node_id].rpdo [rpdo_number][channel_name].raw = v
            except Exception:
                #unknown exception
                logging.warning (f'Node {node_id} possibly absent. Command is not processed')            
                continue
            else:
                if (node_id, rpdo_number) not in rpdos_to_update:
                    rpdos_to_update.append ( (node_id, rpdo_number) )

        for node_id, rpdo_id in rpdos_to_update:
            self.network [node_id].rpdo [rpdo_id].transmit () 
        
            
