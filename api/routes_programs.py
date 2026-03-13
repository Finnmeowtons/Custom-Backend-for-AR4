from flask import Blueprint, request, jsonify
import os

def create_program_routes(program_service):
    bp = Blueprint('programs', __name__)

    @bp.route('/api/v1/programs', methods=['GET'])
    def list_programs():
        # Make sure the directory exists before listing
        if not os.path.exists("programs"):
            return jsonify({"programs": []})
        files = [f for f in os.listdir("programs") if f.endswith('.ar4')]
        return jsonify({"programs": files})

    @bp.route('/api/v1/programs/start', methods=['POST'])
    def start_program():
        data = request.json
        try:
            program_service.execute_file(data['filename'])
            return jsonify({"status": "success"})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 400

    @bp.route('/api/v1/programs/stop', methods=['POST'])
    def stop_program():
        program_service.stop_program()
        return jsonify({"status": "success"})

    # --- NEW: AUTHORING & TEACHING ROUTES ---

    @bp.route('/api/v1/programs/create', methods=['POST'])
    def create_program():
        """Creates a new blank program file."""
        data = request.json
        try:
            filename = program_service.create_program(data['filename'])
            return jsonify({"status": "success", "filename": filename})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 400

    @bp.route('/api/v1/programs/teach', methods=['POST'])
    def teach_waypoint():
        """Saves the robot's current position to the specified file."""
        data = request.json
        try:
            cmd_written = program_service.teach_waypoint(
                filename=data['filename'],
                move_type=data.get('move_type', 'MoveJ'),
                speed=float(data.get('speed', 25.0))
            )
            return jsonify({"status": "success", "command": cmd_written})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 400

    @bp.route('/api/v1/programs/command', methods=['POST'])
    def append_command():
        """Adds a raw command (like Wait or SetOut) to the file."""
        data = request.json
        try:
            program_service.append_command(
                filename=data['filename'],
                command=data['command']
            )
            return jsonify({"status": "success"})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 400

    return bp