from flask import Blueprint, request, jsonify

def create_calibration_routes(calibration_service):
    bp = Blueprint('calibration', __name__)

    @bp.route('/api/v1/calibrate/joint', methods=['POST'])
    def calibrate_single_joint():
        data = request.json
        try:
            joint_idx = int(data['joint'])
            calibration_service.calibrate_joint(joint_idx)
            return jsonify({"status": "success", "message": f"Joint {joint_idx} calibrated."})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 400

    @bp.route('/api/v1/calibrate/all', methods=['POST'])
    def calibrate_all_joints():
        try:
            # Note: In a production web API, you'd run this in a background thread 
            # so the HTTP request doesn't timeout while waiting for all 6 motors to move.
            import threading
            threading.Thread(target=calibration_service.calibrate_all, daemon=True).start()
            return jsonify({"status": "success", "message": "Full calibration sequence started."})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 500

    return bp