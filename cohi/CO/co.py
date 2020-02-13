'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Thu Feb 13 2020
Modified By: Amin Gholamzadeh
-----
Created Date: Wednesday, February 12th 2020, 2:37:04 pm

-----
HISTORY:
Date      	By	Comments
----------	---	----------------------------------------------------------
'''
# -*- coding:utf-8 -*-

import logging, os, logging.handlers


def log_config(queue, level):
    h = logging.handlers.QueueHandler(queue)  # Just the one handler needed
    root = logging.getLogger()
    root.addHandler(h)
    # send all messages, for demo; no other level or filter logic applied.
    root.setLevel(level)


def initialise(tohumsQ, fromhumsQ, logQ, loglevel):
    log_config(logQ, loglevel)
    logging.info ("Starting CANopen Process")

