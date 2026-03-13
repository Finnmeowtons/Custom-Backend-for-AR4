import logging
import time

logger = logging.getLogger(__name__)

class CalibrationService:
    def __init__(self, serial_gateway, state_manager, config_service):
        self.gateway = serial_gateway
        self.state = state_manager
        self.config = config_service

    def calibrate_joint(self, joint_idx: int):
        """Sends the limit-switch search command for a specific joint."""
        # Get calibration direction from ARconfig.json (0 is usually negative, 1 is positive)
        cal_dir_str = self.config.config.get(f"J{joint_idx}calDir", "0")
        direction = 1 if cal_dir_str == "1" else 0
        
        # Get calibration speed
        speed = self.config.config.get("calSpeed", "10")

        logger.info(f"Calibrating Joint {joint_idx} in direction {direction} at speed {speed}")

        # Standard AR4 calibration command format: "LL[Joint][Direction] S[Speed]"
        # (This tells the Teensy to jog until the limit switch is triggered)
        cmd = f"LL{joint_idx}{direction} S{speed}\n"
        
        self.gateway.send_command(cmd)

        # In simulation mode, artificially set the state to 0.0 for that joint
        if not self.gateway.is_connected:
            with self.state.lock:
                self.state.joint_angles[joint_idx - 1] = 0.0
                
        # Wait for movement to complete
        time.sleep(0.5)
        while getattr(self.state, 'is_moving', False):
            time.sleep(0.1)

    def calibrate_all(self):
        """Calibrates all 6 joints sequentially."""
        logger.info("Starting full robot calibration sequence...")
        
        # Typically, AR4 calibrates from J6 down to J1 to prevent collisions
        for i in range(6, 0, -1):
            if not getattr(self.state, 'is_running', False):  # Allow cancellation
                self.calibrate_joint(i)
                time.sleep(0.5) # Brief pause between joints
                
        logger.info("Full calibration complete.")