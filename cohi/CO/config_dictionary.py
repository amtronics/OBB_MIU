'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Fri Feb 28 2020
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

class InvalidConfigError (Exception):
    def __init__(self, message):
        self.message = message

class ConfigDictionary (object):
    def __init__(self, config_path):
        self.__message_to_hums = {}
        self.__configjson = {}
        self.modules = {}        
        self.can_ids = []
        
        #parse json
        with open (config_path, "r") as r_file:
            self.__configjson = json.load (r_file)

        self.config_checker ()        
        logging.info (f'[{len(self.can_ids)}] node config loaded successfully')

    def get_hums_message (self):
        return self.__message_to_hums       
           
    def config_checker (self):

        keywords = ['Name', 'UpdateRate', 'EDSPaths', 'Scaling']
        for k in keywords:
            if k not in self.__configjson:
                raise (InvalidConfigError(f"{k} not present"))

        self.present_module_types = []
        for item in self.__configjson:
            if (type (self.__configjson [item]) == dict) and 'Nodes' in self.__configjson [item]:
                self.present_module_types.append (item)

        if len (self.present_module_types) <= 0:
            raise (InvalidConfigError(f"No Module config Present"))

        for module_type in self.present_module_types:
            if module_type not in self.__configjson ['EDSPaths']:
                raise (InvalidConfigError(f"{module_type} not in EDSPaths"))


        #check for duplicate channel names
        self._channel_names = []
        for module_type in self.present_module_types:
            self.modules [module_type] = {}
            mod = self.__configjson[module_type]


            for node_number in mod['Nodes']:
                try:
                    canId = (int(node_number)-1) +  mod['CANIdOffset']  #json is 1-indexed. CAN-ids are 0-indexed
                    self.can_ids.append (canId)

                except KeyError:
                    raise (InvalidConfigError(f'{module_type}[CANIdOffset] not present'))
                except Exception as k:
                    raise (InvalidConfigError(f'{module_type}[CANIdOffset] not valid'))
                
                node = mod['Nodes'][node_number]

                for tpdo_number in node['tpdo']:
                    tpdo = node ['tpdo']
                    self.modules [module_type][canId] = tpdo ##construct the self.modules mapping

                    for k in tpdo[tpdo_number]:
                        map_name = tpdo [tpdo_number][k]
                        if type(map_name) != list:
                            if map_name is not None:
                                if map_name not in self._channel_names:
                                    self._channel_names.append (map_name)
                                else:
                                    raise (InvalidConfigError(f'duplicate channel name [{map_name}]'))
                        else: #if a list
                            for item in map_name:
                                if item is not None:
                                    if item not in self._channel_names:
                                        self._channel_names.append (item)
                                    else:
                                        raise (InvalidConfigError(f'duplicate channel name [{item}]'))


        self.scaling = self.__configjson ['Scaling']
        self.eds_path = self.__configjson ["EDSPaths"]
        self.update_rate =  self.__configjson ["UpdateRate"]

    def channel_mapper (self, mapping, message):
        ''''
        Very convoluted function that converts from default channel names to pod specific names
        it also does scaling
        '''

        results = {} 

        for ch in message:
            if ch.name not in mapping:
                continue
            
            map_name = mapping [ch.name]
            if type (map_name) == list:
                bitfield = message [ch.name].raw 
                for i in range (len (map_name)):
                    if (map_name[i]) != None:
                        try:
                            true_str = self.scaling [ch.name]['bits'][i]['1']
                            false_str = self.scaling [ch.name]['bits'][i]['1']
                        except:
                            true_str = True
                            false_str = False

                        results [map_name[i]] = true_str if ((bitfield >> i) & 0x1) else false_str
            else: #its not a bitfield
                if (map_name != None):
                    try:
                        scaling = self.scaling [ch.name]
                    except: #no scaling/bitmapping is in config
                        results [map_name] = message [ch.name].raw    
                    else:
                        if 'scale' in scaling:
                            results [map_name] = message [ch.name].raw * scaling['scale']
                        elif 'enum' in scaling:
                            try:
                                enumString = scaling['enum'][str(message [ch.name].raw)]
                            except:
                                enumString = str(message [ch.name].raw)

                            results [map_name] = enumString

                        else: #wrong fields in scaling
                           results [map_name] = message [ch.name].raw
                  
        return (results) 
                    
    def switch_module_cb (self, message):
        node_id = message.cob_id & 0x7f
        tpdo_id = str(message.cob_id >> 8)

        mapping = self.modules ["SwitchModule"][node_id][tpdo_id]       
        updated_entries = self.channel_mapper (mapping= mapping, message= message)
        self.__message_to_hums.update (updated_entries)
        logging.debug (updated_entries)
    
    def enable_control_unit_cb (self, message):
        node_id = message.cob_id & 0x7f
        tpdo_id = message.cob_id >> 8

        mapping = self.modules ["EnableControlUnit"][node_id][tpdo_id]         
        updated_entries = self.channel_mapper (mapping= mapping, message= message)
        self.__message_to_hums.update (updated_entries)
        logging.debug (updated_entries)
