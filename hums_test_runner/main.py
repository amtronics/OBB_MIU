
import logging
import multiprocessing as mp
import os
import random as rd
from sys import argv, exc_info
import time

from cohi.HUMS import hums
from cohi.HUMS import protobuf_util as pbu
from ch20.ch20_ugms_status_pb2 import Ch20UgmsStatus


def generator():
    def ugms_status():
        return {
            "ecu_power_state": rd.choice([True, False]),
            "ecu_power_current": (rd.random() - 1) * 2000,
            "daq_power_state": rd.choice([True, False]),
            "daq_power_current": (rd.random() - 1) * 2000,
            "clu_camera_supply_state": rd.choice([True, False]),
            "clu_camera_supply_current": (rd.random() - 1) * 2000,
            "clu_laser_supply_state": rd.choice([True, False]),
            "clu_laser_supply_current": (rd.random() - 1) * 2000,
            "sm1_temperature": (rd.random() - 1) * 2000,
            "sm1_voltage": (rd.random() - 1) * 2000,
            "left_camera_heater_power_state": rd.choice([True, False]),
            "left_camera_heater_power_current": (rd.random() - 1) * 2000,
            "left_glass_heater_power_state": rd.choice([True, False]),
            "left_glass_heater_power_current": (rd.random() - 1) * 2000,
            "left_enclosure_heater_power_state": rd.choice([True, False]),
            "left_enclosure_heater_power_current": (rd.random() - 1) * 2000,
            "sm2_temperature": (rd.random() - 1) * 2000,
            "sm2_voltage": (rd.random() - 1) * 2000,
            "right_enclosure_heater_power_state": rd.choice([True, False]),
            "right_enclosure_heater_power_current": (rd.random() - 1) * 2000,
            "right_glass_heater_power_state": rd.choice([True, False]),
            "right_glass_heater_power_current": (rd.random() - 1) * 2000,
            "right_camera_heater_power_state": rd.choice([True, False]),
            "right_camera_heater_power_current": (rd.random() - 1) * 2000,
            "sm3_temperature": (rd.random() - 1) * 2000,
            "sm3_voltage": (rd.random() - 1) * 2000,
            "can_24_state": rd.choice([True, False]),
            "laser_enable_key_state": rd.choice([True, False]),
            "interlock_override_key_state": rd.choice([True, False]),
            "tacho_simulation_key_state": rd.choice([True, False]),
            "interlock_relay_state": rd.choice([True, False]),
            "pc_enable_state": rd.choice([True, False]),
            "tacho_1_a_frequency": rd.randint(2000, 4000),
            "tacho_1_b_frequency": rd.randint(2000, 4000),
            "tacho_out_frequency": rd.randint(2000, 4000),
            "tacho_simulation_direction": rd.randint(1, 3),
            "tacho_simulation_speed": rd.randint(1, 4),
            "ecu1_temperature": (rd.random() - 1) * 2000,
            "ecu1_voltage": (rd.random() - 1) * 2000,
            "laser_enable_state": rd.choice([True, False]),
            "camera_trigger_a_frequency": rd.randint(2000, 4000),
            "camera_trigger_b_frequency": rd.randint(2000, 4000),
            "left_sensor_light_state": rd.choice([True, False]),
            "right_sensor_light_state": rd.choice([True, False]),
            "left_sensor_light_level": (rd.random() - 1) * 2000,
            "right_sensor_light_level": (rd.random() - 1) * 2000,
            "left_laser_fault_state": rd.choice([True, False]),
            "right_laser_fault_state": rd.choice([True, False]),
            "clu1_temperature": (rd.random() - 1) * 2000,
            "clu1_voltage": (rd.random() - 1) * 2000,
            "left_laser_status":
            {
                "laser_diode_current": (rd.random() * 2 - 1) * 0.1,
                "photo_diode_current": (rd.random() * 2 - 1) * 0.1,
                "laser_diode_temperature": (rd.random() * 2 - 1) * 0.1,
                "temperature": (rd.random() * 2 - 1) * 0.1,
                "voltage": (rd.random() * 2 - 1) * 0.1,
                "laser_diode_voltage": (rd.random() * 2 - 1) * 0.1,
                "optical_power_average": (rd.random() * 2 - 1) * 0.1,
                "optical_power_peak": (rd.random() * 2 - 1) * 0.1,
                "duty_cycle": (rd.random() * 2 - 1) * 0.1,
            },
            "right_laser_status":
            {
                "laser_diode_current": (rd.random() * 2 - 1) * 0.1,
                "photo_diode_current": (rd.random() * 2 - 1) * 0.1,
                "laser_diode_temperature": (rd.random() * 2 - 1) * 0.1,
                "temperature": (rd.random() * 2 - 1) * 0.1,
                "voltage": (rd.random() * 2 - 1) * 0.1,
                "laser_diode_voltage": (rd.random() * 2 - 1) * 0.1,
                "optical_power_average": (rd.random() * 2 - 1) * 0.1,
                "optical_power_peak": (rd.random() * 2 - 1) * 0.1,
                "duty_cycle": (rd.random() * 2 - 1) * 0.1,
            },
            "miu_errors": []
        }

    def emru_status():
        return {
            "router_power_state": True,
            "router_power_current": 0.6,
            "rs232_unit_power_state": True,
            "rs232_unit_power_current": 0.5,
            "pc_power_state": True,
            "pc_power_current": 0.4,
            "ugms_power_state": True,
            "ugms_power_current": 0.3,
            "glass_pod_heater_on_lamp": True,
            "camera_heater_on_lamp": True,
            "mru_power_on_lamp": True,
            "comms_ok_lamp": True,
            "maintenance_required_lamp": True,
            "system_fault_lamp": True,
            "ups_support_lamp": True,
            "ups_status": True,
            "sm1_temperature": 0.2,
            "sm1_voltage": 0.1,
            "miu_errors": [],
        }

    while True:
        # yield emru_status()
        yield ugms_status()


def run():
    # Create the queues
    input_queue = mp.Queue()  # Messages to be transmitted
    output_queue = mp.Queue()  # Messages received
    log_queue = mp.Queue()  # Log messages

    queues = {}
    queues["toHums"] = input_queue
    queues["fromHums"] = output_queue
    queues["log"] = log_queue

    # Set the log level
    log_level = logging.DEBUG

    # Create the sync event that signals shutdown of the hums comms process
    sync_event = mp.Event()

    # Create log handler...
    log_handler = logging.StreamHandler()
    log_formatter = logging.Formatter(
        "%(asctime)s [%(threadName)-12.12s] [%(levelname)-5.5s]  %(message)s")
    log_handler.setFormatter(log_formatter)
    # ...and setup queue listener
    queue_listener = logging.handlers.QueueListener(log_queue, log_handler)

    # If there are no arguments supplied
    if len(argv) < 2:
        CONFIG_PATH = os.path.join("")
        CONFIG_FILE_NAME = "pod_config.json"
        config_file_path = os.path.join(CONFIG_PATH, CONFIG_FILE_NAME)
    else:
        config_file_path = argv[1]

    # Populate dictionary
    kwargs = {
        "queues": queues,
        "logLevel": log_level,
        "event": sync_event,
        "paths": {'config': config_file_path}
    }

    # Create process
    p = mp.Process(target=hums.process, kwargs=kwargs)
    # Set the event so that the process does not immediately exit
    sync_event.set()
    p.start()

    h = logging.handlers.QueueHandler(log_queue)  # Just the one handler needed
    root = logging.getLogger()
    root.addHandler(h)
    # send all messages, for demo; no other level or filter logic applied.
    root.setLevel(log_level)

    queue_listener.start()
    logging.info("Starting main loop")
    msg_gen = generator()
    while True:
        start = time.monotonic()
        try:
            item = output_queue.get(True, 1)
            input_queue.put(item, block=True, timeout=0.1)
            logging.debug("Item: %s and type: %s", item, type(item))
        except KeyboardInterrupt:
            logging.info("Stopping due to Keyboard Interrupt")
            break
        except:
            pass

        continue

        try:
            transmit_msg = next(msg_gen)
            logging.debug("Transmitted: %s", transmit_msg)
            input_queue.put(transmit_msg, block=True, timeout=0.1)
        except KeyboardInterrupt:
            logging.info("Stopping due to Keyboard Interrupt")
            break
        except:
            err = exc_info()
            if len(err) > 0:
                logging.debug("Unexpected exception: %s", err[0])
            else:
                logging.debug("Unexpected exception")
        end = time.monotonic()
        time.sleep(
            max(0, 1-(end-start))
        )

    sync_event.clear()
    queue_listener.stop()


if __name__ == '__main__':
    run()
