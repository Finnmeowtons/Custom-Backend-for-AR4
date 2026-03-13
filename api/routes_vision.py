from flask import Blueprint, Response, request, jsonify
import cv2

def create_vision_routes(camera_gateway, vision_service):
    bp = Blueprint('vision', __name__)

    def generate_frames():
        camera_gateway.start()
        while True:
            raw_frame = camera_gateway.get_frame()
            if raw_frame is None:
                continue
            
            # ---> PASS FRAME THROUGH VISION SERVICE <---
            processed_frame = vision_service.process_frame(raw_frame)
            
            # Encode frame to JPEG for HTTP Stream
            ret, buffer = cv2.imencode('.jpg', processed_frame)
            frame_bytes = buffer.tobytes()
            
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

    @bp.route('/api/v1/vision/stream')
    def video_stream():
        return Response(generate_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

    @bp.route('/api/v1/vision/settings', methods=['POST'])
    def update_settings():
        """Flutter calls this when you move a Brightness/Contrast slider"""
        data = request.json
        vision_service.set_adjustments(
            brightness=data.get('brightness', 0),
            contrast=data.get('contrast', 1.0)
        )
        return jsonify({"status": "success"})

    @bp.route('/api/v1/vision/coordinates', methods=['GET'])
    def get_coordinates():
        """Flutter/Robot logic calls this to find where the object is"""
        return jsonify(vision_service.get_object_coordinates())

    return bp