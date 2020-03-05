'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Thu Mar 05 2020
Modified By: Amin Gholamzadeh
-----
Created Date: Monday, March 2nd 2020, 10:42:11 am

-----
HISTORY:
Date      	By	Comments
----------	---	----------------------------------------------------------
'''
# -*- coding:utf-8 -*-

import time, canopen
from enum import IntEnum, Enum
import logging

class NodeRecoveryState (IntEnum):
    SEND_NMT_OPERATIONAL = 1
    SEND_NMT_RESET = 2
    SEND_BUS_RESET = 3
    UNSPECIFIED = 4

class ErrorReportCodes (Enum):
    OK = "OK"
    HEARTBEAT_TIMEDOUT = "Heartbeat timedout"
    NO_HEARTBEAT = "No heartbeats received"
    NON_OPERATIONAL = "Not in CANopen Operational mode"
    NMT_RESET = "Resetting device"
    BUS_RESET = "Resetting CAN bus"

def restart_can_bus ():
    #TODO: write this function
    logging.warning ("restarting can bus!")

class ErrorObject (object):
    def __init__ (self, node_id):
        self.module = node_id
        self.errorReportCode = ErrorReportCodes.OK
    
    @property
    def get_message (self):
        return ({str(self.module): self.errorReportCode.value} )



class NodeError (object):
    def __init__ (self, timestamp, state, node_id):
        self.id = node_id
        self.state = state
        self.timestamp = timestamp
        self.nmt_error = ErrorObject (self.id)
        self.ignore_for_reset = False #further errors on this node will not trigger bus reset
        self.emcy_error = ErrorObject (self.id)
        self.recovery_state = NodeRecoveryState.SEND_NMT_OPERATIONAL 
    
    def clear (self):
        self.nmt_error = ErrorObject (self.id)
        self.ignore_for_reset = False
        self.emcy_error = ErrorObject (self.id)
        self.recovery_state = NodeRecoveryState.SEND_NMT_OPERATIONAL 

    def set_new_states (self, timestamp, state):
        self.state = state
        self.timestamp = timestamp            

    

class NmtHandler (object):
    CO_HEARTBEAT_TIMEOUT_PERIOD = 10 #in seconds

    def __init__ (self, network, tpdo_callback_mappings):
        self.nodes_list = {}
        self.network = network
        self.__reset_required = False
        self.tpdo_mapping = tpdo_callback_mappings
        

    def update_node_list (self):
        for node in self.network:
            self.nodes_list [node] = NodeError (
                        timestamp= self.network [node].nmt.timestamp,
                        state= self.network [node].nmt.state,
                        node_id = node)

    def add_tpdo_callback (self, node, module_type):
        node.tpdo.read()
        if module_type == "SwitchModule":
            for i in range (1, 3):
                node.tpdo[i].add_callback (self.tpdo_mapping ["SwitchModule"])
        
        elif module_type == "EnableControlUnit":
            for i in range (1, 3):
                node.tpdo[i].add_callback (self.tpdo_mapping ["EnableControlUnit"])

        elif module_type == "CameraLaserModule":
            for i in range (1, 10):
                node.tpdo[i].add_callback (self.tpdo_mapping ["CameraLaserModule"])

        else:
            logging.warning (f'No TPDO callbacks are available for {module_type}')


      

    def check_for_errors (self):
        self.errors_to_report = {}
        
        for node in self.network:
            network_node = self.network[node]
            error_node = self.nodes_list [node]
            nmt_error = error_node.nmt_error #ErrorObject

            #if no msg from node since software start, restart bus:
            if network_node.nmt.timestamp is None:
                if not error_node.ignore_for_reset:
                    self.__reset_required = True
                    error_node.ignore_for_reset = True
                
                if nmt_error.errorReportCode != ErrorReportCodes.NO_HEARTBEAT:
                    nmt_error.errorReportCode = ErrorReportCodes.NO_HEARTBEAT
                    self.errors_to_report.update (nmt_error.get_message)
                

            #if operational and not timedout, clear errors     
            elif ((time.time () - network_node.nmt.timestamp) < NmtHandler.CO_HEARTBEAT_TIMEOUT_PERIOD) and (
                    network_node.nmt.state == 'OPERATIONAL'):
                
                error_node.clear () 
                continue

            #if timedout, restart the bus
            elif ((time.time () - network_node.nmt.timestamp) > NmtHandler.CO_HEARTBEAT_TIMEOUT_PERIOD):
                if not error_node.ignore_for_reset:
                    self.__reset_required = True
                    error_node.ignore_for_reset = True      
                
                if nmt_error.errorReportCode != ErrorReportCodes.HEARTBEAT_TIMEDOUT:
                    nmt_error.errorReportCode = ErrorReportCodes.HEARTBEAT_TIMEDOUT
                    self.errors_to_report.update (nmt_error.get_message)


            #not operational, no problem reset the node!
            elif network_node.nmt.state != 'OPERATIONAL':
                if error_node.recovery_state == NodeRecoveryState.SEND_NMT_OPERATIONAL:
                    network_node.nmt.state = 'OPERATIONAL'
                    error_node.recovery_state = NodeRecoveryState.SEND_NMT_RESET
                
                elif error_node.recovery_state == NodeRecoveryState.SEND_NMT_RESET:  
                    network_node.nmt.send_command (canopen.nmt.NMT_COMMANDS ['RESET'])
                    error_node.recovery_state = NodeRecoveryState.SEND_BUS_RESET

                    if nmt_error.errorReportCode != ErrorReportCodes.NMT_RESET:
                        nmt_error.errorReportCode = ErrorReportCodes.NMT_RESET
                        self.errors_to_report.update (nmt_error.get_message)


                elif error_node.recovery_state == NodeRecoveryState.SEND_BUS_RESET:  
                    self.__reset_required = True
                    error_node.ignore_for_reset = True
                    error_node.recovery_state = NodeRecoveryState.SEND_NMT_OPERATIONAL


                else: #shouldnt get here
                    error_node.recovery_state = NodeRecoveryState.SEND_NMT_OPERATIONAL
            
            #if node was not present but now is, add the tpdo callback for it
            if (error_node.timestamp is None) and (network_node.nmt.timestamp is not None) :
                self.add_tpdo_callback (network_node, )
            



            #store current states in the object
            error_node.set_new_states(state= network_node.nmt.state, timestamp=network_node.nmt.timestamp)

        if (self.__reset_required):
            self.__reset_required = False
            self.errors_to_report.update ({'bus': ErrorReportCodes.BUS_RESET.value})

            restart_can_bus ()
        
        if (self.errors_to_report):
            return ({'error': self.errors_to_report})
        else:
            return None