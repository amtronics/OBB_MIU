"""
Helper functions for creating protobuf objects dynamically
"""

import google.protobuf as pb

def update_proto_from_dict(descriptor, properties):
    # Create a message factory from the descriptor
    message_factory = pb.message_factory.MessageFactory()
    
    # Create instance of object
    msg_prototype = message_factory.GetPrototype(descriptor)
    msg = msg_prototype()

    if isinstance(properties, dict):
        # Handle as dictionary
        print("Dictionary of properties")
        # Using descriptor, iterate fields that are present in property dictionary
        for (field, value) in properties.items():
            print(f"Field:{field} with value:{value}")
            # If the field exists in the descriptor, try and assign
            if field in descriptor.fields_by_name:
                # The field exists, get it's descriptor
                print("Field exists in message")
                field_desc = descriptor.fields_by_name[field]
                # then get the message type
                field_type = field_desc.message_type
                print(f"Field type:{field_type} - {field_desc.full_name} - {field_desc.type}")
                
                # If the field type is a message, recurse
                if field_desc.type == field_desc.TYPE_MESSAGE:
                    print("Processing field as a message")
                    # Use the value from the dict to populate the field
                    field_value = update_proto_from_dict(field_type, value)
                    # setattr(msg, field, field_value)
                else:
                    # If the field type is a primitive type, assign it
                    setattr(msg, field, value)
    else:
        # Handle as single value
        print("Single value")
        setattr(msg, "value", properties)

    return msg

def unpack_proto_any_object(proto_object, msg_type):
    """
    Given a message type, attempt to unpack it from the proto_object
    """
    msg = msg_type()
    unpack = proto_object.Unpack(msg)
    if unpack:
        return msg
    raise Exception()

def convert_proto_to_dict(obj):
    return {}

def compare_dicts(base, new):
    """
    Compare two dictionaries and return a new dict with keys that are
    only present in the new dict or that are present in both and the value
    for that key is different
    """
    if not base and not new:
        return {}
    if not base or not isinstance(base, dict):
        return new
    if not new:
        return base

    ret = {}
    for (key, value) in new.items():
        if key in base:
            # Key is present, compare values
            # Compare dictionaries if the values are dicts
            if isinstance(value, dict):
                ret[key] = compare_dicts(base[key], value)
            # Compare values as normal otherwise
            elif base[key] != value:
                ret[key] = value
        else:
            # Key wasn't present. Update ret dict
            ret[key] = value
    return ret