'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Thu Feb 27 2020
Modified By: Amin Gholamzadeh
-----
Created Date: Wednesday, February 12th 2020, 1:27:44 pm

-----
HISTORY:
Date      	By	Comments
----------	---	----------------------------------------------------------
'''
# -*- coding:utf-8 -*-

# boilerplate for application startup:
import argparse
import logging
import os
import logging.handlers
import multiprocessing as mp
import queue
import time
import cohi.CO as canIf
import cohi.HUMS as pcIf


def parseArgs():
    '''Sets up argument parser for command line arguments and generates help text for -h/--help args'''
    # configure parser
    parser = argparse.ArgumentParser(description='Application Title Here')
    parser.add_argument('--logging', metavar='logging-level', choices=[
                        'debug', 'info', 'warning', 'error', 'critical'], default='info', help='sets the logging level')

    # actually parse the arguments
    args = parser.parse_args()

    return args


# This is the listener process top-level loop: wait for logging events
# (LogRecords)on the queue and handle them
def listener_process(q, loglevel):
    # update logging configuration:
    logging.getLogger().setLevel(loglevel)

    # set up the log message format to give the date/time and the severity, as well as the actual message
    logging.basicConfig(
        format='[%(asctime)s][%(levelname)s][%(processName)s] %(message)s')

    log_handler = logging.StreamHandler()
    # log_formatter = logging.Formatter(
    #     "%(asctime)s [%(threadName)-12.12s] [%(levelname)-5.5s]  %(message)s")
    # log_handler.setFormatter(log_formatter)

    queue_listener = logging.handlers.QueueListener(q, log_handler)
    queue_listener.start()

    logging.info("Listener Process Started")

    return queue_listener


def processes_alive(processes=[]):
    # alive = 0
    # for p in processes:
    #     alive = alive+1 if p.is_alive() else alive

    return sum([1 for p in processes if p.is_alive()])


def main():
    # parse arguments, then go off and do what we're here for:
    args = parseArgs()
    loglevel = getattr(logging, args.logging.upper())

    # Log to std error for multiprocessing. Can aid debugging issues
    # mp.log_to_stderr(logging.DEBUG)

    #print('parent process:', os.getppid())
    #print('process id:', os.getpid())

    logQ = mp.Queue()
    toHums = mp.Queue()
    fromHums = mp.Queue()

    CONFIG_PATH = os.path.join("config")
    CONFIG_FILE_NAME = "true_trak.json"

    config_file_path = os.path.join(CONFIG_PATH, CONFIG_FILE_NAME)

    HUMS_process = mp.Process(target=pcIf.process, args=(
        toHums, fromHums, logQ, loglevel, config_file_path))
    CO_process = mp.Process(target=canIf.process, args=(
        toHums, fromHums, logQ, loglevel))

    # CO_process.start()
    HUMS_process.start()

    # this will keep on printing until at least one process is alive.
    # It terminates when all processes are dead so no need for a join()
    log_listener = listener_process(logQ, loglevel)

    try:
        while processes_alive([HUMS_process, CO_process]):
            # Simple infinite loop
            time.sleep(2)
    except KeyboardInterrupt:
        pass

    HUMS_process.join()
    # CO_process.join()
    log_listener.stop()


# catch handler for if we're invoked as
#
#   python <script_name>.py
#
if __name__ == '__main__':
    main()


# eof
