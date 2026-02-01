import json
import sys
import linecache
from configuration import BotConfig


def get_config(filename):
    with open(filename, encoding="UTF-8") as f:
        config = json.load(f)
    configuration = BotConfig(config)
    return configuration


def get_exception():
    exc_type, exc_obj, tb = sys.exc_info()
    while True:
        if tb.tb_next is None:
            break
        tb = tb.tb_next
    f = tb.tb_frame
    line_no = tb.tb_lineno
    filename = f.f_code.co_filename
    linecache.checkcache(filename)
    line = linecache.getline(filename, line_no, f.f_globals)
    return f'EXCEPTION IN {filename}, LINE {line_no} "{line.strip()}"): {exc_obj}'