from dataclasses import dataclass, field
from typing import List, Tuple, Optional
import math

@dataclass
class Terminal:
    name: str
    rel_x: int
    rel_y: int
    connection_type: str = "IO"

class Component:
    def __init__(self, name: str, width_holes: int, height_holes: int):
        self.name = name
        self.width = width_holes
        self.height = height_holes
        self.x: int = 0
        self.y: int = 0
        self.rotation: int = 0 # 0, 90, 180, 270
        self.is_flipped_x = False
        self.is_flipped_y = False
        self.terminals: List[Terminal] = []
        
    def add_terminal(self, terminal: Terminal):
        self.terminals.append(terminal)
        
    def flip_x(self):
        if not self.terminals: return
        self.is_flipped_x = not self.is_flipped_x
        min_x = min(t.rel_x for t in self.terminals)
        max_x = max(t.rel_x for t in self.terminals)
        for term in self.terminals:
            term.rel_x = (min_x + max_x) - term.rel_x
            
    def flip_y(self):
        if not self.terminals: return
        self.is_flipped_y = not self.is_flipped_y
        min_y = min(t.rel_y for t in self.terminals)
        max_y = max(t.rel_y for t in self.terminals)
        for term in self.terminals:
            term.rel_y = (min_y + max_y) - term.rel_y

    def set_position(self, x: int, y: int):
        self.x = x
        self.y = y
    def get_matching_terminal_name(self, terminal_name: str) -> Optional[str]:
        for term in self.terminals:
            if (term.name == terminal_name or 
                term.name.startswith(f"{terminal_name}:") or 
                term.name.endswith(f":{terminal_name}")):
                return term.name
        return None

    def get_absolute_terminal_pos(self, terminal_name: str) -> Optional[Tuple[int, int]]:
        for term in self.terminals:
            if (term.name == terminal_name or 
                term.name.startswith(f"{terminal_name}:") or 
                term.name.endswith(f":{terminal_name}")):
                
                import math
                rad = math.radians(self.rotation)
                # We must rotate the CENTER of the grid cell to find which physical cell it lands in
                tx = term.rel_x + 0.5
                ty = term.rel_y + 0.5
                
                tx_rot = tx * math.cos(rad) - ty * math.sin(rad)
                ty_rot = tx * math.sin(rad) + ty * math.cos(rad)
                
                abs_x = math.floor(self.x + tx_rot)
                abs_y = math.floor(self.y + ty_rot)
                return (abs_x, abs_y)
        return None

    def get_body_footprint(self) -> List[Tuple[int, int]]:
        """Returns the list of coordinates occupied by the component body."""
        footprint = []
        rad = math.radians(self.rotation)
        for dx in range(self.width):
            for dy in range(self.height):
                rx = int(round(dx * math.cos(rad) - dy * math.sin(rad)))
                ry = int(round(dx * math.sin(rad) + dy * math.cos(rad)))
                footprint.append((self.x + rx, self.y + ry))
        return footprint

class RaspberryPi4(Component):
    def __init__(self):
        super().__init__("Raspberry Pi 4", 34, 22) # Approx hole size for Pi 4 (85x56mm / 2.54mm ~ 33.5 x 22)
        self._init_gpio()
        
    def _init_gpio(self):
        # 40-pin header
        header_start_x = 2 # offset from edge
        header_start_y = 1
        
        pin_map = {
            1: "3V3", 2: "5V",
            3: "GPIO 2", 4: "5V",
            5: "GPIO 3", 6: "GND",
            7: "GPIO 4", 8: "GPIO 14",
            9: "GND", 10: "GPIO 15",
            11: "GPIO 17", 12: "GPIO 18",
            13: "GPIO 27", 14: "GND",
            15: "GPIO 22", 16: "GPIO 23",
            17: "3V3", 18: "GPIO 24",
            19: "GPIO 10", 20: "GND",
            21: "GPIO 9", 22: "GPIO 25",
            23: "GPIO 11", 24: "GPIO 8",
            25: "GND", 26: "GPIO 7",
            27: "GPIO 0", 28: "GPIO 1",
            29: "GPIO 5", 30: "GND",
            31: "GPIO 6", 32: "GPIO 12",
            33: "GPIO 13", 34: "GND",
            35: "GPIO 19", 36: "GPIO 16",
            37: "GPIO 26", 38: "GPIO 20",
            39: "GND", 40: "GPIO 21"
        }

        for i in range(1, 41):
            name_part = pin_map.get(i, f"PIN{i}")
            term_name = f"{i}:{name_part}"
            # standard 2x20 layout
            col = (i - 1) // 2
            row = (i - 1) % 2
            self.add_terminal(Terminal(term_name, header_start_x + col, header_start_y + row))

class RaspberryPiZero2W(Component):
    def __init__(self):
        super().__init__("Raspberry Pi Zero 2W", 26, 12) # Approx hole size for Zero (65x30mm)
        self._init_gpio()
        
    def _init_gpio(self):
        # 40-pin header
        header_start_x = 2 # offset from edge
        header_start_y = 1
        
        pin_map = {
            1: "3V3", 2: "5V",
            3: "GPIO 2", 4: "5V",
            5: "GPIO 3", 6: "GND",
            7: "GPIO 4", 8: "GPIO 14",
            9: "GND", 10: "GPIO 15",
            11: "GPIO 17", 12: "GPIO 18",
            13: "GPIO 27", 14: "GND",
            15: "GPIO 22", 16: "GPIO 23",
            17: "3V3", 18: "GPIO 24",
            19: "GPIO 10", 20: "GND",
            21: "GPIO 9", 22: "GPIO 25",
            23: "GPIO 11", 24: "GPIO 8",
            25: "GND", 26: "GPIO 7",
            27: "GPIO 0", 28: "GPIO 1",
            29: "GPIO 5", 30: "GND",
            31: "GPIO 6", 32: "GPIO 12",
            33: "GPIO 13", 34: "GND",
            35: "GPIO 19", 36: "GPIO 16",
            37: "GPIO 26", 38: "GPIO 20",
            39: "GND", 40: "GPIO 21"
        }

        for i in range(1, 41):
            name_part = pin_map.get(i, f"PIN{i}")
            term_name = f"{i}:{name_part}"
            # standard 2x20 layout
            col = (i - 1) // 2
            row = (i - 1) % 2
            self.add_terminal(Terminal(term_name, header_start_x + col, header_start_y + row))
