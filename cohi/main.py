'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Tue Mar 10 2020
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
import queue, time
import cohi.CO as canIf
import cohi.HUMS as pcIf
import pkg_resources 
from email import message_from_string


def parseArgs():
  '''Sets up argument parser for command line arguments and generates help text for -h/--help args'''
  # configure parser
  parser = argparse.ArgumentParser(description='Application Title Here')
  parser.add_argument('--logging', choices=['debug','info','warning','error','critical'], default='info', help='sets the logging level')
  parser.add_argument('--config', required=False, default="C:/CodeRepository/NMT/NMT_MIU/config/pod_config.json", help='Path to config JSON file')
  parser.add_argument('--eds', required=False, default="C:/CodeRepository/NMT/NMT_MIU/config", help='EDS files directory')

  pkginfo = pkg_resources.get_distribution ('COHI').get_metadata ('PKG-INFO')
  msg = message_from_string (pkginfo)

  version = msg ['Version']
  name =  msg ['Name']
  author  = msg ['Author']

  parser.add_argument('--version', action='version', version=f'{name} v{version} - by {author} ')
  # actually parse the arguments
  args = parser.parse_args()
      
  return args


# This is the listener process top-level loop: wait for logging events
# (LogRecords)on the queue and handle them
def listener_process(q, loglevel, process_list):
    # update logging configuration:
    logging.getLogger().setLevel( loglevel ) 
    
    # set up the log message format to give the date/time and the severity, as well as the actual message
    logging.basicConfig(format='[%(asctime)s][%(levelname)s][%(processName)s] %(message)s')
  
    logging.info ("Listener Process Started")

    num_alive_processes = True
    while num_alive_processes:
        num_alive_processes = processes_alive(process_list)
        try:
            record = q.get(True, 1) #block for 1 sec
            logger = logging.getLogger(record.name)
            logger.handle(record)  # No level or filter logic applied - just do it!

            if num_alive_processes < 2:
              raise KeyboardInterrupt
            
        except queue.Empty:
          pass
        except KeyboardInterrupt:
          logging.warning ("Terminating all processes, might lose data!")
          for i in process_list:
            i.terminate ()
          break
          
        except Exception as k:
          logging.exception (k)


def processes_alive(processes=[]):
  alive = 0
  for p in processes:
    alive = alive+1 if p.is_alive() else alive

  return alive


def main():
  # parse arguments, then go off and do what we're here for:
  args = parseArgs() 
  loglevel = getattr( logging, args.logging.upper() ) 
  eds_dir_path = args.eds 
  config_path = args.config

  #print('parent process:', os.getppid())
  #print('process id:', os.getpid())

  logQ = mp.Queue()
  toHums = mp.Queue ()
  fromHums = mp.Queue ()

 # LISTENER_process = mp.Process(target=listener_process, args=(logQ, loglevel, ))
  HUMS_process = mp.Process(target= pcIf.process, args=(toHums, fromHums, logQ, loglevel))
  CO_process = mp.Process(target= canIf.process, args=(toHums, fromHums, logQ, loglevel, eds_dir_path, config_path))

#  LISTENER_process.start()
  CO_process.start()
  HUMS_process.start()

  #this will keep on printing until at least one process is alive.
  #It terminates when all processes are dead so no need for a join()
  listener_process(logQ, loglevel, [HUMS_process, CO_process])

  #HUMS_process.join()
  #CO_process.join()

  return


  
# catch handler for if we're invoked as 
#
#   python <script_name>.py
#
if __name__ == '__main__':
  main()
  

# eof