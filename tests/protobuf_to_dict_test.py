import pytest
import random

from miu_message_pb2 import MiuMessage
from ch20.ch20_emru_control_pb2 import Ch20EmruControl
from ch20.ch20_emru_status_pb2 import Ch20EmruStatus
from ch20.ch20_ugms_control_pb2 import Ch20UgmsControl
from ch20.ch20_ugms_status_pb2 import Ch20UgmsStatus

import cohi.HUMS.protobuf_util as pb


@pytest.fixture(params=[Ch20EmruStatus, Ch20UgmsControl, Ch20EmruControl, Ch20UgmsStatus])
def random_message(request):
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
            new_value = random.choice([i.number for i in field.enum_type.values])
            setattr(msg, field.name, new_value)


    return msg, msg_type


@pytest.fixture
def random_miu_message(random_message):
    msg = MiuMessage()
    inner, inner_type = random_message
    msg.message.Pack(inner)
    return msg,inner,inner_type


def test_protobuf_unpacker(random_miu_message):
    miu_msg, expected, inner_type = random_miu_message
    any_bytes = miu_msg.message
    msg = pb.unpack_proto_any_object(any_bytes, inner_type)
    assert expected == msg


def test_parse_message_to_dict(random_message):
    print(random_message)
