import logging
from flask import Flask
from flask_cors import CORS

# Configure logging to show INFO level messages so you can see simulation output!
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

from core.state import RobotState
from infrastructure.serial_gateway import SerialGateway
from infrastructure.camera_gateway import CameraGateway
from infrastructure.io_gateway import IOGateway  # <-- IMPORTED IO GATEWAY
from services.config_service import ConfigService
from services.movement_service import MovementService
from services.program_service import ProgramService
from services.vision_service import VisionService
from api.routes_movement import create_movement_routes
from api.routes_system import create_system_routes
from api.routes_programs import create_program_routes
from api.routes_vision import create_vision_routes
from services.gcode_service import GCodeService  
from api.routes_gcode import create_gcode_routes 
from services.calibration_service import CalibrationService 
from api.routes_calibration import create_calibration_routes 

def create_app():
    app = Flask(__name__)
    CORS(app) # Allows your Flutter app to make requests

    # 1. Initialize Domain State & Config (Singletons)
    state_manager = RobotState()
    config_service = ConfigService()

    # 2. Initialize Infrastructure (Hardware Adapters)
    serial_gateway = SerialGateway(state_manager)
    io_gateway = IOGateway()  # <-- INITIALIZED IO GATEWAY
    camera_gateway = CameraGateway(camera_index=0)
    
    # Optional: auto-connect if you want (commented out for simulation)
    # default_port = config_service.get_com_port()
    # serial_gateway.connect(default_port)
    
    # 3. Initialize Services
    movement_service = MovementService(serial_gateway, state_manager, config_service)
    vision_service = VisionService()
    
    # <-- FIXED: Passed io_gateway as the 4th argument!
    program_service = ProgramService(serial_gateway, state_manager, movement_service, io_gateway)

    gcode_service = GCodeService(state_manager, program_service)
    calibration_service = CalibrationService(serial_gateway, state_manager, config_service)

    # 4. Register API Routes (Blueprints)
    app.register_blueprint(create_movement_routes(movement_service))
    app.register_blueprint(create_system_routes(state_manager, serial_gateway))
    app.register_blueprint(create_program_routes(program_service))
    app.register_blueprint(create_vision_routes(camera_gateway, vision_service))
    app.register_blueprint(create_gcode_routes(gcode_service))
    app.register_blueprint(create_calibration_routes(calibration_service))

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, threaded=True, debug=True)