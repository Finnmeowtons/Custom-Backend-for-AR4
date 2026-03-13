import serial
import logging
import time

logger = logging.getLogger(__name__)

class IOGateway:
    def __init__(self):
        self.serial_port = None
        self.is_connected = False
        self.baudrate = 9600

    def connect(self, port: str):
        if self.is_connected:
            return True
        try:
            self.serial_port = serial.Serial(port, self.baudrate, timeout=1)
            self.is_connected = True
            logger.info(f"IO Board Connected ({port})")
            return True
        except Exception as e:
            logger.warning(f"IO Board connect failed on {port}: {e}. Running IO in SIMULATION MODE.")
            return False

    def set_output(self, pin: int, state: bool):
        """Turns a relay/gripper ON or OFF."""
        if not self.is_connected:
            logger.info(f"[SIMULATION IO] Output Pin {pin} set to {'ON' if state else 'OFF'}")
            return
            
        cmd = f"ON{pin}\n" if state else f"OFF{pin}\n"
        self.serial_port.write(cmd.encode('utf-8'))
        self.serial_port.flush()

    def get_input(self, pin: int) -> bool:
        """Reads a sensor (e.g., proximity switch or limit switch)."""
        if not self.is_connected:
            # In simulation, we just pretend the sensor was triggered so programs don't freeze
            logger.info(f"[SIMULATION IO] Reading Input Pin {pin} -> Returning TRUE")
            return True 
            
        self.serial_port.write(f"READ{pin}\n".encode('utf-8'))
        self.serial_port.flush()
        response = self.serial_port.readline().decode('utf-8').strip()
        return response == "1"