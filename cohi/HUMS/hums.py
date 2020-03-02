'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Mon Mar 02 2020
Modified By: Amin Gholamzadeh
-----
Created Date: Wednesday, February 12th 2020, 2:31:55 pm

-----
HISTORY:
Date      	By	Comments
----------	---	----------------------------------------------------------
'''
# -*- coding:utf-8 -*-

import logging, os, logging.handlers, queue

def log_config(queue, level):
    h = logging.handlers.QueueHandler(queue)  # Just the one handler needed
    root = logging.getLogger()
    root.addHandler(h)
    # send all messages, for demo; no other level or filter logic applied.
    root.setLevel(level)


def process(tohumsQ, fromhumsQ, logQ, loglevel):
    log_config(logQ, loglevel)
    logging.info ("Starting HUMS Process")

    #THE infinite loop
    while True:

        if (False):  #if a command has been parsed, send it here
            cmd = {}
            fromhumsQ.put (cmd)

        try:
            status_msg = tohumsQ.get (True, 0.5)
        except queue.Empty:
            pass
        else:
            #process this 
            logging.info (status_msg)
            pass
        
        