'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Wed Feb 12 2020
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
import argparse, logging, os, logging.handlers
import multiprocessing as mp
import cohi.CO as canIf
import cohi.HUMS as pcIf


def parseArgs():
  '''Sets up argument parser for command line arguments and generates help text for -h/--help args'''
  # configure parser
  parser = argparse.ArgumentParser(description='Application Title Here')
  parser.add_argument('--logging', metavar='logging-level', choices=['debug','info','warning','error','critical'], default='info', help='sets the logging level')
  
  # actually parse the arguments
  args = parser.parse_args()
      
  return args


# This is the listener process top-level loop: wait for logging events
# (LogRecords)on the queue and handle them, quit when you get a None for a
# LogRecord.
def listener_process(queue, loglevel):
    # update logging configuration:
    logging.getLogger().setLevel( loglevel ) 
    
    # set up the log message format to give the date/time and the severity, as well as the actual message
    logging.basicConfig(format='[%(asctime)s][%(levelname)s][%(processName)s] %(message)s')

    logging.info ("Listener Process Started")

    while True:
        try:
            record = queue.get()
            if record is None:  # We send this as a sentinel to tell the listener to quit.
                break
            logger = logging.getLogger(record.name)
            logger.handle(record)  # No level or filter logic applied - just do it!
        except Exception:
            import sys, traceback
            print('Whoops! Problem:', file=sys.stderr)
            traceback.print_exc(file=sys.stderr)


def main():
  # parse arguments, then go off and do what we're here for:
  args = parseArgs() 
  loglevel = getattr( logging, args.logging.upper() ) 
  
  #print('parent process:', os.getppid())
  #print('process id:', os.getpid())

  logQ = mp.Queue(-1)
  toHums = mp.Queue ()
  fromHums = mp.Queue ()

  LISTENER_process = mp.Process(target=listener_process, args=(logQ, loglevel, ))
  HUMS_process = mp.Process(target= pcIf.initialise, args=(toHums, fromHums, logQ, loglevel))
  CO_process = mp.Process(target= canIf.initialise, args=(toHums, fromHums, logQ, loglevel))

  LISTENER_process.start()
  CO_process.start()
  HUMS_process.start()

  HUMS_process.join()
  CO_process.join()

  logQ.put_nowait(None)
  LISTENER_process.join()


  return


  
# catch handler for if we're invoked as 
#
#   python <script_name>.py
#
if __name__ == '__main__':
  main()
  

# eof