'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Mon Feb 24 2020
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

class co_module_address (IntEnum):
    CO_SM_ADDR0 = 0x8
    CO_CLU_ADDR0 = 0x10
    CO_ECU_ADDR0 = 0x18


class ConfigDictionary (object):
    def __init__(self, config_path):
        self.sm = {}
        self.ecu = {}
        self.clu = {}
        self.es = {}
        self.scaling = {} 
        self.can_ids = []
        self.configjson = {}

        #parse json
        with open (config_path, "r") as r_file:
            self.configjson = json.load (r_file)

        self.scaling = self.configjson ['Scaling']

        #sort SM
        for node in self.configjson['SwitchModule']['Nodes']:
            try:
                canId = (int(node)-1) + co_module_address.CO_SM_ADDR0 
                tpdo = self.configjson['SwitchModule']['Nodes'][node]['tpdo']
            except Exception as k:
                logging.warning (f"{k} - Problem parsing config for Switch Module node {node}")
            else:
                self.sm [canId] = tpdo 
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


        print (results) 
                    



    def switch_module_cb1 (self, message):
        node_id = message.cob_id & 0x7f
        mapping = self.sm [node_id]['1'] #tpdo 1        
        self.channel_mapper (mapping, message)


    def switch_module_cb2 (self, message):
        node_id = message.cob_id & 0x7f
        mapping = self.sm [node_id]['2'] #tpdo 1        
        self.channel_mapper (mapping, message)
        