import time
import csv
import threading
from datetime import datetime
from pymodbus import pymodbus_apply_logging_config
from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ModbusException
import config

# global variables
latest_data = {
    "water_level": None,
    "temperature": None,
    "timestamp": None,
    "alarm": False
}

def read_modbus_registers(client):
    """WATER_LEVEL & TEMPERATURE reading."""
    """Return (WATER_LEVEL, TEMPERATURE) or (None, None)"""
    try:
        result = client.read_holding_registers(address=0, count=2, slave=1)
        if result.isError():
            print(f"Modbus Reading Error: {result}")
            return None, None
        water_level = result.registers[0]  
        temperature = result.registers[1]   
        return water_level, temperature
    except ModbusException as e:
        print(f"Modbus Exception: {e}")
        return None, None

def write_to_csv(water_level, temperature, alarm_status):
    """Write to CSV"""
    """Return None"""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    file_exists = False
    try:
        with open(config.CSV_FILENAME, 'r') as f:
            file_exists = True
    except FileNotFoundError:
        pass

    with open(config.CSV_FILENAME, 'a', newline='') as f:
        writer = csv.writer(f)
        #Create title:
        if not file_exists:
            writer.writerow(["Timestamp", "WaterLevel(%)", "Temperature(°C)", "Alarm"])
        writer.writerow([timestamp, water_level, temperature, alarm_status])
    
def alarm_if_needed(water_level):
    """If the water level exceeds the threshold, print an alarm and return True."""
    if water_level is not None and water_level >= config.WATER_LEVEL_ALARM:
        print(f"⚠️ Warning! HIGH WATER_LEVEL! Water Level = {water_level}% (threshold {config.WATER_LEVEL_ALARM}%)")
        return True
    return False

def collection_loop():
    """Main data collection loop: Read data every 5 seconds, 
    update global variables, write to CSV, and trigger alarms."""
    client = ModbusTcpClient(host=config.MODBUS_HOST, port=config.MODBUS_PORT)
    if not client.connect():
        print("Unable to connect to Modbus Slave. Please ensure that the Modbus Slave software is running and listening on port 502.")
        return

    print("Modbus collection starting ... (Press Ctrl+C to stop)")
    try:
        while True:
            water, temp = read_modbus_registers(client)
            if water is not None and temp is not None:
                alarm = alarm_if_needed(water)
                # update global variables
                latest_data["water_level"] = water
                latest_data["temperature"] = temp
                latest_data["timestamp"] = datetime.now().isoformat()
                latest_data["alarm"] = alarm

                # console print
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Water Level={water}% | Temperature={temp}℃ ")

                # write to CSV
                write_to_csv(water, temp, "Warning" if alarm else "Normal")
            else:
                print("Read failed, skip this collection.")

            time.sleep(config.COLLECT_INTERVAL)
    except KeyboardInterrupt:
        print("\nStopped")
    finally:
        client.close()

def start_rest_api():
    from rest_api import app
    app.run(host="0.0.0.0", port=config.API_PORT, debug=False, use_reloader=False)

if __name__ == "__main__":
    # Rest API
    api_thread = threading.Thread(target=start_rest_api, daemon=True)
    api_thread.start()
    print(f"REST API started, visit http://localhost:{config.API_PORT}/data for latest data")

    # Start main loop
    collection_loop()