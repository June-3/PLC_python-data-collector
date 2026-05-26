# config.py
MODBUS_HOST = "127.0.0.1"   # Modbus Slave
MODBUS_PORT = 502           # Modbus TCP

# PLC address
REG_WATER_LEVEL = 0     # 0x00
REG_TEMPERATURE = 1     # 0x01

COLLECT_INTERVAL = 5

CSV_FILENAME = "plc_data.csv"

WATER_LEVEL_ALARM = 90 

# REST API port
API_PORT = 5000