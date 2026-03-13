import sys
import os
import logging

logger = logging.getLogger(__name__)

# --- IMPORT THE C++ KINEMATICS ENGINE ---
# We add the root directory to the python path so it can find the ARrobots folder
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
try:
    from ARrobots import robot_kinematics
    # Assuming ARrobots has an AR4config.py that contains the DH parameters
    from ARrobots import AR4config 
    KINEMATICS_AVAILABLE = True
except ImportError as e:
    logger.error(f"Could not load ARrobots kinematics engine: {e}")
    KINEMATICS_AVAILABLE = False


class MovementService:
    def __init__(self, serial_gateway, state_manager, config_service):
        self.gateway = serial_gateway
        self.state = state_manager
        self.config = config_service # <-- INJECTED CONFIG SERVICE

    def jog_joint(self, joint_idx: int, amount: float, speed: float):
        """Moves a specific joint, but checks safety limits first."""
        current_angles = self.state.get_snapshot()['joints']
        future_angles = list(current_angles)
        
        # Calculate proposed angle
        proposed_angle = future_angles[joint_idx - 1] + amount
        
        # --- 1. SAFETY LIMIT CHECK ---
        neg_lim, pos_lim = self.config.get_joint_limits(joint_idx)
        if proposed_angle < neg_lim or proposed_angle > pos_lim:
            raise ValueError(f"Joint {joint_idx} limit reached! (Min: {neg_lim}, Max: {pos_lim})")

        # Update angles if safe
        future_angles[joint_idx - 1] = proposed_angle
        self._dispatch_movement(future_angles, speed)

    def jog_cartesian(self, axis: str, amount: float, speed: float):
        """Moves the robot linearly along the X, Y, Z, Rx, Ry, or Rz axis."""
        if not KINEMATICS_AVAILABLE:
            raise RuntimeError("Kinematics engine is not loaded.")

        current_angles = self.state.get_snapshot()['joints']
        
        # --- 1. FORWARD KINEMATICS (Where are we in XYZ space?) ---
        # Assuming the C++ function returns a list/tuple: [X, Y, Z, Rx, Ry, Rz]
        # Check your specific AR4.py to confirm the exact function signature if this fails
        current_xyz = robot_kinematics.forward_kinematics(current_angles)
        
        # Map the axis string to an index
        axis_map = {'X': 0, 'Y': 1, 'Z': 2, 'Rx': 3, 'Ry': 4, 'Rz': 5}
        if axis not in axis_map:
            raise ValueError(f"Invalid Cartesian axis: {axis}")
            
        target_xyz = list(current_xyz)
        target_xyz[axis_map[axis]] += amount

        # --- 2. INVERSE KINEMATICS (What angles do we need to reach the new XYZ?) ---
        # We pass the current angles as "seed" values so the IK solver picks the shortest path
        try:
            future_angles = robot_kinematics.inverse_kinematics(target_xyz, current_angles)
        except Exception as e:
            raise ValueError(f"Position unreachable (Kinematics Error): {e}")

        # --- 3. SAFETY LIMIT CHECK ---
        for i in range(6):
            neg_lim, pos_lim = self.config.get_joint_limits(i + 1)
            if future_angles[i] < neg_lim or future_angles[i] > pos_lim:
                raise ValueError(f"Cartesian move blocked: Exceeds Joint {i+1} limits.")

        self._dispatch_movement(future_angles, speed)

    def _dispatch_movement(self, target_angles: list, speed: float):
        """Formats the angle array into the Teensy Serial command."""
        cmd = (
            f"RJA{target_angles[0]:.3f}B{target_angles[1]:.3f}C{target_angles[2]:.3f}"
            f"D{target_angles[3]:.3f}E{target_angles[4]:.3f}F{target_angles[5]:.3f}"
            f"Sp{speed}Ac15Dc15Rm50WN\n"
        )
        
        # Send to hardware
        self.gateway.send_command(cmd)

        # Simulation mode fallback
        if not self.gateway.is_connected:
            with self.state.lock:
                self.state.joint_angles = target_angles

    def stop_motion(self):
        if self.gateway.is_connected:
            self.gateway.send_command("S\n")