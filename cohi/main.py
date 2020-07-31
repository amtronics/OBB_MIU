'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Mon Mar 30 2020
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
import sys
import platform

try:
    import signal
except ImportError:
    pass

import cohi.CO as canIf
import cohi.HUMS as pcIf
import pkg_resources
from email import message_from_string


def parseArgs():
    '''Sets up argument parser for command line arguments and generates help text for -h/--help args'''
    # configure parser
    parser = argparse.ArgumentParser(
        description='CANopen HUMS Interface Application')
    parser.add_argument('--logging', choices=['debug', 'info', 'warning',
                                              'error', 'critical'], default='info', help='sets the logging level')
    parser.add_argument('config', metavar='pod_config_path',
                        help='Path to config JSON file')
    parser.add_argument('eds', metavar='module_config_dir',
                        help='EDS files directory')

    pkginfo = pkg_resources.get_distribution('COHI').get_metadata('PKG-INFO')
    msg = message_from_string(pkginfo)

    version = msg['Version']
    name = msg['Name']
    author = msg['Author']

    parser.add_argument('--version', action='version',
                        version=f'{name} v{version} - by {author} ')
    # actually parse the arguments
    args = parser.parse_args()

    return args


class processManager (object):
    CRUCIAL_PROCESS_COUNT = 2

    # system specific packages
    _plat = platform.system()

    def __init__(self, logLevel, logQ):
        self.sigterm_received = False
        self.log_level = logLevel
        self.log_q = logQ
        self.processs_list = []
        self.toHums_q = mp.Queue()
        self.fromHums_q = mp.Queue()

        if self._plat == 'Linux':
            signal.signal(signal.SIGINT, self._stop_service)
            signal.signal(signal.SIGTERM, self._stop_service)

    def _stop_service(self, sigNum, frame):
        self.sigterm_received = True

    def configure_logger(self):
        # update logging configuration:
        logging.getLogger().setLevel(self.log_level)

        # set up the log message format to give the date/time and the severity, as well as the actual message
        logging.basicConfig(
            format='[%(asctime)s][%(levelname)s][%(processName)s] %(message)s')
        logging.info("Application Started")

        #listener = logging.handlers.QueueListener (self.log_q, logging.getLogger)
        # listener.start()
        # listener.stop()

    def print_logs(self):
        try:
            record = self.log_q.get(True, 1)  # block for 1 sec

            if self._plat == 'Linux':
                return

            logger = logging.getLogger(record.name)
            # No level or filter logic applied - just do it!
            logger.handle(record)

        except queue.Empty:
            pass

    def dispatch_processes(self, eds, config):
        # ignore  sigint
        self.original_sigint_handler = signal.signal(
            signal.SIGINT, signal.SIG_IGN)

        eventHums = mp.Event()
        eventCo = mp.Event()

        kwargs = {}
        kwargs['queues'] = {'fromHums': self.fromHums_q,
                            'toHums': self.toHums_q, 'log': self.log_q}
        kwargs['event'] = eventHums
        kwargs['logLevel'] = self.log_level
        kwargs['paths'] = {'eds': eds, 'config': config}

        HUMS_process = mp.Process(
            target=pcIf.process, kwargs=kwargs, daemon=True)

        kwargs['event'] = eventCo
        CO_process = mp.Process(target=canIf.process,
                                kwargs=kwargs, daemon=True)

        self.processs_list.append((HUMS_process, eventHums))
        self.processs_list.append((CO_process, eventCo))

        logging.info("All Processes Dispatched")

    def start_processes(self):

        for p, event in self.processs_list:
            if not p.is_alive():
                event.set()
                time.sleep(1)
                p.start()

        # restore original sigint handler
        signal.signal(signal.SIGINT, self.original_sigint_handler)

    def terminate_program(self):

        for _, e in self.processs_list:
            e.clear()

        # empty Queues
        while not self.log_q.empty():
            self.print_logs()
            # self.log_q.get()

        while not self.fromHums_q.empty():
            self.fromHums_q.get_nowait()

        while not self.toHums_q.empty():
            self.toHums_q.get_nowait()

        for p, _ in self.processs_list:
            p.join()

        logging.info("all processes gracefully shutdown")

    def processes_alive(self):
        alive = 0
        for p, _ in self.processs_list:
            if p.is_alive():
                alive += 1

        return alive


def main():
    # parse arguments, then go off and do what we're here for:
    args = parseArgs()
    log_level = getattr(logging, args.logging.upper())
    log_q = mp.Queue()
    kwargs = {'eds': args.eds, 'config': args.config}

    try:
        pm = processManager(log_level, log_q)
        pm.configure_logger()
        pm.dispatch_processes(**kwargs)
        pm.start_processes()

        while not pm.sigterm_received:
            alive_process_count = pm.processes_alive()

            if alive_process_count == processManager.CRUCIAL_PROCESS_COUNT:
                pm.print_logs()

            else:  # alive_process_count < processManager.CRUCIAL_PROCESS_COUNT:
                # stop everything gracefully
                logging.warning(
                    "One or more processes have died, restarting...")

        logging.info("Process shutdown is requested...")

    except KeyboardInterrupt:
        logging.warning(
            "Terminating all processes, Keyboard Interrupt received!")

    except Exception as k:
        logging.exception(k)

    finally:
        pm.terminate_program()
        sys.exit(0)

    return


# catch handler for if we're invoked as
#
#   python <script_name>.py
#
if __name__ == '__main__':
    main()


# eof
