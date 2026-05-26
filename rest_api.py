# rest_api.py
from flask import Flask, jsonify
from modbus_collector import latest_data

app = Flask(__name__)

@app.route('/data', methods=['GET'])
def get_latest_data():
    """Return Water level and Temperature"""
    return jsonify(latest_data)

@app.route('/health', methods=['GET'])
def health():
    return jsonify({"status": "running"})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)