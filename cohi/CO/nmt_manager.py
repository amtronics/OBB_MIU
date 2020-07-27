'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Thu Apr 02 2020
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
from cohi.CO.command_handler import CommandHandler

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
    HB_TIMEOUT_PERIOD = 5 #seconds
    CO_SYNC_INTERVAL = 0.5 #seconds

    def __init__ (self, network):
        self.network = network 
        self.past_hb = {}
        self._restart_required = False
        self._sync_disabled = True
        self.state = 'UNINITIALISED'


    def prepare_bus (self):

        if self.state == 'UNINITIALISED':
            #Reset all node to a know state
            logging.info ("Starting the NMT Manager")
            self.network.nmt.state = 'RESET COMMUNICATION'
            self.network.nmt.state = 'RESET'
            time.sleep (self.NODE_BOOT_TIME)
            self.state = 'SET_OPERATIONAL'



    def start_bus (self):    
        '''
        prepare_bus () should be called before this function
        '''

        if self.state == 'SET_OPERATIONAL':
            #bring known nodes (based on config) to operational
            #do not send as a broadcast, only bring the known nodes
            for node_id in self.network:

                if node_id not in self.past_hb:
                    #creating the heartbeat storer only if it already doesnt exist
                    #if it exist, we dont wanna overwrite it as it contains state information
                    self.past_hb [node_id] = HBStorer (
                        time= self.network.nodes [node_id].nmt.timestamp,
                        state= self.network.nodes [node_id].nmt.state
                    )

                self.network.nodes [node_id].nmt.state = 'OPERATIONAL'

            time.sleep (0.5)
            self.network.sync.start(self.CO_SYNC_INTERVAL)
            self._sync_disabled = False
            self.state = 'INITIALISED'
        

    @property
    def reset_required (self):
        if (self._restart_required):
            self._restart_required = False
            self.state = 'UNINITIALISED'
            try:
                self.network.sync.stop()
            except Exception:
                pass

            return True
        else:
            return False



    def manage (self):

        #wille raise an exception if there's a fatal error in receiving thread
        self.network.check ()

        self._error_report = {}  
        nodes_on_bus = 0

        #### The main checking loop ####
        for node_id in self.network:
            node = self.network.nodes [node_id]
            current_state = node.nmt.state
            current_timestamp = node.nmt.timestamp
            
            logging.debug (
                f'{node_id}: {current_state}, ' + 
                f'{current_timestamp} ,{self.past_hb [node_id].condition}, {self.past_hb [node_id].fix} ')

            ##logic ##
            if self.past_hb [node_id].condition == ReportCodes.OK:
                nodes_on_bus += 1
                self.past_hb [node_id].fix = RemedialActions.SET_OPERATIONAL

                if current_state != 'OPERATIONAL':
                    self.past_hb [node_id].condition = ReportCodes.SLAVE_NON_OPERATIONAL

                elif current_timestamp == None:
                    self.past_hb [node_id].condition = ReportCodes.SLAVE_ABSENT
                    
                elif time.time () >= current_timestamp + self.HB_TIMEOUT_PERIOD:
                    self.past_hb [node_id].condition = ReportCodes.SLAVE_ABSENT

                else:
                    #slave is fine 
                    pass


            elif self.past_hb [node_id].condition == ReportCodes.SLAVE_NON_OPERATIONAL:
                nodes_on_bus += 1

                #node is in non-operational state
                if current_state  == 'OPERATIONAL':
                    #node recovered
                    self.past_hb [node_id].condition = ReportCodes.OK
                
                else:
                    #remedial actions
                    if self.past_hb [node_id].fix != RemedialActions.IGNORE:    

                        self._error_report.update ({
                            'component': node_id, 
                            'message': ReportCodes.SLAVE_NON_OPERATIONAL.value
                            })

                        if self.past_hb [node_id].fix == RemedialActions.SET_OPERATIONAL:
                            #set operational
                            node.nmt.state = 'OPERATIONAL'
                            self.past_hb [node_id].fix = RemedialActions.RESET_DEVICE
                        
                        elif self.past_hb [node_id].fix == RemedialActions.RESET_DEVICE:
                            node.nmt.state = 'RESET'
                            self.past_hb [node_id].fix = RemedialActions.RESET_BUS
                        
                        elif self.past_hb [node_id].fix == RemedialActions.RESET_BUS:
                            self._restart_required = True
                            self.past_hb [node_id].fix = RemedialActions.IGNORE
            
            elif self.past_hb [node_id].condition == ReportCodes.SLAVE_ABSENT:
                if current_timestamp == None or  (
                    time.time () > current_timestamp + self.HB_TIMEOUT_PERIOD):
                    
                    if self.past_hb [node_id].fix != RemedialActions.IGNORE:
                        self._error_report.update ({
                            'component': node_id, 
                            'message': ReportCodes.SLAVE_ABSENT.value
                            })

                        self.past_hb [node_id].fix = RemedialActions.IGNORE
                        self._restart_required  = True
                    
                else:
                    #node cameback from the dead
                    self.past_hb [node_id].condition = ReportCodes.OK
                    logging.info (f"Slave {node_id} is back on the bus")

                    try:
                        node.tpdo.read ()
                        node.rpdo.read ()
                    except Exception:
                        logging.warning (f'{node_id} cannot be added to PDO mappings')
                
            
            self.past_hb [node_id].time = current_timestamp
            self.past_hb [node_id].state = current_state


        ## IF no node on the bus, disable sending sync as this causes
        ## bus_off error 
        if not nodes_on_bus:
            if not self._sync_disabled:
                try:
                    self.network.sync.stop ()
                except:
                    pass

                self._sync_disabled = True

        else:
            if self._sync_disabled:
                self.network.sync.start (self.CO_SYNC_INTERVAL) 

        if self._restart_required  == True:
            self._error_report.update ({
                'component': 'bus', 
                'message': ReportCodes.BUS_RESTART.value
                })
        
        return (self._error_report.copy())

            
            


        

