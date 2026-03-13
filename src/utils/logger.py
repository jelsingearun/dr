import logging

_def_logger = None

def get_logger():
    global _def_logger
    if _def_logger is None:
        _def_logger = logging.getLogger("drowsiness")
        _def_logger.setLevel(logging.INFO)
        ch = logging.StreamHandler()
        ch.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
        _def_logger.addHandler(ch)
    return _def_logger
