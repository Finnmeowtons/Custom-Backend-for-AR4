import threading

class RobotState:
    _instance = None
    _lock = threading.Lock()

    def __new__(cls):
        with cls._lock:
            if cls._instance is None:
                cls._instance = super(RobotState, cls).__new__(cls)
                cls._instance._init_state()
            return cls._instance

    def _init_state(self):
        self.lock = threading.Lock()
        
        self.joint_angles = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
        self.cartesian = {'X': 0.0, 'Y': 0.0, 'Z': 0.0, 'Rx': 0.0, 'Ry': 0.0, 'Rz': 0.0}
        
        self.is_running = False
        self.is_moving = False
        self.current_alarm = None
        self.com_port_status = "Disconnected"

    def update_position_from_response(self, response: str):
        """Parses response like 'A10.5B-20.0C15.0D0.0E0.0F0.0'"""
        with self.lock:
            try:
                # Basic string parsing logic extracted from old AR4.py
                a_idx = response.find('A')
                b_idx = response.find('B')
                c_idx = response.find('C')
                d_idx = response.find('D')
                e_idx = response.find('E')
                f_idx = response.find('F')
                
                if a_idx != -1 and f_idx != -1:
                    self.joint_angles[0] = float(response[a_idx+1:b_idx])
                    self.joint_angles[1] = float(response[b_idx+1:c_idx])
                    self.joint_angles[2] = float(response[c_idx+1:d_idx])
                    self.joint_angles[3] = float(response[d_idx+1:e_idx])
                    self.joint_angles[4] = float(response[e_idx+1:f_idx])
                    self.joint_angles[5] = float(response[f_idx+1:])
                
                self.is_moving = False # Move completed
            except ValueError:
                pass

    def get_snapshot(self):
        with self.lock:
            return {
                "joints": self.joint_angles,
                "cartesian": self.cartesian,
                "status": "ALARM" if self.current_alarm else ("RUNNING" if self.is_running else "IDLE"),
                "is_moving": self.is_moving,
                "connection": self.com_port_status
            }