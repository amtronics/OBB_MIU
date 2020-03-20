'''
Author: Amin Gholamzadeh
Copyright (c) 2020 Omnicom Balfour Beatty
-----
Last Modified: Wed Mar 18 2020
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
import time 

class HAL (object):
    @property
    def sysfs_path(self):
        return self._sysfs_path

    def __init__(self, sysfs_path):
        self._sysfs_path = sysfs_path
        
    def _update_parameters (self, param, value):
        try:
            param_path = os.path.join(self._sysfs_path, param)
            with open(param_path, 'w') as f:
                f.write('{}\n'.format(value))
            return True
        except:
            logging.warning('Unable to update parameter {} with value {}'.format(param, value))
            return False



class LED (HAL):
    
    @property
    def mode(self):
        return self._mode

    @property
    def on(self):
        return self._on

    def __init__(self, sysfs_path, mode='oneshot'):
        super().__init__ (sysfs_path)

        self._mode = mode

        # switch the LED into the requested mode
        self._update_parameters ('trigger', self._mode)

        # set up the methods to handle the mode we're using
        if mode == 'oneshot':
            self.flash = lambda: self._update_parameters('shot', '1')
            self.set_on = lambda: self._update_parameters('invert', '1'); self._on = True
            self.set_off = lambda: self._update_parameters('invert', '0'); self._on = False


class Regulator (HAL):

    def __init__(self, sysfs_path, mode=''):
        super().__init__ (sysfs_path)

        self._mode = mode

        # switch the LED into the requested mode
        self._update_parameters ('trigger', self._mode)

        # set up the methods to handle the mode we're using
        if mode == 'oneshot':
            self.flash = lambda: self._update_parameters('shot', '1')
            self.set_on = lambda: self._update_parameters('invert', '1'); self._on = True
            self.set_off = lambda: self._update_parameters('invert', '0'); self._on = False