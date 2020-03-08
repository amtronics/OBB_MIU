"""
Reflection utilities
"""

from importlib import import_module
from pkgutil import iter_modules
import logging


def load_type(message_type):
    """
    Load a type from a module dynamically
    Expects a "." delimited fully-qualified type name

    This is split as follows:
    a.b.c.d.e => (a.b.c.d, e) => (module_path, type_name)

    If the path provided cannot be split, then it is assumed that
    the entire path is the type name and it will attempt to return
    it from the current globals dict

    Returns the type if succesful, otherwise returns None
    """
    try:
        split = message_type.rsplit(".", 1)
        if len(split) == 2:
            module_name, name = split
            module = import_module(module_name)
            class_name = getattr(module, name)
            return class_name
        elif len(split) == 1:
            return globals()[split[0]]
    except Exception as ex:
        logging.debug("Failed to parse: %s because %s", message_type, ex)

    return None


def update_proto_from_dict(descriptor, property_dict):
    pass

# def search_for_type_in_module(module_name, type_name):
#     try:
#         module = import_module(module_name)
#         for mod in iter_modules:


#     except Exception as ex:
#         logging.error("Failed to load module %s", module_name)
