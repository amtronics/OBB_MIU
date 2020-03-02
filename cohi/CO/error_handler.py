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

import time
from enum import IntEnum
import logging

class NodeRecoveryState (IntEnum):
    NO_ACTION_TAKEN = 0
    SENT_NMT_OPERATIONAL = 1
    SENT_NMT_RESET = 2
    SENT_BUS_RESET = 3

class NodeError (object):
    def __init__ (self, timestamp, state):
        #self.id = node_id
        self.state = state
        self.timestamp = timestamp
        self.nmt_error = ""
        self.ignore = False #further errors on this node will not trigger bus reset
        self.emcy_error = ""
        self.recovery_state = NodeRecoveryState.NO_ACTION_TAKEN #will be set to True if an NMT reset is sent to the node, next action would be a bus reset
    
    def clear (self):
        self.nmt_error = ""
        self.ignore = False
        self.emcy_error = ""
        self.recovery_state = NodeRecoveryState.NO_ACTION_TAKEN 

    def set_new_states (self, timestamp, state):
        self.state = state
        self.timestamp = timestamp            

    

class ErrorHandler (object):
    CO_HEARTBEAT_TIMEOUT_PERIOD = 10 #in seconds

    def __init__ (self, network):
        self.errors = {}
        self.nodes_list = {}
        self.network = network
        self.__reset_required = False

        for node in network:       
            self.nodes_list [node] = NodeError (
                            timestamp=network [node].nmt.timestamp,
                            state= network [node].nmt.state)

    def check_for_errors (self):

        for node in self.network:
            network_node = self.network[node]
            error_node = self.nodes_list [node]

            #if no msg from node since software start, restart bus:
            if network_node.nmt.timestamp is None:
                if not error_node.ignore:
                    self.__reset_required = True
                    error_node.ignore = True
                

            #if operational and not timedout, clear errors     
            elif ((time.time () - network_node.nmt.timestamp) < ErrorHandler.CO_HEARTBEAT_TIMEOUT_PERIOD) and (
                    network_node.nmt.state == 'OPERATIONAL'):
                
                error_node.clear () 
                continue

            #if timedout, restart the bus
            elif ((time.time () - network_node.nmt.timestamp) > ErrorHandler.CO_HEARTBEAT_TIMEOUT_PERIOD):
                if not error_node.ignore:
                    self.__reset_required = True
                    error_node.ignore = True      

            #not operational, no problem reset the node!
            elif network_node.nmt.state != 'OPERATIONAL':
                if network_node.nmt.recovery_state == NodeRecoveryState.NO_ACTION_TAKEN:
                    network_node.nmt.state = 'OPERATIONAL'
                    network_node.nmt.recovery_state += 1
                
                if network_node.nmt.recovery_state == NodeRecoveryState.SENT_NMT_OPERATIONAL:  
                    
                    network_node.nmt.recovery_state += 1
                


            
            #store current states in the object
            error_node.set_new_states(state= network_node.nmt.state, timestamp=network_node.nmt.timestamp)
