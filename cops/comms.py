import  logging, os, socket

class CANcommsErrors (Exception):
	pass

NMT_COMMANDS = {
    'start': 1,
    'preop': 2,
    'stop': 3,
    'reset node': 4,
    'reset comm': 5
}

class CANcomms (object):
	BROADCAST_ID=0
	def __init__  (self, unixSocket, pcIp, pcPort, od):

		if not os.path.exists(unixSocket):
			raise CANcommsErrors("Invalid CANopend socket path!")
            
		self.unixSock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
		self.unixSock.connect(unixSocket)

		#Start All nodes 
		logging.debug ("Starting All nodes")
		self.sendNmtCommand (nodeId= self.BROADCAST_ID, state='start')

		self.objectDict = od

	def sendNmtCommand (self, nodeId, state):

		if not state in NMT_COMMANDS:
			logging.warning ("invalid command")
			return 

		command = f'[1] {nodeId:d} {state:s}'
		self.unixSock.sendall (command.encode())
		data = self.unixSock.recv (16)
		
		if not 'OK' in data.decode():
			raise CANcommsErrors (f'sendNmtCommand() - {data.decode():s}')

	def readVar (self, idxStr, subIdxStr, nodeId, varType):
		idx= self.objectDict[idxStr][subIdxStr].index
		subidx= self.objectDict[idxStr][subIdxStr].subindex
		command = f'[1] {nodeId:d} r 0x{idx:x} 0x{subidx:x} {varType:s}'
		self.unixSock.sendall (command.encode())
		data = self.unixSock.recv (16)

		if not 'OK' in data.decode():
			raise CANcommsErrors (f'readVar() - {data.decode():s}')		
			
		#TODO: Parse the 'rx data' to get the parameter
		return var
			