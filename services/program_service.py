import threading
import time
import os
import logging

logger = logging.getLogger(__name__)

class ProgramService:
    def __init__(self, serial_gateway, state_manager, movement_service, io_gateway):
        self.gateway = serial_gateway
        self.state = state_manager
        self.movement = movement_service
        self.io = io_gateway
        
        self.is_running = False
        self.programs_dir = "programs"
        
        # --- NEW: Robot Memory & Call Stack ---
        self.registers = {}
        self.call_stack = []

        if not os.path.exists(self.programs_dir):
            os.makedirs(self.programs_dir)

    # --- AUTHORING & TEACHING METHODS ---
    def create_program(self, filename: str):
        if not filename.endswith('.ar4'): filename += '.ar4'
        filepath = os.path.join(self.programs_dir, filename)
        if os.path.exists(filepath): raise FileExistsError(f"Program {filename} already exists.")
        with open(filepath, 'w') as file: file.write("")
        return filename

    def append_command(self, filename: str, command: str):
        if not filename.endswith('.ar4'): filename += '.ar4'
        filepath = os.path.join(self.programs_dir, filename)
        with open(filepath, 'a') as file: file.write(f"{command}\n")

    def teach_waypoint(self, filename: str, move_type: str = "MoveJ", speed: float = 25.0):
        current_angles = self.state.get_snapshot()['joints']
        serial_cmd = (
            f"RJA{current_angles[0]:.3f}B{current_angles[1]:.3f}C{current_angles[2]:.3f}"
            f"D{current_angles[3]:.3f}E{current_angles[4]:.3f}F{current_angles[5]:.3f}"
            f"Sp{speed}Ac15Dc15Rm50WN"
        )
        full_command = f"{move_type} {serial_cmd}"
        self.append_command(filename, full_command)
        return full_command

    # --- EXECUTION ENGINE ---
    def execute_file(self, filename: str):
        if self.is_running:
            raise RuntimeError("A program is already running.")
            
        filepath = os.path.join(self.programs_dir, filename)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Program {filename} not found.")

        # Read the main program
        with open(filepath, 'r') as file:
            lines = [line.strip() for line in file.readlines() if line.strip()]
            
        # 1. Initialize Registers (R1 through R100)
        self.registers = {f"R{i}": 0.0 for i in range(1, 101)}
        
        # 2. Initialize Call Stack with the main program
        self.call_stack = [{"filename": filename, "lines": lines, "idx": 0}]
            
        self.is_running = True
        self.state.is_running = True
        threading.Thread(target=self._execution_loop, daemon=True).start()

    def stop_program(self):
        self.is_running = False
        self.state.is_running = False
        self.call_stack = []
        self.movement.stop_motion()
        logger.info("Program execution stopped by user.")

    def _execution_loop(self):
        """The core CPU loop that processes the call stack."""
        while self.is_running and len(self.call_stack) > 0:
            # Look at the program currently on top of the stack
            current_context = self.call_stack[-1]
            lines = current_context["lines"]
            idx = current_context["idx"]

            # If we reached the end of this program's lines
            if idx >= len(lines):
                self.call_stack.pop() # Remove it from the stack (Implicit Return)
                continue

            # Fetch the next instruction and increment the program counter
            line = lines[idx]
            current_context["idx"] += 1 
            
            try:
                self._execute_row(line, current_context)
            except Exception as e:
                logger.error(f"Error in {current_context['filename']} on line {idx} ({line}): {e}")
                self.stop_program()
                break
                
        self.is_running = False
        self.state.is_running = False
        logger.info("Program finished successfully.")

    def _get_val(self, val_str: str) -> float:
        """Helper to parse raw numbers OR look up Register values."""
        if val_str in self.registers:
            return float(self.registers[val_str])
        return float(val_str)

    def _execute_row(self, line: str, current_context: dict):
        parts = line.split()
        if not parts: return
        cmd_type = parts[0]

        # 1. MOVEMENT
        if cmd_type in ["MoveJ", "MoveL", "MoveC"]:
            if len(parts) > 1: self.gateway.send_command(f"{parts[1]}\n")
            time.sleep(0.1)
            while self.is_running and getattr(self.state, 'is_moving', True):
                time.sleep(0.05)

        # 2. TIMERS & IO
        elif cmd_type == "Wait":
            time.sleep(float(parts[1]))
        elif cmd_type == "SetOut":
            self.io.set_output(int(parts[1]), parts[2].upper() == "ON")
        elif cmd_type == "WaitI":
            target = parts[2].upper() == "ON"
            while self.is_running:
                if self.io.get_input(int(parts[1])) == target: break
                time.sleep(0.1)

        # 3. SUBPROGRAMS (Call / Return)
        elif cmd_type == "Call":
            sub_filename = parts[1]
            if not sub_filename.endswith('.ar4'): sub_filename += '.ar4'
            sub_filepath = os.path.join(self.programs_dir, sub_filename)
            
            if os.path.exists(sub_filepath):
                with open(sub_filepath, 'r') as file:
                    sub_lines = [l.strip() for l in file.readlines() if l.strip()]
                # Push the subprogram onto the top of the stack!
                self.call_stack.append({"filename": sub_filename, "lines": sub_lines, "idx": 0})
                logger.info(f"Subprogram Called: {sub_filename}")
            else:
                logger.error(f"Subprogram {sub_filename} not found.")

        elif cmd_type == "Return":
            self.call_stack.pop() # Exit the current program early
            logger.info("Returned from subprogram.")

        # 4. JUMP
        elif cmd_type == "Jump":
            # NOTE: In old AR4, Jump goes to a specific Tab and Line. 
            # For this cleaner backend, Jump directly sets the execution Index.
            current_context["idx"] = int(parts[2])

        # 5. REGISTERS (Math)
        elif cmd_type == "Register":
            reg_name = parts[1]
            if len(parts) == 4: # e.g., Register R1 = 5
                self.registers[reg_name] = self._get_val(parts[3])
                logger.info(f"{reg_name} is now {self.registers[reg_name]}")
                
            elif len(parts) == 6: # e.g., Register R1 = R2 + 10
                val1 = self._get_val(parts[3])
                op = parts[4]
                val2 = self._get_val(parts[5])
                
                if op == "+": self.registers[reg_name] = val1 + val2
                elif op == "-": self.registers[reg_name] = val1 - val2
                elif op == "*": self.registers[reg_name] = val1 * val2
                elif op == "/": 
                    if val2 != 0: self.registers[reg_name] = val1 / val2
                logger.info(f"{reg_name} math applied: {self.registers[reg_name]}")

        # 6. LOGIC (If Statements)
        elif cmd_type == "If":
            # Formats: 
            # If R1 == 5 Jump 10
            # If R1 > R2 Call SubProgram.ar4
            val1 = self._get_val(parts[1])
            condition = parts[2]
            val2 = self._get_val(parts[3])
            
            action = parts[4]
            action_target = parts[5]

            is_true = False
            if condition == "==": is_true = (val1 == val2)
            elif condition == "!=": is_true = (val1 != val2)
            elif condition == ">":  is_true = (val1 > val2)
            elif condition == "<":  is_true = (val1 < val2)
            elif condition == ">=": is_true = (val1 >= val2)
            elif condition == "<=": is_true = (val1 <= val2)

            if is_true:
                logger.info(f"Condition ({val1} {condition} {val2}) met! Executing {action} {action_target}")
                if action == "Jump":
                    current_context["idx"] = int(action_target)
                elif action == "Call":
                    # Manually trigger a call
                    self._execute_row(f"Call {action_target}", current_context)