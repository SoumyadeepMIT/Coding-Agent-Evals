from copy import deepcopy

from app.defaults import DEFAULTS


def load(saved):
    """The customer's settings: the defaults, with the saved values on top."""
    settings = deepcopy(DEFAULTS)
    for key, value in saved.items():
        if isinstance(value, dict):
            settings[key].update(value)
        else:
            settings[key] = value
    return settings
