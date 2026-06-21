from dataclasses import dataclass
from typing import Tuple, Set

@dataclass
class BoardConfig:
    width_holes: int = 80
    height_holes: int = 60
    hole_spacing_mm: float = 2.54
    double_sided: bool = False

class Board:
    def __init__(self, config: BoardConfig):
        self.config = config
        self.obstacles: Set[Tuple[int, int]] = set()
        
    def is_valid_coordinate(self, x: int, y: int) -> bool:
        return 0 <= x < self.config.width_holes and 0 <= y < self.config.height_holes

    def add_obstacle(self, x: int, y: int):
        if self.is_valid_coordinate(x, y):
            self.obstacles.add((x, y))

    def remove_obstacle(self, x: int, y: int):
        self.obstacles.discard((x, y))

    def is_obstacle(self, x: int, y: int) -> bool:
        return (x, y) in self.obstacles
