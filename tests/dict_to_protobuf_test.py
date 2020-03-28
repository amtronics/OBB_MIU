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


def test_dict_to_protobuf_emru_control():
    msg_type = Ch20EmruControl

    expected_msg = msg_type()

    properties = {
        "router_power_state": True,
        "router_power_state": True,
        "rs232_unit_power_state": True,
        "pc_power_state": True,
        "ugms_power_state": True,
        "glass_pod_heater_on_lamp": True,
        "camera_heater_on_lamp": True,
        "mru_power_on_lamp": True,
        "comms_ok_lamp": True,
        "maintenance_required_lamp": True,
        "system_fault_lamp": True,
        "ups_support_lamp": True,
    }

    expected_msg.router_power_state.value = True
    expected_msg.router_power_state.value = True
    expected_msg.rs232_unit_power_state.value = True
    expected_msg.pc_power_state.value = True
    expected_msg.ugms_power_state.value = True
    expected_msg.glass_pod_heater_on_lamp.value = True
    expected_msg.camera_heater_on_lamp.value = True
    expected_msg.mru_power_on_lamp.value = True
    expected_msg.comms_ok_lamp.value = True
    expected_msg.maintenance_required_lamp.value = True
    expected_msg.system_fault_lamp.value = True
    expected_msg.ups_support_lamp.value = True

    proto_obj = pb.convert_dict_to_proto(properties, msg_type)

    assert expected_msg == proto_obj


def test_dict_to_protobuf_ugms_control():
    msg_type = Ch20UgmsControl

    expected_msg = msg_type()

    properties = {
        "ecu_power_state": True,
        "daq_power_state": True,
        "clu_camera_supply_state": True,
        "clu_laser_supply_state": True,
        "left_camera_heater_power_state": True,
        "left_glass_heater_power_state": True,
        "left_enclosure_heater_power_state": True,
        "right_enclosure_heater_power_state": True,
        "right_glass_heater_power_state": True,
        "right_camera_heater_power_state": True,
        "pc_enable_state": True,
        "left_laser_control": {
            "request_laser_status": True,
            "laser_state": 3,
            "laser_class_rating": 2,
        },
        "right_laser_control": {
            "request_laser_status": True,
            "laser_state": 1,
            "laser_class_rating": 3,
        },
    }

    expected_msg.ecu_power_state.value = True
    expected_msg.daq_power_state.value = True
    expected_msg.clu_camera_supply_state.value = True
    expected_msg.clu_laser_supply_state.value = True
    expected_msg.left_camera_heater_power_state.value = True
    expected_msg.left_glass_heater_power_state.value = True
    expected_msg.left_enclosure_heater_power_state.value = True
    expected_msg.right_enclosure_heater_power_state.value = True
    expected_msg.right_glass_heater_power_state.value = True
    expected_msg.right_camera_heater_power_state.value = True
    expected_msg.pc_enable_state.value = True

    left_laser = expected_msg.left_laser_control
    left_laser.request_laser_status.value = True
    left_laser.laser_state = 3
    left_laser.laser_class_rating = 2

    right_laser = expected_msg.right_laser_control
    right_laser.request_laser_status.value = True
    right_laser.laser_state = 1
    right_laser.laser_class_rating = 3

    proto_obj = pb.convert_dict_to_proto(properties, msg_type)

    assert expected_msg == proto_obj
