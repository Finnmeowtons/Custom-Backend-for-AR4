from flask import Blueprint, request, jsonify

def create_system_routes(state_manager, serial_gateway):
    bp = Blueprint('system', __name__)

    @bp.route('/api/v1/state', methods=['GET'])
    def get_state():
        return jsonify(state_manager.get_snapshot())

    @bp.route('/api/v1/connect', methods=['POST'])
    def connect():
        data = request.json
        port = data.get('port', 'COM3')
        success = serial_gateway.connect(port)
        if success:
            return jsonify({"status": "success", "message": f"Connected to {port}"})
        return jsonify({"status": "error", "message": "Failed to connect"}), 500

    return bp