import os
import re
import sys
import logging

logger = logging.getLogger(__name__)

# Import the C++ kinematics engine
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
try:
    from ARrobots import robot_kinematics
    KINEMATICS_AVAILABLE = True
except ImportError as e:
    KINEMATICS_AVAILABLE = False
    logger.error(f"Kinematics engine missing! G-Code parsing disabled: {e}")

class GCodeService:
    def __init__(self, state_manager, program_service):
        self.state = state_manager
        self.program_service = program_service
        self.gcode_dir = "gcode"
        
        # Ensure the gcode directory exists
        if not os.path.exists(self.gcode_dir):
            os.makedirs(self.gcode_dir)

    def translate_to_ar4(self, gcode_filename: str, output_filename: str, x_offset: float = 0.0, y_offset: float = 0.0, z_offset: float = 0.0, speed: float = 25.0):
        if not KINEMATICS_AVAILABLE:
            raise RuntimeError("Kinematics engine is required for G-Code parsing.")

        filepath = os.path.join(self.gcode_dir, gcode_filename)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"G-Code file {gcode_filename} not found.")

        # 1. Create the blank .ar4 output file
        self.program_service.create_program(output_filename)

        # 2. Get current robot state to use as the starting point and IK seed
        current_angles = self.state.get_snapshot()['joints']
        
        try:
            current_xyz = robot_kinematics.forward_kinematics(current_angles)
        except Exception as e:
            raise RuntimeError(f"Failed to get starting position: {e}")

        # Keep track of current Cartesian coordinates (G-Code often omits unchanged axes)
        cur_x, cur_y, cur_z, cur_rx, cur_ry, cur_rz = current_xyz

        # 3. Read and translate line by line
        with open(filepath, 'r') as file:
            lines = file.readlines()

        success_count = 0
        for line_num, line in enumerate(lines):
            line = line.strip().upper()
            
            # Skip empty lines or comments
            if not line or line.startswith(';') or line.startswith('('):
                continue 

            # Parse linear movements (G0 Rapid, G1 Linear)
            if line.startswith('G0') or line.startswith('G1'):
                x_match = re.search(r'X([-\d.]+)', line)
                y_match = re.search(r'Y([-\d.]+)', line)
                z_match = re.search(r'Z([-\d.]+)', line)

                if x_match: cur_x = float(x_match.group(1)) + x_offset
                if y_match: cur_y = float(y_match.group(1)) + y_offset
                if z_match: cur_z = float(z_match.group(1)) + z_offset

                try:
                    # Calculate required Joint angles for the new XYZ target
                    target_pose = [cur_x, cur_y, cur_z, cur_rx, cur_ry, cur_rz]
                    target_angles = robot_kinematics.inverse_kinematics(target_pose, current_angles)
                    
                    current_angles = target_angles
                    # Format and save as an AR4 command
                    cmd = (
                        f"MoveJ RJA{target_angles[0]:.3f}B{target_angles[1]:.3f}C{target_angles[2]:.3f}"
                        f"D{target_angles[3]:.3f}E{target_angles[4]:.3f}F{target_angles[5]:.3f}"
                        f"Sp{speed}Ac15Dc15Rm50WN"
                    )
                    self.program_service.append_command(output_filename, cmd)
                    success_count += 1
                    
                except Exception as e:
                    logger.warning(f"Skipping line {line_num} ({line}) - Kinematics unreachable: {e}")

        logger.info(f"G-Code translation complete. Saved {success_count} commands to {output_filename}.")
        return output_filename