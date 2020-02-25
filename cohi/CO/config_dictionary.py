'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Tue Feb 25 2020
Modified By: Amin Gholamzadeh
-----
Created Date: Friday, February 14th 2020, 10:11:39 am

-----
HISTORY:
Date      	By	Comments
----------	---	----------------------------------------------------------
'''
# -*- coding:utf-8 -*-

import json, os
from pkg_resources import resource_filename
from enum import IntEnum
import logging

class ConfigDictionary (object):
    def __init__(self, config_path):
        self.__configjson = {}
        self.scaling = {}
        self.eds_path = {} 
        self.modules = {}        
        self.can_ids = []
        self.update_rate = 0
        
        
        #parse json
        with open (config_path, "r") as r_file:
            self.__configjson = json.load (r_file)

        self.scaling = self.__configjson ['Scaling']
        self.eds_path = self.__configjson ["EDSPaths"]
        self.update_rate =  self.__configjson ["UpdateRate"]

        present_module_types = []
        for item in self.__configjson:
            if (type (self.__configjson [item]) == dict) and 'Nodes' in self.__configjson [item]:
                present_module_types.append (item)
                self.modules [item] = {}

        for module_type in present_module_types:
            for node in self.__configjson[module_type]['Nodes']:
                try:
                    canId = (int(node)-1) +  self.__configjson[module_type]['CANIdOffset']  #co_module_address.CO_SM_ADDR0 
                    tpdo = self.__configjson[module_type]['Nodes'][node]['tpdo']
                except Exception as k:
                    logging.warning (f"{k} - Problem parsing config for {module_type} node {node}")
                else:
                    self.modules [module_type][canId] = tpdo 
                    self.can_ids.append (canId)
        
        logging.info (f'[{len(self.can_ids)}] node config loaded successfully')
       

    def channel_mapper (self, mapping, message):
        ''''
        Very convoluted function that converts from default channel names to pod specific names
        it also does scaling
        '''

        results = {} 

        for ch in message:
            if ch.name not in mapping:
                continue

            if type (mapping [ch.name]) == list:
                bitfield = message [ch.name].raw 
                for i in range (len (mapping [ch.name])):
                    if (mapping [ch.name][i]) != None:
                        results [mapping [ch.name][i]] = (bitfield >> i) & 0x1
            else:
                if (mapping [ch.name] != None):
                        results [mapping [ch.name]] = message [ch.name].raw / self.scaling [ch.name]

        return (results) 
                    
    def switch_module_cb (self, message):
        node_id = message.cob_id & 0x7f
        tpdo_id = str(message.cob_id >> 8)

        mapping = self.modules ["SwitchModule"][node_id][tpdo_id]       
        should_be_added_to_pb = self.channel_mapper (mapping= mapping, message= message)
    
    def enable_control_unit_cb (self, message):
        node_id = message.cob_id & 0x7f
        tpdo_id = message.cob_id >> 8

        mapping = self.modules ["EnableControlUnit"][node_id][tpdo_id]         
        should_be_added_to_pb = self.channel_mapper (mapping, message)      