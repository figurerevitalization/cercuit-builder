from dataclasses import dataclass
from typing import List, Tuple

@dataclass
class NetConnection:
    source_comp: str
    source_term: str
    dest_comp: str
    dest_term: str
    custom_path: List[Tuple[int, int]] = None
    
class Netlist:
    def __init__(self):
        self.connections: List[NetConnection] = []
        
    def add_connection(self, source_comp: str, source_term: str, dest_comp: str, dest_term: str, custom_path=None):
        self.connections.append(NetConnection(source_comp, source_term, dest_comp, dest_term, custom_path))

    def get_connections(self) -> List[NetConnection]:
        return self.connections
