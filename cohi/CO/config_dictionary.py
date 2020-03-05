'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Thu Mar 05 2020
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
        self._tpdo_mapping = {}        
        self.can_ids = []

        #parse json
        with open (config_path, "r") as r_file:
            self.__configjson = json.load (r_file)

        self.config_checker ()        
        logging.info (f'[{len(self.can_ids)}] node config loaded successfully')

        for module_type in co_big_object._modules:
            module_type_dict = co_big_object.modules [module_type] 
            for node_id in module_type_dict:



    def get_hums_message (self):
        return (self.__message_to_hums.copy())

    def get_callbacks_mapping (self):
        return (self.__tpdo_callback_mapping.copy())
           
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
                    self._tpdo_mapping [canId] = tpdo ##construct the self._tpdo_mapping mapping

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
            co_name = ch.name
            if co_name not in mapping:
                continue
           
            hums_name = mapping [co_name]
            if type(hums_name) == list:
                bitfield = message [co_name].raw
                for i in range (len (hums_name)):
                    if hums_name[i] is not None:
                        results [hums_name[i]] = ((bitfield >> i) & 0x1) 
            else:
                if hums_name is None:
                    continue
                try:
                    scaling = self.scaling [co_name]['scale']
                except: #no scaling is in config
                    scaling = 1
            
                results [hums_name] = message [co_name].raw * scaling
            
        return (results) 
                    
    def generic_module_cb (self, message):
        node_id = message.cob_id & 0x7f
        tpdo_id = str(message.cob_id >> 8)

        mapping = self._tpdo_mapping [node_id][tpdo_id]       
        updated_entries = self.channel_mapper (mapping= mapping, message= message)
        self.__message_to_hums.update (updated_entries)


    def camera_laser_unit_cb (self, message):
        '''
        CLU0
        190 TPDO1
        290 TPDO2
        680	TPDO3 
        681	TPDO4 
        682	TPDO5 
        683	TPDO6
        684	TPDO7
        685	TPDO8
        686	TPDO9

        CLU1
        191 TPDO1
        291 TPDO2
        690	TPDO3  
        691	TPDO4  
        692	TPDO5  
        693	TPDO6  
        694	TPDO7  
        695	TPDO8  
        696	TPDO9   ...
        '''
        module_type = "CameraLaserUnit"
        if (message.cob_id < 0x680 ):
            #tpdo1 and tpdo2
            self.generic_module_cb (message, module_type)
        else:
            #tpdo 3-9
            node_id = (message.cob_id >> 4) & (0x7) + self.__configjson[module_type]['CANIdOffset']
            tpdo_id = str(message.cob_id & 0xF) + 2

            mapping = self._modules [module_type][node_id][tpdo_id]       
            updated_entries = self.channel_mapper (mapping= mapping, message= message)
            self.__message_to_hums.update (updated_entries)