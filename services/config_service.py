import json
import os
import logging

logger = logging.getLogger(__name__)

class ConfigService:
    def __init__(self, config_file="config/ARconfig.json"):
        self.config_file = config_file
        self.config = {}
        self.load_config()

    def load_config(self):
        """Loads the JSON configuration file."""
        if not os.path.exists(self.config_file):
            logger.error(f"Config file {self.config_file} not found! Using safe defaults.")
            self._set_safe_defaults()
            return False

        try:
            with open(self.config_file, 'r') as f:
                self.config = json.load(f)
            return True
        except Exception as e:
            logger.error(f"Failed to parse {self.config_file}: {e}")
            self._set_safe_defaults()
            return False

    def get_joint_limits(self, joint_idx: int):
        """Returns the (negative_limit, positive_limit) in degrees for a specific joint."""
        try:
            neg_lim = float(self.config.get(f"J{joint_idx}NegLim", -360.0))
            pos_lim = float(self.config.get(f"J{joint_idx}PosLim", 360.0))
            return neg_lim, pos_lim
        except ValueError:
            return -360.0, 360.0

    def get_step_deg(self, joint_idx: int):
        """Returns the number of motor steps per degree for a specific joint."""
        try:
            return float(self.config.get(f"J{joint_idx}StepDeg", 1.0))
        except ValueError:
            return 1.0

    def get_com_port(self):
        return self.config.get("COMPort", "COM3")

    def _set_safe_defaults(self):
        # Fallback dictionary to prevent crashes if the file is missing
        self.config = {
            "COMPort": "COM3",
            "J1NegLim": "-170", "J1PosLim": "170",
            "J2NegLim": "-50",  "J2PosLim": "130",
            "J3NegLim": "-143", "J3PosLim": "52",
            "J4NegLim": "-165", "J4PosLim": "165",
            "J5NegLim": "-105", "J5PosLim": "105",
            "J6NegLim": "-155", "J6PosLim": "155",
        }