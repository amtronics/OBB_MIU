import pytest
import random
from string import ascii_lowercase

from miu_message_pb2 import MiuMessage
from miu_error.miu_error_pb2 import MiuError
from ch20.ch20_emru_control_pb2 import Ch20EmruControl
from ch20.ch20_emru_status_pb2 import Ch20EmruStatus
from ch20.ch20_ugms_control_pb2 import Ch20UgmsControl
from ch20.ch20_ugms_status_pb2 import Ch20UgmsStatus

import cohi.HUMS.protobuf_util as pb


@pytest.fixture(params=[Ch20EmruStatus, Ch20UgmsControl, Ch20EmruControl, Ch20UgmsStatus])
def random_message(request):
    msg_type = request.param
    msg = msg_type()

    set_fields = {}

    desc = msg.DESCRIPTOR
    for field in desc.fields:
        if field.type == field.TYPE_MESSAGE:
            field_type = field.message_type.name

            field_value = getattr(msg, field.name)
            if field_type == "BoolValue":
                value = random.choice([True, False])
                field_value.value = value
                set_fields[field.name] = value
            elif field_type in ["FloatValue", "DoubleValue"]:
                value = random.randrange(-1000, 1000)
                field_value.value = value
                set_fields[field.name] = value
        elif field.type == field.TYPE_ENUM:
            field_type = field.enum_type.name
            new_value = random.choice(
                [i.number for i in field.enum_type.values])
            setattr(msg, field.name, new_value)
            if new_value > 0:
                set_fields[field.name] = new_value

    return msg, msg_type, set_fields


def random_string(length):
    return "".join(random.choice(ascii_lowercase) for c in range(length))


@pytest.fixture
def random_miu_error_func():
    def func():
        msg = MiuError()
        msg.component = random_string(10)
        msg.message = random_string(10)
        return msg
    return func


@pytest.fixture
def random_miu_error(random_miu_error_func):
    return random_miu_error_func()


@pytest.fixture
def random_miu_message(random_message):
    msg = MiuMessage()
    inner, inner_type, set_fields = random_message
    msg.message.Pack(inner)
    return msg, inner, inner_type, set_fields


@pytest.mark.repeat(20)
def test_protobuf_unpacker(random_miu_message):
    miu_msg, expected, inner_type, set_fields = random_miu_message
    any_bytes = miu_msg.message
    msg = pb.unpack_proto_any_object(any_bytes, inner_type)
    assert expected == msg


@pytest.mark.repeat(20)
def test_protobuf_to_dict_emru_control():
    msg_type = Ch20EmruControl

    msg = msg_type()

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
        attr = getattr(msg, k)
        attr.value = v

    ret = pb.convert_proto_to_dict(msg)

    assert properties == ret


@pytest.mark.repeat(20)
def test_protobuf_to_dict_repeated_fields_empty():
    msg_type = Ch20EmruStatus

    msg = msg_type()

    properties = {}

    ret = pb.convert_proto_to_dict(msg)

    assert properties == ret


@pytest.mark.repeat(20)
def test_protobuf_to_dict_repeated_fields_has_values(random_miu_error_func):
    msg_type = Ch20EmruStatus

    msg = msg_type()

    errors = [random_miu_error_func() for i in range(random.randint(1, 6))]

    properties = {
        "miu_errors": [{
            "component": e.component,
            "message": e.message} for e in errors]
    }

    msg.miu_errors.extend(errors)

    ret = pb.convert_proto_to_dict(msg)

    assert properties == ret


@pytest.mark.repeat(20)
def test_protobuf_to_dict(random_message):
    inner, inner_type, expected = random_message

    ret = pb.convert_proto_to_dict(inner)

    assert expected == ret
