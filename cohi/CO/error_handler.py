'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Mon Mar 30 2020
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


class ReportCodes (Enum):
    OK = "Slave OK, nothign to report"
    SLAVE_NON_OPERATIONAL = "Slave is not Operational"
    SLAVE_ABSENT = "Slave is not on the network"
    BUS_RESTART = "Restarting the bus"
    SLAVE_RESTART = "Restarting the Slave"

class RemedialActions (IntEnum):
    SET_OPERATIONAL = 1,
    RESET_DEVICE = 2,
    RESET_BUS = 3,
    IGNORE = 4


class HBStorer (object):
    def __init__(self, time=None, state=None):
        self.time = time
        self.state = state
        self._condition = ReportCodes.OK
        self.fix = RemedialActions.SET_OPERATIONAL

    @property
    def condition (self):
        return self._condition

    @condition.setter 
    def condition (self, new_condition):
        if new_condition in ReportCodes:
            self._condition = new_condition
        else:
            raise ValueError ("Invalid Code")


class NMTManager (object):
    NODE_BOOT_TIME = 5 #seconds
    HB_TIMEOUT_PERIOD = 10#seconds
    CO_SYNC_INTERVAL = 0.5 #seconds

    def __init__ (self, network):
        self.network = canopen.Network() #######REMOVE THIS
        #self.network = network #####ADD THIS
        self.past_hb = {}
        self._restart_required = False
        self.is_initialised = False

    def start (self):
        '''
        Returns 1 when manager is ready
        Could be placed in a while loop
        '''

        self.state = 0

        if self.state == 0:
            #Reset all node to a know state
            self.network.nmt.state = 'RESET COMMUNICATION'
            self.network.nmt.state = 'RESET'
            self.__command_time = time.monotonic ()
            self.state = 1
            logging.info ("waiting for slave boot-ups")
        
        if self.state == 1:
            #wait for command to finish and nodes to reset
            if time.monotonic() > self.__command_time + self.NODE_BOOT_TIME:
                self.state = 2
        
        if self.state == 2:
            #bring known nodes (based on config) to operational
            #do not send as a broadcast, only bring the known nodes
            for node_id in self.network:
                self.past_hb [node_id] = HBStorer (
                    time= self.network.nodes [node_id].nmt.timestamp,
                    state= self.network.nodes [node_id].nmt.state
                )

                self.network.nodes [node_id].nmt.state = 'OPERATIONAL'
            
            self.__command_time = time.monotonic ()       
            self.state = 3
        
        if self.state == 3:
            #wait for command
            if time.monotonic() > self.__command_time + 0.5 :
                self.state == 4

        if self.state == 4:
            self.is_initialised = True
            self.network.sync.start(self.CO_SYNC_INTERVAL)



            return 1
        else:
            return 0


    @property
    def reset_requried (self):
        if (self._restart_required):
            self._restart_required = False
            self._error_report.update ({'bus': RemedialActions.RESET_BUS.value})
            self.is_initialised = False
            self.network.sync.stop()
            return True
        else:
            return False



    def manage (self):

        if not self.is_initialised :
            self.start ()
            return

        self._error_report = {}

        #### The main checking loop ####
        for node in self.network.nodes:
            current_state = node.nmt.state
            current_timestamp = node.nmt.timestamp
            node_id = node.node_id

            ##logic ##
            if self.past_hb [node_id].condition == ReportCodes.OK:
                if current_state != 'OPERATIONAL':
                    self.past_hb [node_id].condition = ReportCodes.SLAVE_NON_OPERATIONAL

                elif current_timestamp == None:
                    self.past_hb [node_id].condition = ReportCodes.SLAVE_ABSENT
                    
                elif time.time () >= current_timestamp + self.HB_TIMEOUT_PERIOD:
                    self.past_hb [node_id].condition = ReportCodes.SLAVE_ABSENT

                else:
                    #slave is fine 
                    self.past_hb [node_id].fix = RemedialActions.SET_OPERATIONAL


            elif self.past_hb [node_id].condition == ReportCodes.SLAVE_NON_OPERATIONAL:
                #node is in non-operational state
                if current_state  == 'OPERATIONAL':
                    #node recovered
                    self.past_hb [node_id].condition = ReportCodes.OK
                
                else:
                    #remedial actions
                    if self.past_hb [node_id].fix == RemedialActions.IGNORE:
                        continue

                    self._error_report.update ({node_id: ReportCodes.SLAVE_NON_OPERATIONAL.value})

                    if self.past_hb [node_id].fix == RemedialActions.SET_OPERATIONAL:
                        #set operational
                        node.nmt.state = 'OPERATIONAL'
                        self.past_hb [node_id].fix = RemedialActions.RESET_DEVICE
                    
                    if self.past_hb [node_id].fix == RemedialActions.RESET_DEVICE:
                        node.nmt.state = 'RESET'
                        self.past_hb [node_id].fix = RemedialActions.RESET_BUS
                    
                    if self.past_hb [node_id].fix == RemedialActions.RESET_BUS:
                        self._restart_required = True
                        self.past_hb [node_id].fix = RemedialActions.IGNORE
                    
                
            
            elif self.past_hb [node_id].condition == ReportCodes.SLAVE_ABSENT:
                if current_timestamp == None: 
                    self.past_hb [node_id].fix = RemedialActions.IGNORE

                elif (time.time () > current_timestamp + self.HB_TIMEOUT_PERIOD):
                    if self.past_hb [node_id].fix != RemedialActions.IGNORE:
                        self._error_report.update ({node_id: ReportCodes.SLAVE_ABSENT.value})
                        self.past_hb [node_id].fix = RemedialActions.IGNORE
                        self._restart_required  = True
                    
                else:
                    #node cameback from the dead
                    self.past_hb [node_id].condition = ReportCodes.OK

                    try:
                        node.tpdo.read ()
                        node.rpdo.read ()
                    except Exception:
                        logging.warning (f'{node_id} cannot be added to PDO mappings')
                

            
            self.past_hb [node_id].time = current_timestamp
            self.past_hb [node_id].state = current_state

            return (self._error_report.copy())

            
            


        

