import json
import os
import struct
import time
import csv
import threading
from datetime import datetime
from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ModbusException
CONFIG_FILE = "points_config.json"

DEFAULT_CONFIG = {
    "points": [
        {"name": "water_level", "address": 0, "register_type": "holding_register",
         "data_type": "uint16", "unit": "%", "slave": 1,
         "alarm_enabled": True, "alarm_threshold": 90, "alarm_direction": "above"},
        {"name": "temperature", "address": 1, "register_type": "holding_register",
         "data_type": "uint16", "unit": "\u00b0C", "slave": 1,
         "alarm_enabled": False, "alarm_threshold": None, "alarm_direction": "above"}
    ],
    "modbus_host": "127.0.0.1",
    "modbus_port": 502,
    "collect_interval": 5,
    "csv_filename": "plc_data.csv",
    "api_port": 5000
}

# global state — imported by rest_api.py
latest_data = {"timestamp": None, "alarms": []}


def load_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                content = f.read().strip()
                if content:
                    return json.loads(content)
        except (json.JSONDecodeError, Exception):
            pass
    return DEFAULT_CONFIG


# ------------------------------------------------------------------
# Modbus value interpretation
# ------------------------------------------------------------------
def _interpret_value(raw, data_type, register_type):
    """Convert raw Modbus bits/registers into the declared Python type."""
    if register_type in ("coil", "discrete_input"):
        return bool(raw)

    if data_type == "uint16":
        return raw
    elif data_type == "int16":
        return raw if raw < 32768 else raw - 65536
    elif data_type == "bool":
        return bool(raw)
    elif data_type == "float32":
        if isinstance(raw, list) and len(raw) == 2:
            combined = (raw[0] << 16) | raw[1]
            return struct.unpack('>f', struct.pack('>I', combined))[0]
        return None
    return raw


def read_point(client, point):
    """Read a single configured point from the Modbus slave."""
    reg_type = point["register_type"]
    address = point["address"]
    slave = point.get("slave", 1)
    data_type = point["data_type"]

    try:
        if reg_type == "holding_register":
            count = 2 if data_type == "float32" else 1
            result = client.read_holding_registers(address=address, count=count, slave=slave)
        elif reg_type == "input_register":
            count = 2 if data_type == "float32" else 1
            result = client.read_input_registers(address=address, count=count, slave=slave)
        elif reg_type == "coil":
            result = client.read_coils(address=address, count=1, slave=slave)
        elif reg_type == "discrete_input":
            result = client.read_discrete_inputs(address=address, count=1, slave=slave)
        else:
            print(f"Unknown register type '{reg_type}' for point '{point['name']}'")
            return None

        if result.isError():
            print(f"Modbus error for '{point['name']}': {result}")
            return None

        if reg_type in ("coil", "discrete_input"):
            raw = result.bits[0] if result.bits else None
        elif data_type == "float32":
            raw = list(result.registers) if result.registers else None
        else:
            raw = result.registers[0] if result.registers else None

        if raw is None:
            return None
        return _interpret_value(raw, data_type, reg_type)

    except ModbusException as e:
        print(f"Modbus exception for '{point['name']}': {e}")
        return None


# ------------------------------------------------------------------
# CSV
# ------------------------------------------------------------------
def write_to_csv(values, alarms, cfg):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    file_exists = os.path.exists(cfg["csv_filename"])

    points = cfg["points"]
    headers = ["Timestamp"] + [f"{p['name']}({p.get('unit','')})" if p.get('unit')
                               else p['name'] for p in points] + ["Alarms"]

    with open(cfg["csv_filename"], 'a', newline='') as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(headers)
        row = [timestamp] + [values.get(p["name"]) for p in points]
        row.append("Warning: " + "; ".join(alarms) if alarms else "Normal")
        writer.writerow(row)


# ------------------------------------------------------------------
# Alarms
# ------------------------------------------------------------------
def check_alarms(values, cfg):
    alarms = []
    for p in cfg["points"]:
        if not p.get("alarm_enabled") or p.get("alarm_threshold") is None:
            continue
        val = values.get(p["name"])
        if val is None:
            continue
        direction = p.get("alarm_direction", "above")
        threshold = p["alarm_threshold"]
        unit = p.get("unit", "")
        triggered = (val >= threshold) if direction == "above" else (val <= threshold)
        if triggered:
            msg = f"{p['name']}={val}{unit} (threshold {threshold}{unit})"
            alarms.append(msg)
            print(f"⚠️ ALARM: {msg}")
    return alarms


# ------------------------------------------------------------------
# Main collection loop
# ------------------------------------------------------------------
def collection_loop():
    cfg = load_config()
    client = ModbusTcpClient(host=cfg["modbus_host"], port=cfg["modbus_port"])
    if not client.connect():
        print("Unable to connect to Modbus slave. Check that the device is listening.")
        return

    print("Modbus collection starting ... (Press Ctrl+C to stop)")
    try:
        while True:
            values = {}
            for point in cfg["points"]:
                val = read_point(client, point)
                values[point["name"]] = val
                unit = point.get("unit", "")
                if val is not None:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] {point['name']} = {val}{unit}")
                else:
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] {point['name']} = READ FAILED")

            alarms = check_alarms(values, cfg)

            # update global state for REST API
            latest_data["timestamp"] = datetime.now().isoformat()
            latest_data["alarms"] = alarms
            for k, v in values.items():
                latest_data[k] = v

            write_to_csv(values, alarms, cfg)

            time.sleep(cfg["collect_interval"])
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        client.close()


# ------------------------------------------------------------------
# REST API thread
# ------------------------------------------------------------------
def start_rest_api():
    from rest_api import app
    cfg = load_config()
    app.run(host="0.0.0.0", port=cfg.get("api_port", 5000), debug=False, use_reloader=False)


# ------------------------------------------------------------------
# Entry point
# ------------------------------------------------------------------
if __name__ == "__main__":
    cfg = load_config()

    api_thread = threading.Thread(target=start_rest_api, daemon=True)
    api_thread.start()
    print(f"REST API started — http://localhost:{cfg.get('api_port', 5000)}/data")

    collection_loop()
