import serial
import threading
import queue
import time
import logging

logger = logging.getLogger(__name__)

class SerialGateway:
    def __init__(self, state_manager):
        self.state = state_manager
        self.serial_port = None
        self.cmd_queue = queue.Queue()
        self.is_connected = False
        self.baudrate = 115200

    def connect(self, port: str):
        if self.is_connected:
            return True
        try:
            self.serial_port = serial.Serial(port, self.baudrate, timeout=1)
            self.is_connected = True
            self.state.com_port_status = f"Connected ({port})"
            
            threading.Thread(target=self._process_queue, daemon=True).start()
            return True
        except Exception as e:
            logger.warning(f"Failed to connect to {port}: {e}. Running in SIMULATION MODE.")
            self.state.com_port_status = "Disconnected (Simulation Mode)"
            return False

    def send_command(self, command: str):
        if not self.is_connected:
            # We are in Simulation Mode. We just log the command and do nothing.
            logger.info(f"[SIMULATION] Mocking Serial Send: {command.strip()}")
            return
            
        self.state.is_moving = True
        self.cmd_queue.put(command)

    def _process_queue(self):
        while self.is_connected:
            try:
                cmd = self.cmd_queue.get(timeout=0.5)
                self.serial_port.write(cmd.encode('utf-8'))
                self.serial_port.flush()
                time.sleep(0.05)
                
                response = self.serial_port.readline().decode('utf-8').strip()
                
                if response.startswith("E"):
                    self.state.current_alarm = response
                elif response.startswith("A"):
                    self.state.update_position_from_response(response)
                    
                self.cmd_queue.task_done()
            except queue.Empty:
                continue
            except Exception as e:
                logger.error(f"Serial communication error: {e}")
                self.is_connected = False
                self.state.com_port_status = "Disconnected (Error)"