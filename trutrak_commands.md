# TRUTRAK COMMANDS  
## General Commands
### SSH into MIUs 
Dependig on which MIU you want to connect to use:  

`ssh root@ugms.local`  
`ssh root@emru.local` 

### Stopping or Starting COHI service
By default, this service is launched on startup and will turn on CAN power and start monitoring.

To start: `systemctl start miu-cohi`   
To stop: `systemctl stop miu-cohi`   
To restart: `systemctl restart miu-cohi`

### Manually Toggling CAN bus power
To power on:  
`echo high > /sys/class/gpio/gpio6/direction`

To power off:  
`echo low > /sys/class/gpio/gpio6/direction`

## Controlling CAN modules
### Switch Modules
1.  Switch Outputs  
`cansend can0 XXX#AA.BB.CC.DD` where  
XXX: 200 + CAN_ID of the node.  (0x08-0x0F)  
AA, BB, CC, DD: Value to set output 1,2,3,4 to respectively.  
*e.g. `cansend can0 208#01.01.00.00`* will activate first Switch module output 1 and 2.

2. Lamps  
`cansend can0 XXX#AA.BB.CC.DD.EE.FF.GG.HH` where  
XXX: 300 + CAN_ID of the node.  (0x08-0x0F)  
AA, BB, CC, ... : Value to set Lamps 1,2,3,... to respectively.  
*e.g. `cansend can0 308#01.01.01.01.00.00.00.00`* will activate first Switch module lamps 1 to 4.

### Enable Control Unit
1.  PC Enable  
`cansend can0 XXX#AA` where  
XXX: 200 + CAN_ID of the node.  (0x18-0x1F)  
AA : Value to set PC_Enable to.  
*e.g. `cansend can0 218#01`* will activate PC Enable.
