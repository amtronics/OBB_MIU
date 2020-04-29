CANopen-HUMS Interface Software
======================================

This document describes the the COHI package, to be used on True Trak Development systems enabling the communication between HUMS and CANopen network.

NB: The usage of HUMS is a slight red-herring. HUMS in this package refferes to the part of the software that interfaces with HUMS and not HUMS itself.

Usage and API
-------------

Call the executable installed as part of the package. The logging level can also be set as an argument.

::

    cohi --logging debug