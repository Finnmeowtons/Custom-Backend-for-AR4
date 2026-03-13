from flask import Blueprint, request, jsonify

def create_movement_routes(movement_service):
    bp = Blueprint('movement', __name__)

    @bp.route('/api/v1/jog/joint', methods=['POST'])
    def jog_joint():
        data = request.json
        try:
            movement_service.jog_joint(
                joint_idx=int(data['joint']),
                amount=float(data['amount']),
                speed=float(data.get('speed', 25.0))
            )
            return jsonify({"status": "success"})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 400

    # ---> NEW ROUTE FOR CARTESIAN JOGGING <---
    @bp.route('/api/v1/jog/cartesian', methods=['POST'])
    def jog_cartesian():
        data = request.json
        try:
            movement_service.jog_cartesian(
                axis=data['axis'],          # Expects 'X', 'Y', 'Z', 'Rx', 'Ry', or 'Rz'
                amount=float(data['amount']),
                speed=float(data.get('speed', 25.0))
            )
            return jsonify({"status": "success"})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 400

    @bp.route('/api/v1/jog/stop', methods=['POST'])
    def stop():
        movement_service.stop_motion()
        return jsonify({"status": "success"})

    return bp