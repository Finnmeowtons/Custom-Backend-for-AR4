import os
from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename

def create_gcode_routes(gcode_service):
    bp = Blueprint('gcode', __name__)

    @bp.route('/api/v1/gcode/upload', methods=['POST'])
    def upload_gcode():
        """Accepts a .gcode file upload from the frontend."""
        if 'file' not in request.files:
            return jsonify({"status": "error", "message": "No file uploaded"}), 400
            
        file = request.files['file']
        if file.filename == '':
            return jsonify({"status": "error", "message": "Empty filename"}), 400
            
        filename = secure_filename(file.filename)
        file.save(os.path.join(gcode_service.gcode_dir, filename))
        return jsonify({"status": "success", "filename": filename})

    @bp.route('/api/v1/gcode/translate', methods=['POST'])
    def translate_gcode():
        """Converts the uploaded G-Code into an executable .ar4 file."""
        data = request.json
        try:
            output_file = gcode_service.translate_to_ar4(
                gcode_filename=data['gcode_filename'],
                output_filename=data['output_filename'],
                x_offset=float(data.get('x_offset', 0.0)),
                y_offset=float(data.get('y_offset', 0.0)),
                z_offset=float(data.get('z_offset', 0.0)),
                speed=float(data.get('speed', 25.0))
            )
            return jsonify({"status": "success", "output_file": output_file})
        except Exception as e:
            return jsonify({"status": "error", "message": str(e)}), 400

    return bp