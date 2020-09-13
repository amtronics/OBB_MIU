"""
Helper functions for creating protobuf objects dynamically
"""

import logging
import google.protobuf as pb
import miu_message_pb2 as miu
from cohi.CO.config_dictionary import DictObj


def unpack_proto_any_object(proto_object, msg_type):
    """
    Given a message type, attempt to unpack it from the proto_object
    """
    msg = msg_type()
    unpack = proto_object.Unpack(msg)
    if unpack:
        return msg
    raise Exception()


def create_miu_message(inner_message):
    """
    Helper method to wrap any message into an MIU message
    """
    miu_message = miu.MiuMessage()
    miu_message.message.Pack(inner_message)
    return miu_message


def convert_dict_to_proto(msg_dict, msg_type):
    """
    Create an instance of the message type given and fill out the
    properties based on the msg_dict
    """
    msg = msg_type()
    assign_to_proto_object(msg_dict, msg)

    return msg


def assign_to_proto_object(msg_property, proto):
    """
    Given a property dictionary and a proto object, assign values
    to the fields using the keys in the dictionary.
    """
    desc = proto.DESCRIPTOR

    # If the msg_property is a dictionary, it is a collection of
    # fields to be assigned
    if isinstance(msg_property, dict):
        for field, value in msg_property.items():
            # For each field in the dict, check it exists in the proto
            if field in desc.fields_by_name:
                # If it exists, check the value of the property OR
                # check the type of the proto field.
                # Get the field
                proto_field = getattr(proto, field)
                if isinstance(value, dict):
                    # If it's a dictionary, then it's nested fields
                    # Pass the field and the nested dict in
                    assign_to_proto_object(value, proto_field)
                elif isinstance(value, DictObj):
                    assign_to_proto_object(value.dictionary, proto_field)
                elif isinstance(value, list):
                    # If it's a list, then it's a repeated field
                    for prop in value:
                        repeated = proto_field.add()
                        assign_to_proto_object(prop, repeated)
                else:
                    try:
                        # If it's not a dict then treat as a single value to be assigned
                        # Check the type of the field. If it's a wrapper, handle specially
                        field_desc = desc.fields_by_name[field]
                        if field_desc.type == field_desc.TYPE_MESSAGE:
                            if type(proto_field.value) == int:
                                proto_field.value = int(value)
                            elif type(proto_field.value) == float:
                                proto_field.value = float(value)
                            elif type(proto_field.value) == str:
                                proto_field.value = str(value)
                            else:
                                proto_field.value = value
                        elif field_desc.type == field_desc.TYPE_ENUM:
                            enum_type = field_desc.enum_type
                            possible_values = [
                                v.number for v in enum_type.values]
                            if value in possible_values:
                                assign_to_value(proto, field, value)
                        else:
                            assign_to_value(proto, field, value)
                    except:
                        # Do not throw in the middle of assigning
                        logging.warning(
                            "Failed to assign value:%s to field:%s", value, field)
            else:
                logging.warning("Field:%s not present in proto", field)


def assign_to_value(proto, field, value):
    proto_field = getattr(proto, field)
    if type(proto_field) == int:
        setattr(proto, field, int(value))
    elif type(proto_field) == float:
        setattr(proto, field, float(value))
    elif type(proto_field) == str:
        setattr(proto, field, str(value))
    else:
        setattr(proto, field, value)


def convert_proto_to_dict(proto):
    """
    Given a protobuf object, convert its fields into
    a collection of nested dictionaries
    """
    properties = {}

    for (field_desc, field) in proto.ListFields():
        field_name = field_desc.name
        if field_desc.label == field_desc.LABEL_REPEATED:
            # The field is repeated
            properties[field_name] = [
                convert_proto_to_dict(repeated) for repeated in field]
        elif field_desc.type == field_desc.TYPE_MESSAGE:
            # Check single field called "value"
            message_descriptor = field_desc.message_type
            if len(message_descriptor.fields_by_name) == 1 and "value" in message_descriptor.fields_by_name:
                # Wrapper field
                properties[field_name] = field.value
            else:
                # Recurse
                inner_message_properties = convert_proto_to_dict(field)
                properties[field_name] = inner_message_properties
        elif field_desc.type == field_desc.TYPE_ENUM:
            properties[field_name] = field
        else:
            # Add the field value to the property dictionary
            properties[field_name] = field

    return properties


def compare_dicts(base, new):
    """
    Compare two dictionaries and return a new dict with keys that are
    only present in the new dict or that are present in both and the value
    for that key is different and not empty
    """
    if not new:
        new = {}
    if not base or not isinstance(base, dict):
        base = {}

    ret = {}
    for (key, value) in new.items():
        if key in base:
            # Key is present, compare values
            # Compare dictionaries if the value is a dict
            if isinstance(value, dict):
                if not value:
                    continue
                inner_compare = compare_dicts(base[key], value)
                if inner_compare:
                    ret[key] = inner_compare
            # Compare values as normal otherwise
            elif base[key] != value:
                ret[key] = value
        else:
            # Key wasn't present. Update ret dict removing empty or lists
            if isinstance(value, dict):
                v = remove_empty_dicts(value)
                if not v:
                    continue
            ret[key] = value
    return ret


def remove_empty_dicts(d):
    """
    Recursively removes empty dictionaries from an initial
    dictionary
    """
    ret = {}
    for key, value in d.items():
        if isinstance(value, dict):
            if not value:  # empty, ignore
                continue
            v = remove_empty_dicts(value)
            if not v:
                continue
            ret[key] = v
        else:
            ret[key] = value

    return ret
