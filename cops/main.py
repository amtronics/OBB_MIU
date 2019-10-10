'''
Author: Amin Gholamzadeh
Copyright (c) 2019 Omnicom Balfour Beatty
-----
Last Modified: Mon Sep 09 2019
Modified By: Amin Gholamzadeh
-----
Created Date: Thursday, August 29th 2019, 1:49:01 pm

-----
HISTORY:
Date      	By	Comments
----------	---	----------------------------------------------------------
'''
# -*- coding:utf-8 -*-

# boilerplate for application startup:
import argparse, logging
import time

from comms import CANcomms
from canopen.objectdictionary.eds import import_eds


# set up the log message format to give the date/time and the severity, as well as the actual message
logging.basicConfig(format='[%(asctime)s][%(levelname)s] %(message)s', level=logging.DEBUG)

def parseArgs():
  '''Sets up argument parser for command line arguments and generates help text for -h/--help args'''
  # configure parser
  parser = argparse.ArgumentParser(description='Application Title Here')
  parser.add_argument('--logging', metavar='logging-level', choices=['debug','info','warning','error','critical'], default='info', help='sets the logging level')
  parser.add_argument('--socket', metavar='socket-path', help='Unix Socket Path', required= False, default="/tmp/CO_command_socket3")
  parser.add_argument('--od', metavar='od-path', help='Object dict Path', required= False, default='/home/pi/CANopenSocket/canopend/objDict/_project.eds')
  parser.add_argument('--pcip', metavar='pc-ipaddress', help='PC IP Address to send data to', required= False, default="192.168.1.3")
  parser.add_argument('--pcport', metavar='pc-port', help='PC Port Number to send dat ato', required= False, default="12345")
  

  # actually parse the arguments
  args = parser.parse_args()
    
  # update logging configuration:
  logging.getLogger().setLevel( getattr( logging, args.logging.upper() ) )
  # dump arguments parsed, including default values
  logging.debug( 'parsed arguments: {}'.format( args ) )
  
  return args
  
def main():
  # parse arguments, then go off and do what we're here for:
	args = parseArgs() 
	masterODPath = args.od 

	objectDict = import_eds (masterODPath, 0)
	CANcomms (args.socket, args.pcip, args.pcport, objectDict)


	
	idx=od['SM1_RX_default']['SWITCH_LINES'].index
	subidx=od['SM1_RX_default']['SWITCH_LINES'].subindex
	nodeid = 8
	command = f'[2] {nodeid:d} write 0x{idx:x} 0x{subidx:x} i8 0xA'
	print (command)
	client.sendall (command.encode())
	data = client.recv (1024)
	print (data.decode())


	#client.close()
	return


  
# catch handler for if we're invoked as 
#
#   python <script_name>.py
#
if __name__ == '__main__':
  main()
  

# eof
