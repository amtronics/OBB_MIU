"""
Simple configuration class and helper methods
"""
import json


def load_config(file_path):
    """
    Load a Config object from json
    """
    with open(file_path, "r") as config_file:
        config = Config(json.load(config_file))
        return config


class Config:
    """
    Nested configuration class for TrueTrak comms
    """

    def __init__(self, config_dict):
        """
        Constructor
        """
        d = {}
        for k, v in config_dict.items():
            if isinstance(v, dict):
                d[k] = Config(v)
            else:
                d[k] = v

        self.__dict__.update(d)

    def __getitem__(self, key):
        """
        Access an item by a string key
        """
        return getattr(self, key)

    def __contains__(self, key):
        return key in self.__dict__

    def __str__(self):
        return """TrueTrak Comms Config"""

    def __repr__(self):
        return self.__str__()
