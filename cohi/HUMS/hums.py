'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Sun Mar 22 2020
Modified By: Amin Gholamzadeh
-----
Created Date: Wednesday, February 12th 2020, 2:31:55 pm

-----
HISTORY:
Date      	By	Comments
----------	---	----------------------------------------------------------
'''
# -*- coding:utf-8 -*-

import logging, os, logging.handlers, queue, sys

def log_config(queue, level):
    h = logging.handlers.QueueHandler(queue)  # Just the one handler needed
    root = logging.getLogger()
    root.addHandler(h)
    # send all messages, for demo; no other level or filter logic applied.
    root.setLevel(level)


def process(queues, event, logLevel):
    
    from_hums_queue = queues ['fromHums']
    to_hums_queue   = queues ['toHums']
    log_queue       = queues ['log']

    log_config(log_queue, logLevel)
    logging.info ("Starting HUMS Process")

    #THE infinite loop
    while event.is_set():
        try:
            if (False):  #if a command has been parsed, send it here
                cmd = {}
                from_hums_queue.put (cmd)

            try:
                status_msg = to_hums_queue.get (True, 0.5)
            except queue.Empty:
                pass
            else:
                #process this 
                logging.info (status_msg)
                pass
                
        except Exception as k:
            logging.warning (k)
            break
        
        except KeyboardInterrupt:     
            break 
    
    logging.warning ("HUMS Stopped!")