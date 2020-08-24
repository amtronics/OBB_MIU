'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Wed Apr 15 2020
Modified By: Amin Gholamzadeh
-----
Created Date: Friday, February 14th 2020, 10:11:39 am

-----
HISTORY:
Date      	By	Comments
----------	---	----------------------------------------------------------
'''
# -*- coding:utf-8 -*-

import json
import os
import time
from pkg_resources import resource_filename
from enum import IntEnum
import logging
import functools


def rsetattr(obj, attr, val):
    pre, _, post = attr.rpartition('.')
    return setattr(rgetattr(obj, pre) if pre else obj, post, val)


def rgetattr(obj, attr, *args):
    def _getattr(obj, attr):
        return getattr(obj, attr, *args)
    return functools.reduce(_getattr, [obj] + attr.split('.'))


class HUMSMessage (object):
    def __init__(self):
        self.__dict__ = {}
        self.left_laser_status = DictObj()
        self.right_laser_status = DictObj()
        self.miu_state = DictObj()
        self.miu_errors = {}

    def get_message(self):
        if not self.right_laser_status.dictionary:
            del self.right_laser_status
        if not self.left_laser_status.dictionary:
            del self.left_laser_status
        if not self.miu_errors:
            del self.miu_errors

        self.timestamp = time.strftime("%d/%m/%Y %H:%M:%S")
        return (self.__dict__.copy())

    def clear(self):
        self.__init__()

    def add_fields(self, param, value):
        self.__dict__[param] = value


class DictObj (object):
    def __init__(self):
        self.__dict__ = {}

    def __repr__(self):
        return (f'{self.__dict__}')

    @property
    def dictionary(self):
        return self.__dict__


class InvalidConfigError (Exception):
    def __init__(self, message):
        self.message = message


class ConfigDictionary (object):
    def __init__(self, config_path, hums_message):
        self.hums_message = hums_message
        self.__configjson = {}  # the raw json as dict
        self._tpdo_mapping = {}  # used by tpdo callbacks
        self.nodes_in_config = {}  # nodes on the bus

        # parse json
        with open(config_path, "r") as r_file:
            self.__configjson = json.load(r_file)

        self.config_checker()
        logging.info(
            f'[{len(self.nodes_in_config)}] node config loaded successfully')

    def config_checker(self):

        keywords = ['UpdateRate', 'EDSPaths',
                    'Scaling', 'FromHums', 'MainInterfaceUnit']
        for k in keywords:
            if k not in self.__configjson:
                raise (InvalidConfigError(f"{k} not present"))

        self.present_module_types = []
        for item in self.__configjson:
            if (type(self.__configjson[item]) == dict) and 'Nodes' in self.__configjson[item]:
                self.present_module_types.append(item)

        if len(self.present_module_types) <= 0:
            raise (InvalidConfigError(f"No Module config Present"))

        for module_type in self.present_module_types:
            if module_type not in self.__configjson['EDSPaths']:
                raise (InvalidConfigError(f"{module_type} not in EDSPaths"))

        # check for duplicate channel names
        self._channel_names = []
        for module_type in self.present_module_types:
            mod = self.__configjson[module_type]
            for node_number in mod['Nodes']:
                try:
                    canId = int(node_number)
                    self.nodes_in_config[canId] = module_type

                except Exception as k:
                    raise (InvalidConfigError(
                        f'{module_type}- Node number {node_number} not valid'))

                node = mod['Nodes'][node_number]

                for tpdo_number in node['tpdo']:
                    tpdo = node['tpdo']
                    # construct the self._tpdo_mapping mapping
                    self._tpdo_mapping[canId] = tpdo

                    for k in tpdo[tpdo_number]:
                        map_name = tpdo[tpdo_number][k]
                        if type(map_name) != list:
                            if map_name is not None:
                                if map_name not in self._channel_names:
                                    self._channel_names.append(map_name)
                                else:
                                    raise (InvalidConfigError(
                                        f'duplicate channel name [{map_name}]'))
                        else:  # if a list
                            for item in map_name:
                                if item is not None:
                                    if item not in self._channel_names:
                                        self._channel_names.append(item)
                                    else:
                                        raise (InvalidConfigError(
                                            f'duplicate channel name [{item}]'))

        # check FromHums Tree
        keys_to_check = ['node', 'channel', 'rpdo', 'default']
        rpdo_map = self.__configjson['FromHums']
        for command in rpdo_map:
            keys_present = [k for k in rpdo_map[command]]
            if not all(elem in keys_present for elem in keys_to_check):
                logging.warning(keys_present, command)
                raise (InvalidConfigError('FromHums'))

        self.scaling = self.__configjson['Scaling']
        self.eds_file = self.__configjson["EDSPaths"]
        self.update_rate = self.__configjson["UpdateRate"]
        self.rpdo_map = self.__configjson['FromHums']
        self.miu = self.__configjson['MainInterfaceUnit']

    def channel_mapper(self, mapping, message):
        ''''
        Very convoluted function that converts from default channel names to pod specific names
        it also handles scaling
        '''

        for ch in message:
            co_name = ch.name
            if co_name not in mapping:
                continue

            hums_name = mapping[co_name]
            if type(hums_name) == list:
                bitfield = message[co_name].raw
                for i in range(len(hums_name)):
                    if hums_name[i] is not None:
                        #results [hums_name[i]] = ((bitfield >> i) & 0x1)
                        rsetattr(self.hums_message,
                                 hums_name[i], ((bitfield >> i) & 0x1))
            else:
                if hums_name is None:
                    continue
                try:
                    scaling = self.scaling[co_name]['scale']
                except Exception:  # no scaling is in config
                    scaling = 1

                #results [hums_name] = message [co_name].raw * scaling
                rsetattr(self.hums_message, hums_name,
                         message[co_name].raw * scaling)

        # return (results)

    def add_tpdo_callback(self, node):
        '''
        Param @node: RemoteNode object 
        '''

        module_type = self.nodes_in_config[node.id]
        if module_type == "SwitchModule":
            for i in range(1, 3):
                node.tpdo[i].add_callback(self.tpdo_callback)

        elif module_type == "EnableControlUnit":
            for i in range(1, 3):
                node.tpdo[i].add_callback(self.tpdo_callback)

        elif module_type == "CameraLaserUnit":
            for i in range(1, 10):
                node.tpdo[i].add_callback(self.tpdo_callback)

        elif module_type == "EmergencyStopModule":
            for i in range(1, 3):
                node.tpdo[i].add_callback(self.tpdo_callback)

        elif module_type == "TemperatureHumiditySensor":
            for i in range(1, 2):
                node.tpdo[i].add_callback(self.tpdo_callback)

        else:
            logging.warning(
                f'No TPDO callbacks are available for {module_type}')

    def tpdo_callback(self, message):
        if (message.cob_id < 0x680):
            # tpdos 0x180, 0x280, 0x380, 0x480 (+node_ids) for all modules
            node_id = message.cob_id & 0x7f
            tpdo_id = str(message.cob_id >> 8)
        else:
            # CLU TPDOs 3-9
            # get the lowest node-id of a clu unit from config
            clu_can_id_offset = min(
                [i for i in self.nodes_in_config if (
                    self.nodes_in_config[i] == 'CameraLaserUnit')
                 ])

            node_id = ((message.cob_id >> 4) & (0x7)) + clu_can_id_offset
            tpdo_id = str((message.cob_id & 0xF) + 3)

        logging.debug(f'TPDO {tpdo_id} from {node_id}')
        mapping = self._tpdo_mapping[node_id][tpdo_id]
        #updated_entries = self.channel_mapper (mapping= mapping, message= message)
        self.channel_mapper(mapping=mapping, message=message)

        # CLU0
        # 190 TPDO1         290 TPDO2         680	TPDO3         681	TPDO4
        # 682	TPDO5         683	TPDO6        684	TPDO7        685	TPDO8
        # 686	TPDO9

        # CLU1
        # 191 TPDO1        291 TPDO2        690	TPDO3          691	TPDO4
        # 692	TPDO5          693	TPDO6          694	TPDO7          695	TPDO8
        # 696	TPDO9   ...
