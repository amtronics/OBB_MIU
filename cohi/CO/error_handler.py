'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Mon Mar 02 2020
Modified By: Amin Gholamzadeh
-----
Created Date: Monday, March 2nd 2020, 10:42:11 am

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



class NodeError (object):
    def __init__ (self, timestamp, state):
        #self.id = node_id
        self.state = state
        self.timestamp = timestamp
        self.nmt_error = ""
        self.ignore = False
        self.emcy_error = ""
    

class ErrorHandler (object):
    def __init__ (self, network):
        self.nodes_list = {}

        for node in network:       
            self.nodes_list [node] = 

            ts = network [node].nmt.timestamp
            state = network [node].nmt.state 