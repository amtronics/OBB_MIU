import random
import string
import pytest

import cohi.HUMS.protobuf_util as pb

import miu_message_pb2 as miu
from ch20.ch20_emru_control_pb2 import Ch20EmruControl
from ch20.ch20_emru_status_pb2 import Ch20EmruStatus
from ch20.ch20_ugms_control_pb2 import Ch20UgmsControl
from ch20.ch20_ugms_status_pb2 import Ch20UgmsStatus


@pytest.fixture(params=[Ch20EmruStatus, Ch20UgmsControl, Ch20EmruControl, Ch20UgmsStatus])
def random_message_dict(request):
    msg_type = request.param
    msg = msg_type()

    desc = msg.DESCRIPTOR
    for field in desc.fields:
        if field.type == field.TYPE_MESSAGE:
            field_type = field.message_type.name

            field_value = getattr(msg, field.name)
            if field_type == "BoolValue":
                field_value.value = random.choice([True, False])
            elif field_type in ["FloatValue", "DoubleValue"]:
                field_value.value = random.randrange(-1000, 1000)
        elif field.type == field.TYPE_ENUM:
            field_type = field.enum_type.name
            new_value = random.choice(
                [i.number for i in field.enum_type.values])
            setattr(msg, field.name, new_value)

    # Once message is created, turn it into a dictionary and then test the round trip functionality
    return msg, msg_type


@pytest.mark.repeat(20)
def test_dict_to_protobuf_emru_control():
    msg_type = Ch20EmruControl

    expected_msg = msg_type()

    properties = {
        "router_power_state": random.choice([True, False]),
        "router_power_state": random.choice([True, False]),
        "rs232_unit_power_state": random.choice([True, False]),
        "pc_power_state": random.choice([True, False]),
        "ugms_power_state": random.choice([True, False]),
        "glass_pod_heater_on_lamp": random.choice([True, False]),
        "camera_heater_on_lamp": random.choice([True, False]),
        "mru_power_on_lamp": random.choice([True, False]),
        "comms_ok_lamp": random.choice([True, False]),
        "maintenance_required_lamp": random.choice([True, False]),
        "system_fault_lamp": random.choice([True, False]),
        "ups_support_lamp": random.choice([True, False]),
    }

    for k, v in properties.items():
        attr = getattr(expected_msg, k)
        attr.value = v

    proto_obj = pb.convert_dict_to_proto(properties, msg_type)

    assert expected_msg == proto_obj

@pytest.mark.repeat(20)
def test_dict_to_protobuf_emru_status():
    msg_type = Ch20EmruStatus

    expected_msg = msg_type()

    properties = {
        "router_power_state": random.choice([True, False]),
        "router_power_current": random.randrange(-1000.0, 1000.0),
        "rs232_unit_power_state": random.choice([True, False]),
        "rs232_unit_power_current": random.randrange(-1000.0, 1000.0),
        "pc_power_state": random.choice([True, False]),
        "pc_power_current": random.randrange(-1000.0, 1000.0),
        "ugms_power_state": random.choice([True, False]),
        "ugms_power_current": random.randrange(-1000.0, 1000.0),
        "glass_pod_heater_on_lamp": random.choice([True, False]),
        "camera_heater_on_lamp": random.choice([True, False]),
        "mru_power_on_lamp": random.choice([True, False]),
        "comms_ok_lamp": random.choice([True, False]),
        "maintenance_required_lamp": random.choice([True, False]),
        "system_fault_lamp": random.choice([True, False]),
        "ups_support_lamp": random.choice([True, False]),
        "ups_status": random.choice([True, False]),
        "sm1_temperature": random.randrange(-1000.0, 1000.0),
        "sm1_voltage": random.randrange(-1000.0, 1000.0),
    }

    for k, v in properties.items():
        attr = getattr(expected_msg, k)
        attr.value = v

    errors = [
        {
            "component": "this is a component",
            "message": "this is a message"
        }
    ]
    properties["miu_errors"] = errors

    for error in errors:
        new_error = expected_msg.miu_errors.add()
        new_error.component = error["component"]
        new_error.message = error["message"]

    proto_obj = pb.convert_dict_to_proto(properties, msg_type)

    assert expected_msg == proto_obj


@pytest.mark.repeat(20)
def test_dict_to_protobuf_ugms_control():
    msg_type = Ch20UgmsControl

    expected_msg = msg_type()

    properties = {
        "ecu_power_state": True,
        "daq_power_state": random.choice([True, False]),
        "clu_camera_supply_state": random.choice([True, False]),
        "clu_laser_supply_state": random.choice([True, False]),
        "left_camera_heater_power_state": random.choice([True, False]),
        "left_glass_heater_power_state": random.choice([True, False]),
        "left_enclosure_heater_power_state": random.choice([True, False]),
        "right_enclosure_heater_power_state": random.choice([True, False]),
        "right_glass_heater_power_state": random.choice([True, False]),
        "right_camera_heater_power_state": random.choice([True, False]),
        "pc_enable_state": random.choice([True, False]),
    }

    for k, v in properties.items():
        attr = getattr(expected_msg, k)
        attr.value = v

    left = {
        "request_laser_status": random.choice([True, False]),
        "laser_state": random.randint(1, 3),
        "laser_class_rating": random.randint(1, 3),
    }

    right = {
        "request_laser_status": random.choice([True, False]),
        "laser_state": random.randint(1, 3),
        "laser_class_rating": random.randint(1, 3),
    }

    properties["left_laser_control"] = left
    properties["right_laser_control"] = right

    left_laser = expected_msg.left_laser_control
    left_laser.request_laser_status.value = left["request_laser_status"]
    left_laser.laser_state = left["laser_state"]
    left_laser.laser_class_rating = left["laser_class_rating"]

    right_laser = expected_msg.right_laser_control
    right_laser.request_laser_status.value = right["request_laser_status"]
    right_laser.laser_state = right["laser_state"]
    right_laser.laser_class_rating = right["laser_class_rating"]

    proto_obj = pb.convert_dict_to_proto(properties, msg_type)

    assert expected_msg == proto_obj


@pytest.mark.repeat(20)

def test_dict_to_protobuf_ugms_status():
    msg_type = Ch20UgmsStatus

    expected_msg = msg_type()

    properties = {
        "ecu_power_state": True,
        "daq_power_state": random.choice([True, False]),
        "clu_camera_supply_state": random.choice([True, False]),
        "clu_laser_supply_state": random.choice([True, False]),
        "left_camera_heater_power_state": random.choice([True, False]),
        "left_glass_heater_power_state": random.choice([True, False]),
        "left_enclosure_heater_power_state": random.choice([True, False]),
        "right_enclosure_heater_power_state": random.choice([True, False]),
        "right_glass_heater_power_state": random.choice([True, False]),
        "right_camera_heater_power_state": random.choice([True, False]),
        "pc_enable_state": random.choice([True, False]),
        "tacho_1_a_frequency": random.randint(1, 100),
        "tacho_1_b_frequency": random.randint(1, 100),
        "tacho_out_frequency": random.randint(1, 100),
    }

    for k, v in properties.items():
        attr = getattr(expected_msg, k)
        attr.value = v

    left = {
        "voltage": random.randint(1, 3),
        "duty_cycle": random.randint(1, 3),
    }

    right = {
        "voltage": random.randint(1, 3),
        "duty_cycle": random.randint(1, 3),
    }

    miu = {
        "temperature": random.randint(1, 30),
        "humidity":random.randint(1, 100),
        "can_current":random.randint(1, 10),
    }

    properties["left_laser_status"] = left
    properties["right_laser_status"] = right
    properties["miu_state"] = miu

    left_laser = expected_msg.left_laser_status
    left_laser.voltage.value = left["voltage"]
    left_laser.duty_cycle.value = left["duty_cycle"]

    right_laser = expected_msg.right_laser_status
    right_laser.voltage.value = right["voltage"]
    right_laser.duty_cycle.value = right["duty_cycle"]

    miu_state = expected_msg.miu_state 
    miu_state.temperature.value = miu ["temperature"]
    miu_state.humidity.value = miu ["humidity"]
    miu_state.can_current.value = miu ["can_current"]
    

    proto_obj = pb.convert_dict_to_proto(properties, msg_type)

    assert expected_msg == proto_obj













