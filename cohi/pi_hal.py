'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Tue Mar 31 2020
Modified By: Amin Gholamzadeh
-----
Created Date: Monday, March 16th 2020, 9:43:44 am

-----
HISTORY:
Date      	By	Comments
----------	---	----------------------------------------------------------
'''
# -*- coding:utf-8 -*-
import logging
import os
import time
import platform


class HAL (object):
    '''
    This class uses sysfs to access GPIOs, LEDs, ADCs and other 
    Hardware peripherals on the host platform (RPi)
    ** This is not applicable for windows **
    '''
    @property
    def sysfs_path(self):
        return self._sysfs_path

    def __init__(self, sysfs_path):
        self._sysfs_path = sysfs_path
        self._on = False
        # system specific packages
        self._plat = platform.system()

    def _get_parameters(self, param):
        _result = None
        if self._plat == 'Linux':
            try:
                param_path = os.path.join(self._sysfs_path, param)
                with open(param_path, 'r') as f:
                    _result = f.readline()
            except:
                logging.error('Unable to get parameter {} '.format(param_path))

        return _result

    def _update_parameters(self, param, value):
        if self._plat == 'Windows':
            return True

        try:
            param_path = os.path.join(self._sysfs_path, param)
            with open(param_path, 'w') as f:
                f.write('{}\n'.format(value))
        except:
            logging.error(
                'Unable to update parameter {} with value {}'.format(param_path, value))
            return False
        else:
            logging.debug(
                'updated parameter {} with value {}'.format(param_path, value))
            return True


class CurrentSense (HAL):
    '''
    This class access ADC under iio in sysfs
    '''

    def __init__(self, mapping):
        self._base_path = "/sys/bus/iio/devices"
        name = 'iio:device0'
        full_path = os.path.join(self._base_path, name)
        super().__init__(full_path)
        self._mapping = mapping
        #logging.info (mapping)

    def get(self):
        readings = []
        try:
            # drop the \n
            current_raw = int(self._get_parameters('in_voltage_raw')[:-1])

            readings.append(
                (self._mapping['current']['name'],
                 current_raw * self._mapping['current']['scale'])
            )

        except Exception as k:
            if self._plat == 'Linux':
                logging.exception(k)

        return readings


class TempHumiditySensor (HAL):
    '''
    This class is used to access Temperature and humidty sensor under sysfs
    '''

    def __init__(self, mapping):
        self._base_path = "/sys/class/hwmon"
        name = 'hwmon0'
        full_path = os.path.join(self._base_path, name)
        super().__init__(full_path)
        self._mapping = mapping
        #logging.info (mapping)

    def get(self):
        readings = []
        try:
            # drop the \n
            temp_raw = int(self._get_parameters('temp1_input')[:-1])
            hum_raw = int(self._get_parameters('humidity1_input')[:-1])

            readings.append(
                (self._mapping['temperature']['name'],
                 temp_raw * self._mapping['temperature']['scale'])
            )

            readings.append(
                (self._mapping['humidity']['name'],
                 hum_raw * self._mapping['humidity']['scale'])
            )

        except Exception as k:
            if self._plat == 'Linux':
                logging.exception(k)

        return readings


class LED (HAL):
    '''
    Class to access LEDs under sysfs
    '''
    @property
    def on(self):
        return self._on

    @property
    def mode(self):
        return self._mode

    def __init__(self, name, mode='oneshot'):
        full_path = os.path.join("/sys/class/leds", name)
        super().__init__(full_path)
        self._mode = mode

        # switch the LED into the requested mode
        self._update_parameters('trigger', self._mode)

    def flash(self):
        if self.mode == 'oneshot':
            self._update_parameters('shot', '1')

    def set_on(self):
        if self.mode == 'oneshot':
            self._update_parameters('invert', '1')
            self._on = True

    def set_off(self):
        if self.mode == 'oneshot':
            self._update_parameters('invert', '0')
            self._on = False

    def set_gpio(self, pin_number):
        if self.mode == 'gpio':
            self._update_parameters(
                'gpio', pin_number)


class GPIO (HAL):
    '''
    Class to access GPIOs under sysfs 
    Note: Sysfs GPIO support is deprecated and this might need to be redone in future
    '''
    @property
    def on(self):
        return self._on

    def __init__(self, name):
        self.name = name
        self._base_path = "/sys/class/gpio"
        self._base_gpio = HAL(self._base_path)
        self._base_gpio._update_parameters('export', str(name))

        full_path = os.path.join(self._base_path, "gpio" + str(name))
        super().__init__(full_path)

        # export the GPIO
        self._update_parameters('direction', 'low')

    def set_on(self):
        self._update_parameters('direction', 'high')
        self._on = True

    def set_off(self):
        self._update_parameters('direction', 'low')
        self._on = False

    def close(self):
        self.set_off()
        self._base_gpio._update_parameters(
            'unexport', str(self.name))  # sets it as input

    def restart(self):
        self.set_off()
        time.sleep(0.1)
        self.set_on()
