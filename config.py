import json
import os

CONFIG_FILE = "points_config.json"

_defaults = {
    "modbus_host": "127.0.0.1",
    "modbus_port": 502,
    "collect_interval": 5,
    "csv_filename": "plc_data.csv",
    "api_port": 5000,
    "points": []
}


def _load():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                content = f.read().strip()
                if content:
                    return json.loads(content)
        except (json.JSONDecodeError, Exception):
            pass
    return dict(_defaults)


_cfg = _load()

MODBUS_HOST = _cfg.get("modbus_host", _defaults["modbus_host"])
MODBUS_PORT = _cfg.get("modbus_port", _defaults["modbus_port"])
COLLECT_INTERVAL = _cfg.get("collect_interval", _defaults["collect_interval"])
CSV_FILENAME = _cfg.get("csv_filename", _defaults["csv_filename"])
API_PORT = _cfg.get("api_port", _defaults["api_port"])
POINTS = _cfg.get("points", _defaults["points"])
